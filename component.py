import algo
import inventory
import layer
import typing
import typeid
import animation
import config
import entity
import level
import enum
import utility
import logging
import dataclasses

Logger = logging.getLogger(__name__)

class Combat:
    '''Combat component, every entity that can engage in damage must have one'''
    def __init__(self):
        self.critical = 1
        '''Critical hit'''
        self.base_melee_accuracy = 60
        '''Roll under this number to hit on a melee attack'''
        self.melee_offhand_penalty = 20
        '''Each additional hand gets an accuracy penalty'''
        self.base_throw_accuracy = 40
        '''Roll under this number to hit on a ranged attack'''
        self.resistances = {}
        '''Resistance library'''
        self.evade = 10
        '''Roll under this to evade the attack'''

    def after_armor(self, inventory, damage):
        '''Return the damage actually taken after subtracting for armor and resistances'''
        if damage > 0:
            damage -= inventory.calculate_armor()
            if damage <= 0:
                return 1
        return damage

    def victim_evaded(self, victim, rng):
        if hasattr(victim, 'Inventory') and hasattr(victim, 'Combat'):
            evade = victim.Inventory.calculate_evade(victim.Combat.evade)
            if rng.randint(1,100) <= evade:
                return True
        return False

    def parent_crit(self, parent, rng):
        if hasattr(parent, 'Inventory') and hasattr(parent, 'Combat'):
            crit = parent.Inventory.calculate_critical(parent.Combat.critical)
            if rng.randint(1,100) <= crit:
                return True
        return False

    def throw(self,
              levelmanager,
              parent,
              animator,
              projectile,
              direction_key,
              rng,
              start_row, start_col, z):
        '''
        Send an object flying through the air, if the accuracy check succeeds, stop the
        object at a target otherwise keep going until something blocks the trajectory
        '''
        success = inventory.AttackResult.FAIL
        entitylayer = levelmanager.Levels[z].EntityLayer
        direction = utility.ONE_LAYER_CIRCLE[int(direction_key)-1]
        objr = start_row
        objc = start_col
        # figure out where it lands
        while True:
            r,c = objr + direction[0], objc + direction[1]
            if (r < 0 or c < 0 or r >= len(entitylayer) or
                c >= len(entitylayer[0])):
                break
            if entitylayer:
                idx,hit_entity = utility.get_max_entity(entitylayer[r][c])
                if (hit_entity.layer == layer.Layer.MONSTER_LAYER or
                    hit_entity.layer == layer.Layer.BARREL_LAYER):
                    objr, objc = r, c
                    # stop only if it passes the accuracy check
                    rng_throw = rng.randint(1,100)
                    throw_accuracy = self.base_throw_accuracy
                    if hasattr(parent, 'Inventory'):
                        pinvent = parent.Inventory
                        throw_accuracy = pinvent.calculate_throw_accuracy(
                                self.base_throw_accuracy, projectile
                            )
                    Logger.info(f'THROW: {parent}  RNG:{rng_throw} <= ACC:{throw_accuracy}')
                    if rng_throw <= throw_accuracy:
                        # check for evade
                        if not self.victim_evaded(hit_entity, rng):
                            success = inventory.AttackResult.SUCCESS
                            break
                elif hit_entity.layer == layer.Layer.WALL_LAYER:
                    break
            objr, objc = r, c

        # 20% chance it breaks on impact
        if not config.THROWING_BREAKS or rng.randint(1,100) > 20:
            # place the object in it's final spot
            levelmanager.place_entity(z, projectile, (objr,objc), rng)

        # create the animation
        grid,pts = utility.get_path_pts(entitylayer,
                                        start_row,
                                        start_col,
                                        objr,
                                        objc)
        frames = []
        delays = []
        for idx,pt in enumerate(pts):
            frame = [['' for _ in row] for row in grid]
            frame[pt[0]][pt[1]] = projectile.glyph
            frames.append(frame)
            delays.append(config.THROW_ANIM_DELAY)
        origin = [0, 0, z, 0]
        anim = animation.Animation(pos=origin,
                                   frames=frames,
                                   delays=delays,
                                   fg=projectile.fg)
        animator.queueUp(levelmanager, anim)
        return success, objr,objc

    def attack_range(self,
                     parent,
                     levelmanager,
                     animator,
                     messenger,
                     projectile,
                     direction_key,
                     rng,
                     start_row, start_col, z):
        '''Start a ranged attack by throwing a projectile'''

        # throw the projectile
        success, objr, objc = self.throw(levelmanager,
                                         parent,
                                         animator,
                                         projectile,
                                         direction_key,
                                         rng,
                                         start_row, start_col, z)

        # load the traits
        attacktraits = inventory.AttackTraits(result=success,
                                    you_action='throw',
                                    it_action='throws')
        # check for special firing actions
        if hasattr(parent, 'Inventory'):
            you_action, it_action = parent.Inventory.get_firing_actions(projectile)
            attacktraits.you_action = you_action
            attacktraits.it_action = it_action

        # send the message
        messenger.add_fire_message(parent.z, parent, projectile, you_action, it_action)

        # send the damage
        if success == inventory.AttackResult.SUCCESS:
            # get projectile damage
            if hasattr(parent, 'Inventory'):
                damage,dmgtype = parent.Inventory.calculate_range_damage(projectile)
            else:
                damage = projectile.size
                dmgtype = inventory.DamageType.BLUDGEON

            Logger.info(f'THROW: {parent}  DMG: {damage} TYPE:{dmgtype}')
            attacktraits.damage = damage
            attacktraits.dmgtype = dmgtype

            # apply damage
            for victim in levelmanager.Levels[z].EntityLayer[objr][objc]:
                if hasattr(victim, 'Health') or hasattr(victim, 'Breakable'):
                    crit = False
                    if self.parent_crit(parent, rng):
                        attacktraits.damage *= 2
                        crit = True
                    messenger.add_projectile_message(victim.z,
                                                     projectile,
                                                     victim,
                                                     crit)
                    self.deal_damage(parent,
                                     levelmanager,
                                     messenger,
                                     victim,
                                     attacktraits.damage,
                                     attacktraits.dmgtype)

    def attack_melee(self, parent, levelmanager, messenger, victim, rng, key):
        '''Attack the entity passed in'''

        # CHARGE
        if hasattr(parent, 'Charge') and parent.Charge.charging:
            damage, dmgtype = parent.Charge.end()
            messenger.add_attack_message(parent.z,
                                         parent,
                                         victim,
                                         'charge', 'charges')
            self.deal_damage(parent,
                             levelmanager,
                             messenger,
                             victim,
                             damage,
                             dmgtype)

        # INVENTORY
        elif hasattr(parent, 'Inventory'):
            Logger.info(f'Melee Attacks: {parent.Inventory.hands} {parent.Inventory.ability}')
            # HANDS
            melee_accuracy = self.base_melee_accuracy
            if parent.Inventory.hands:
                for idx,hand in enumerate(parent.Inventory.hands):
                    # additional hand penalty
                    melee_accuracy -= idx * self.melee_offhand_penalty
                    if melee_accuracy <= 0:
                        melee_accuracy = 1

                    # weapon or empty handed
                    hand_or_ability = None
                    if hand is not None:
                        hand_or_ability = hand
                    else:
                        hand_or_ability = parent.Inventory.ability

                    if not hasattr(hand_or_ability, 'ItemTraits'):
                        continue

                    if hand_or_ability.ItemTraits.melee_damage <= 0:
                        continue

                    victim_list = self.get_victim_list(hand_or_ability,
                                                       parent,
                                                       victim,
                                                       inventory,
                                                       key,
                                                       levelmanager)
                    for vic in victim_list:
                        # roll attack
                        attacktraits = parent.Inventory.roll_melee_attack(
                            hand_or_ability, rng, melee_accuracy
                        )
                        # deal damage
                        if attacktraits.result != inventory.AttackResult.INVALID:
                            self.handle_melee_attack(parent,
                                                     levelmanager,
                                                     messenger,
                                                     vic,
                                                     attacktraits,
                                                     rng)
            # ABILITY
            else:
                abil = parent.Inventory.ability
                if (hasattr(abil, 'ItemTraits') and
                    abil.ItemTraits.melee_damage > 0):
                    victim_list = self.get_victim_list(abil,
                                                       parent,
                                                       victim,
                                                       inventory,
                                                       key,
                                                       levelmanager)
                    for vic in victim_list:
                        attacktraits = parent.Inventory.roll_melee_attack(
                            parent.Inventory.ability, rng, self.base_melee_accuracy
                        )
                        if attacktraits.result != inventory.AttackResult.INVALID:
                            self.handle_melee_attack(parent,
                                                     levelmanager,
                                                     messenger,
                                                     vic,
                                                     attacktraits,
                                                     rng)

    def get_victim_list(self, hand_or_ability, parent, victim, inventory, key, levelmanager):
        '''Get a list of entities in the attack radius'''
        victim_list = []
        if hand_or_ability.ItemTraits.radius == inventory.AttackRadius.SINGLE:
            victim_list.append(victim)
        elif hand_or_ability.ItemTraits.radius == inventory.AttackRadius.CONE:
            pts = utility.get_cone_from_key(key, utility.ONE_LAYER_CONE)
            if pts:
                entitylayer = levelmanager.Levels[parent.z].EntityLayer
                for pt in pts:
                    newr, newc = parent.row+pt[0], parent.col+pt[1]
                    Logger.info(f'Checking: {newr,newc}')
                    if utility.inbounds(entitylayer, newr, newc):
                        _,mon = utility.get_max_entity(entitylayer[newr][newc])
                        if (mon.layer == layer.Layer.MONSTER_LAYER or
                            mon.layer == layer.Layer.BARREL_LAYER):
                            victim_list.append(mon)
            else:
                victim_list.append(victim)
        else:
            victim_list.append(victim)
        Logger.info(f'Get victim list: {victim_list}')
        return victim_list

    def handle_melee_attack(self, parent, levelmanager, messenger, victim, atraits, rng):
        '''Deal with a melee attack based on the attack traits'''
        # make sure victim is still there
        if ((hasattr(victim, 'Health') and victim.Health.alive) or
            (hasattr(victim, 'Breakable') and not victim.Breakable.broken)):
            # SUCCESS
            if atraits.result == inventory.AttackResult.SUCCESS:

                # check for evade
                if self.victim_evaded(victim, rng):
                    messenger.add_evade_message(parent.z, parent, victim)
                    Logger.info(f'Attack Melee: {parent} {victim} evaded!')
                else:
                    # check for crit
                    crit = False
                    if self.parent_crit(parent, rng):
                        atraits.damage *= 2
                        crit = True
                    messenger.add_attack_message(parent.z,
                                                 parent,
                                                 victim,
                                                 atraits.you_action,
                                                 atraits.it_action,
                                                 crit)
                    Logger.info(f'Attack Melee: {parent} {victim} dmg:{atraits.damage}')

                    # damage
                    self.deal_damage(parent,
                                     levelmanager,
                                     messenger,
                                     victim,
                                     atraits.damage,
                                     atraits.dmgtype)

                    # effect
                    if atraits.item:
                        atraits.item.on_apply('',
                                              parent,
                                              victim.row,
                                              victim.col,
                                              victim.z)
            # MISS
            else:
                messenger.add_miss_message(parent.z, parent, victim)
        else:
            Logger.info(f'Attack Melee: victim already dead')

    def deal_damage(self,
                    parent,
                    levelmanager,
                    messenger,
                    victim,
                    damage,
                    damage_type):
        '''Send damage to an entity and specify the damage type'''

        # victim must have a health bar to take damage and for a 'miss'
        if hasattr(victim, 'Health'):

            # calculate damage after opponent defense
            if hasattr(victim, 'Combat') and hasattr(victim, 'Inventory'):
                damage = victim.Combat.after_armor(victim.Inventory, damage)

            Logger.info(f'{parent} dealing damage to {victim}: {damage} {damage_type.name}')

            victim.on_damage(parent, -damage)
            # check for kill
            if not victim.Health.alive:
                victim.death()
                messenger.add_kill_message(levelmanager.currentz, parent, victim)
                # gain xp
                if hasattr(parent, 'Leveling') and hasattr(victim, 'xp'):
                    parent.Leveling.gain_xp(victim.xp, parent, messenger, levelmanager)

        # or victim must be breakable
        elif hasattr(victim, 'Breakable'):
            Logger.info(f'{parent} hitting {victim} : {damage} {damage_type}')

            # check for break
            victim.Breakable.change_dmg(damage)
            if victim.Breakable.broken:
                victim.death()
                messenger.add_break_message(levelmanager.currentz, parent, victim)

class Breakable:
    '''Objects that can break (instead of dying)'''
    def __init__(self, max_dmg, smashed_item):
        self.max_dmg = max_dmg
        '''Max amount of damage before breaking'''
        self.current_dmg = 0
        '''Current damage taken'''
        self.broken = False
        '''Is it broken'''
        self.smashed_item = smashed_item
    
    def change_dmg(self, dmg):
        '''
        Pass in a damage to add it to the current damage toll
        Returns true if damage causes it to break
        '''
        self.current_dmg += dmg
        if self.current_dmg < 0:
            self.current_dmg = 0
        if self.current_dmg >= self.max_dmg:
            self.broken = True

    def smash(self, levelmanager, pos):
        '''Equivalent to body components dropping corpses'''
        levelmanager.add_to_level(self.smashed_item, (pos[0],pos[1]), pos[2])


class Leveling:
    '''Leveling component, if an entity can level up'''
    def __init__(self):
        self.curr_level = 1
        '''Current level'''
        self.xp = 0
        '''Current amount of experience points'''
        self.nextlv = 1
        '''Amount of experience points for the next level'''
        self.scale_factor = 2
        '''How much the next level will increase by'''
        self.health_scale = 0

    def level_up(self, parent_entity, messenger, levelmanager):
        '''Activates when the entity goes to the next level'''
        messenger.add_level_up_message(levelmanager.currentz, parent_entity)
        # increase max health
        if hasattr(parent_entity, 'Health'):
            parent_entity.Health.maxhealth += self.health_gain()
        # health restore
        if hasattr(parent_entity, 'Health'):
            parent_entity.Health.restore_max_health()
        self.curr_level += 1

    def gain_xp(self, xp, parent_entity, messenger, levelmanager):
        '''Send experience points to the component'''
        self.xp += xp
        while self.xp >= self.nextlv:
            self.xp -= self.nextlv
            self.nextlv *= self.scale_factor
            self.level_up(parent_entity, messenger, levelmanager)

    def health_gain(self):
        return self.curr_level + self.health_scale

class Interact:
    def __init__(self):
        pass

    def talk(self, statemachine, menumanager):
        statemachine.new_state('interact')
        menumanager.load_interact('Hello, how are you doing?')
        statemachine.callback = self.on_choice

    def on_choice(self, statemachine, menumanager, event):
        Logger.info(f'GOT MY ANSWER: {event}')
        menumanager.showinteract = False
        statemachine.new_state('doneinteract')

class Edible:
    '''Edible component, if an item can be eaten'''
    def __init__(self, parent_entity, nutrition):
        self.parent_entity = parent_entity
        self.nutrition = nutrition
    
    def get_eaten(self, levelmanager, messenger, entity_eater):
        '''Called when another entity eats this entity'''
        if hasattr(entity_eater, 'Health'):
            entity_eater.Health.change_health(self.nutrition)
            messenger.add_eat_message(levelmanager.currentz, entity_eater, self.parent_entity)
            if not hasattr(self.parent_entity, 'PlantStages'):
                levelmanager.remove_entity(self.parent_entity)

class ApplyInfo(enum.Enum):
    '''
    Used to request more information for applying a certain item
    Necessary to get user input for the player
    '''
    NONE = 0
    DIRECTION = 1

class Group:
    '''Group component, if an entity can group up with others of the same type'''
    def __init__(self, parent, unstack_name, unstack_glyph, stack_name, stack_glyph):
        self.parent = parent
        '''Parent entity of the component'''
        self.unstack_name = unstack_name
        '''Name of the entity when not stacked'''
        self.unstack_glyph = unstack_glyph
        '''Glyph of the entity when not stacked'''
        self.stack_name = stack_name
        '''Name of the entity when stacked'''
        self.stack_glyph = stack_glyph
        '''Glyph of the entity when stacked'''
        self.stack = []

    def pop_one(self):
        '''
        Returns one of the entities in the stack
        Will unstack itself if there are less than 2 entities
        '''
        if self.stack:
            if len(self.stack) == 1:
                self.change_to_unstack()
            return self.stack.pop()
        else:
            return None

    def change_to_stack(self):
        '''Turn the parent entity into it's stacked form'''
        self.parent.name = self.stack_name
        self.parent.glyph = self.stack_glyph

    def change_to_unstack(self):
        '''Turn the parent entity into it's regular form'''
        self.parent.name = self.unstack_name 
        self.parent.glyph = self.unstack_glyph 

    def group_up(self, new_entity):
        '''
        Add the entity passed in to the stack if able, otherwise return False
        If the entity has a stack, add that stack to this
        '''
        if type(new_entity) == type(self.parent) and hasattr(new_entity, 'Group'):
            if not self.stack:
                self.change_to_stack()
            if new_entity.Group.stack:
                popped = new_entity.Group.pop_one()
                while popped != None:
                    self.stack.append(popped)
                    popped = new_entity.Group.pop_one()
            self.stack.append(new_entity)
            return True
        return False

    def check_for_group(self, entity, levelmanager):
        '''
        Pass an entity and remove it if it gets added to this stack
        '''
        level = levelmanager.Levels[entity.z]
        entitylist = level.EntityLayer[entity.row][entity.col]
        if not entity in entitylist:
            return
        if self.group_up(entity):
            levelmanager.remove_entity(entity)

class Health:
    '''
    Health component, if an entity needs a health bar
    '''
    def __init__(self, health):
        self.maxhealth = health
        '''Maximum for the health bar'''
        self.currenthealth = health
        '''Counter for current health'''
        self.alive = True
        '''True if health bar is above 0'''

    def __repr__(self):
        return f'({self.currenthealth}/{self.maxhealth})'

    def restore_max_health(self):
        '''Gives the entity full health'''
        self.currenthealth = self.maxhealth

    def change_health(self, amount):
        '''
        Changes the health bar by an amount

        Returns true if health change causes death
        '''
        if self.currenthealth + amount >= self.maxhealth:
            self.currenthealth = self.maxhealth
        else:
            self.currenthealth += amount
        if self.alive and self.currenthealth <= 0:
            self.alive = False

class Charge:
    '''
    Charge component, if an entity can run and charge
    '''
    def __init__(self, speed):
        self.charging = False
        '''If entity is currently charging'''
        self.distance = 0
        '''Distance covered by charge, needed for damage'''
        self.entityspeed = speed
        '''Keeps track of entity speed'''
        self.cost = round(speed/2)
        '''Energy cost for charging move'''

    def start(self, direction):
        '''Start the charge, sets direction'''
        self.charging = True
        self.direction = direction
    
    def end(self):
        '''Ends the charge, returns how much damage was dealt'''
        self.charging = False
        dmg = self.distance
        self.distance = 0
        return dmg, inventory.DamageType.BLUDGEON

class Body:
    '''
    Component for monsters that have physical bodies
    '''
    def __init__(self, corpse, fg, name, item=None, chance=100):
        self.corpse = corpse
        '''Corpse entity'''
        self.corpse.fg = fg
        '''Parent color'''
        self.corpse.name = name + ' ' + self.corpse.name
        '''Corpse name'''
        self.item = item
        '''Possible item drop'''
        self.chance = chance
        '''Chance of item drop'''

    def drop_corpse(self, levelmanager, pos, rng):
        '''Drop the corpse or an item'''
        if rng.randint(0, 100) <= self.chance:
            levelmanager.add_to_level(self.corpse, (pos[0],pos[1]), pos[2])
        elif self.item:
            levelmanager.add_to_level(self.item, (pos[0],pos[1]), pos[2])


