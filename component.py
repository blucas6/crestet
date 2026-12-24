import algo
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

class SpellLibrary:
    '''
    Part of the Inventory component
    Holds all spell retention rates
    '''
    def __init__(self):
        self.library = {}
        '''Dictionary of rune names and retention rates'''
        self.use_bonus = 10
        '''Retention gain from using a rune'''
        self.unlearn_bonus = 1
        '''Retention loss to other runes'''

    def use_rune(self, rune, rng):
        '''Use a rune and tweak retention rates'''
        success = False
        if rune.name not in self.library:
            self.library[rune.name] = 1
        if rng.randint(1,100) <= self.library[rune.name]:
            success = True
        for rune_name in self.library.keys():
            if rune_name == rune.name:
                self.library[rune_name] += self.use_bonus
            else:
                self.library[rune_name] -= self.unlearn_bonus
        return success

@enum.unique
class DamageType(enum.IntEnum):
    NONE     = 0
    BLUDGEON = 1
    PIERCING = 2
    SLASH    = 3
    FIRE     = 4
    SNOW     = 5
    POISON   = 6
    BLAST    = 7
    ENERGY   = 8

class Combat:
    '''Combat component, every entity that can engage in damage must have one'''
    def __init__(self):
        self.critical = 1
        '''Critical hit'''
        self.base_melee_accuracy = 60
        '''Roll under this number to hit on a melee attack'''
        self.base_throw_accuracy = 40
        '''Roll under this number to hit on a ranged attack'''
        self.resistances = {}
        '''Resistance library'''
        self.evade = 10
        '''Roll under this to evade the attack'''

    def take_damage(self, inventory, damage):
        '''Return the damage actually taken after subtracting for armor and resistances'''
        if damage > 0:
            damage -= inventory.calculate_armor()
            if damage <= 0:
                return 1
        return damage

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
        success = AttackResult.FAIL
        entitylayer = levelmanager.Levels[z].EntityLayer
        direction = utility.ONE_LAYER_CIRCLE[int(direction_key)-1]
        objr = start_row
        objc = start_col
        # figure out where it lands
        while True:
            r,c = objr + direction[0], objc + direction[1]
            if r < 0 or c < 0 or r >= len(entitylayer) or c >= len(entitylayer[0]):
                break
            if entitylayer:
                maxlayer = utility.get_max_layer(entitylayer[r][c])
                if (maxlayer == layer.Layer.MONSTER_LAYER or
                    maxlayer == layer.Layer.BARREL_LAYER):
                    objr, objc = r, c
                    # stop only if it passes the accuracy check
                    rng_throw = rng.randint(1,100)
                    throw_accuracy = self.base_throw_accuracy
                    if hasattr(parent, 'Inventory'):
                        throw_accuracy = parent.Inventory.calculate_throw_accuracy(
                                self.base_throw_accuracy, projectile)
                    Logger.info(f'THROW: {parent}  RNG:{rng_throw} <= ACC:{throw_accuracy}')
                    if rng_throw <= throw_accuracy:
                        success = AttackResult.SUCCESS
                        break
                elif maxlayer == layer.Layer.WALL_LAYER:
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
        attacktraits = AttackTraits(result=success,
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
        if success == AttackResult.SUCCESS:
            # get projectile damage
            if hasattr(parent, 'Inventory'):
                damage,dmgtype = parent.Inventory.calculate_range_damage(projectile)
            else:
                damage = projectile.size * 2
                dmgtype = DamageType.BLUDGEON

            Logger.info(f'THROW: {parent}  DMG: {damage} TYPE:{dmgtype}')
            attacktraits.damage = damage
            attacktraits.dmgtype = dmgtype

            # apply damage
            for victim in levelmanager.Levels[z].EntityLayer[objr][objc]:
                if hasattr(victim, 'Health') or hasattr(victim, 'Breakable'):
                    messenger.add_projectile_message(victim.z, projectile, victim)
                self.deal_damage(parent,
                                 levelmanager,
                                 messenger,
                                 victim,
                                 attacktraits.damage,
                                 attacktraits.dmgtype)

    def attack_melee(self, parent, levelmanager, messenger, victim, rng):
        '''Attack the entity passed in'''

        # CHARGE
        if hasattr(parent, 'Charge') and parent.Charge.charging:
            damage, dmgtype = parent.Charge.end()
            messenger.add_attack_message(parent.z, parent, victim, 'charge', 'charges')
            self.deal_damage(parent,
                             levelmanager,
                             messenger,
                             victim,
                             damage,
                             dmgtype)

        # INVENTORY
        elif hasattr(parent, 'Inventory'):

            # MAINHAND
            attacktraits = parent.Inventory.roll_mainHand_attack(rng,
                                                     self.base_melee_accuracy)
            if attacktraits.result != AttackResult.INVALID:
                self.handle_melee_attack(parent,
                                         levelmanager,
                                         messenger,
                                         victim,
                                         attacktraits,
                                         rng)
                # OFFHAND
                attacktraits = parent.Inventory.roll_offHand_attack(rng,
                                                        self.base_melee_accuracy)
                self.handle_melee_attack(parent,
                                         levelmanager,
                                         messenger,
                                         victim,
                                         attacktraits,
                                         rng)
            else:
                # ABILITY
                attacktraits = parent.Inventory.roll_ability_attack(rng,
                                                        self.base_melee_accuracy)
                self.handle_melee_attack(parent,
                                         levelmanager,
                                         messenger,
                                         victim,
                                         attacktraits,
                                         rng)

    def handle_melee_attack(self, parent, levelmanager, messenger, victim, atraits, rng):
        '''Deal with a melee attack based on the attack traits'''
        # SUCCESS
        if atraits.result == AttackResult.SUCCESS:
            # damage
            messenger.add_attack_message(parent.z, parent, victim,
                                atraits.you_action, atraits.it_action)
            Logger.info(f'Attack Melee: {parent} {victim} MainHand dmg:{atraits.damage}')
            self.deal_damage(parent,
                             levelmanager,
                             messenger,
                             victim,
                             atraits.damage,
                             atraits.dmgtype)
            Logger.info(f'APPLY: {atraits.item}')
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
                damage = victim.Combat.take_damage(victim.Inventory, damage)

            Logger.info(f'{parent} dealing damage to {victim}: {damage} {damage_type.name}')

            # check for kill
            if victim.Health.change_health(-damage):
                victim.death()
                messenger.add_kill_message(levelmanager.currentz, parent, victim)
                # gain xp
                if hasattr(parent, 'Leveling') and hasattr(victim, 'xp'):
                    parent.Leveling.gain_xp(victim.xp, parent, messenger, levelmanager)

        # or victim must be breakable
        elif hasattr(victim, 'Breakable'):
            Logger.info(f'{parent} hitting {victim} : {damage} {damage_type}')

            # check for break
            if victim.Breakable.change_dmg(damage):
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
            return True
        return False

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

    def level_up(self, parent_entity, messenger, levelmanager):
        '''Activates when the entity goes to the next level'''
        self.curr_level += 1
        messenger.add_level_up_message(levelmanager.currentz, parent_entity)
        # increase max health
        if hasattr(parent_entity, 'Health'):
            parent_entity.Health.maxhealth += 1
        # health restore
        if hasattr(parent_entity, 'Health'):
            parent_entity.Health.restore_max_health()

    def gain_xp(self, xp, parent_entity, messenger, levelmanager):
        '''Send experience points to the component'''
        self.xp += xp
        while self.xp >= self.nextlv:
            self.xp -= self.nextlv
            self.nextlv *= self.scale_factor
            self.level_up(parent_entity, messenger, levelmanager)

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
            if not hasattr(self.parent_entity, 'PlantStage'):
                levelmanager.remove_entity(self.parent_entity)

class ApplyInfo(enum.Enum):
    '''
    Used to request more information for applying a certain item
    Necessary to get user input for the player
    '''
    NONE = 0
    DIRECTION = 1

class ItemType(enum.Enum):
    '''
    Inventory needs to know types of items to slot them correctly
    No equip sends straight to the bag
    '''
    QUIVER = 0
    HEAD = 1
    BODY = 2
    FEET = 3
    HAND = 4
    ABILITY = 5
    NOEQUIP = 6

class Inventory:
    '''
    Inventory component, for entities that can hold items
    '''
    def __init__(self, autopickuplist=[]):
        self.quiver = None
        '''Item in quiver'''
        self.mainHand = None
        '''Item in main hand'''
        self.offHand = None
        '''Item in off hand'''
        self.head = None
        '''Item on head'''
        self.body = None
        '''Item on body'''
        self.feet = None
        '''Item on feet'''
        self.ability = None
        '''Not items, but will be used as an attack if weaponless'''
        self.contents = []
        '''Contents of bag'''
        self.maxcontents = 10
        '''Max amount of items in bag'''
        self.cost = 1
        '''Cost of using the inventory'''
        self.autopickuplist = autopickuplist
        '''Items that should be picked up automatically'''
        self.SpellLibrary = SpellLibrary()
        '''Component to save all retention rates'''

    def get_all_items(self, ability=False):
        '''Returns all items, by default does not return the ability'''
        items = [self.quiver, self.mainHand, self.offHand, self.head, self.body,
                self.feet] + self.contents
        if ability:
            items.append(self.ability)
        return items

    def get_all_runes(self):
        contents = set()
        library = {}
        for idx,invitem in enumerate(self.contents):
            if 'Rune' in invitem.name:
                contents.add(invitem.name)
                char = chr(idx + 97)
                library[invitem.name] = char
        return contents, library

    def autopickup(self, levelmanager, entitylist):
        '''
        Check entity list for any items to pick up
        '''
        idx = 0
        while idx < len(entitylist):
            ent = entitylist[idx]
            # check if any names match
            for name in self.autopickuplist:
                if name in ent.name:
                    self.collect(ent)
                    # this modifies the entity list size
                    levelmanager.remove_entity(entitylist[idx])
                    idx -= 1
            idx += 1

    def __repr__(self):
        '''Print the inventory to logger'''
        show = 'Inventory\n'
        show += f' Quiver: {self.quiver}\n'
        show += f' Main Hand: {self.mainHand}\n'
        show += f' Off Hand: {self.offHand}\n'
        show += f' Head: {self.head}\n'
        show += f' Body: {self.body}\n'
        show += f' Feet: {self.feet}\n'
        show += f' Bag:\n'
        for ent in self.contents:
            show += f'  {ent.name}\n'
        show += f'Inventory end\n'
        return show
    
    def get_entity_from_key(self, char):
        '''
        For a certain key, return the item in the inventory
        
        Returns None if the key does not correspond to an inventory item
        '''
        entity = None
        try:
            if char == 'Q':
                entity = self.quiver
            elif char == 'M':
                entity = self.mainHand
            elif char == 'O':
                entity = self.offHand
            elif char == 'H':
                entity = self.head
            elif char == 'B':
                entity = self.body
            elif char == 'F':
                entity = self.feet
            elif char == 'A':
                entity = self.ability
            else:
                key = ord(char) - 97
                Logger.info(f'Inventory key: {key} {char}')
                if key < len(self.contents):
                    entity = self.contents[key]
                else:
                    raise
        except Exception:
            return None, False
        return entity, True

    def remove_from_bag(self, entity):
        '''Delete an entity from the bag'''
        for ix,ent in enumerate(self.contents):
            if ent.id == entity.id:
                del self.contents[ix]
                break

    def equip(self, entity):
        '''
        Pass in an entity to place it in the correct slot
        '''

        if not hasattr(entity, 'ItemTraits'):
            return
        
        itemtype = entity.ItemTraits.itemtype
        if itemtype == ItemType.NOEQUIP:
            return
        
        # delete an entity if it came from the bag, it will be placed
        self.remove_from_bag(entity)

        # QUIVER
        if itemtype == ItemType.QUIVER and (not self.quiver or self.quiver.id != entity.id):
            if self.quiver:
                self.add_to_bag(self.quiver)
            self.quiver = entity
        # WEARABLE
        elif itemtype == ItemType.HEAD and (not self.head or self.head.id != entity.id):
            if self.head:
                self.add_to_bag(self.head)
            self.head = entity
        elif itemtype == ItemType.BODY and (not self.body or self.body.id != entity.id):
            if self.body:
                self.add_to_bag(self.body)
            self.body = entity
        elif itemtype == ItemType.FEET and (not self.feet or self.feet.id != entity.id):
            if self.feet:
                self.add_to_bag(self.feet)
            self.feet = entity
        # MAIN / OFF HAND
        elif itemtype == ItemType.HAND:
            # equipping the main hand does nothing
            # equipping the off hand, send it to the main hand
            # send the main hand to the bag
            if self.offHand and self.offHand.id == entity.id:
                if self.mainHand:
                    self.add_to_bag(self.mainHand)
                self.mainHand = entity
                self.offHand = None
            # equipping from the bag, send it to the main hand
            # send the main hand to the off hand
            elif not self.mainHand or self.mainHand.id != entity.id:
                if self.offHand:
                    self.add_to_bag(self.offHand)
                if self.mainHand:
                    self.offHand = self.mainHand
                self.mainHand = entity
        # ABILITY
        elif itemtype == ItemType.ABILITY and (not self.ability or self.ability != entity.id):
            self.ability = entity
    
    def unequip(self, entity):
        '''
        Pass in an entity and set the corresponding slot to empty and place
        the entity into the bag
        '''
        if self.quiver and self.quiver.id == entity.id:
            self.quiver = None
        elif self.head and self.head.id == entity.id:
            self.head = None
        elif self.body and self.body.id == entity.id:
            self.body = None
        elif self.feet and self.feet.id == entity.id:
            self.feet = None
        elif self.mainHand and self.mainHand.id == entity.id:
            self.mainHand = None
        elif self.offHand and self.offHand.id == entity.id:
            self.offHand = None
        self.add_to_bag(entity) 

    def collect(self, entity):
        '''Entrance for items being added into the inventory'''

        if hasattr(entity, 'ItemTraits'):
            itemtype = entity.ItemTraits.itemtype
            # try to add it to the correct slot
            if itemtype == ItemType.QUIVER:
                if self.add_to_quiver(entity):
                    return
            if itemtype == ItemType.HAND:
                if self.mainHand is None:
                    self.mainHand = entity
                    return
                if self.offHand is None:
                    self.offHand = entity
                    return
            if itemtype == ItemType.BODY:
                if self.body is None:
                    self.body = entity
                    return
            if itemtype == ItemType.HEAD:
                if self.head is None:
                    self.head = entity
                    return
            if itemtype == ItemType.FEET:
                if self.feet is None:
                    self.feet = entity
                    return

        # default to bag
        self.add_to_bag(entity)

    def add_to_bag(self, entity):
        '''Handles adding objects directly to the bag'''

        # check for grouping first before adding to bag
        if hasattr(entity, 'Group'):
            for ent in self.contents:
                if hasattr(ent, 'Group'):
                    if ent.Group.group_up(entity):
                        Logger.info(f'Inventory grouped: {ent} {entity}')
                        return

        # default is add to bag
        self.contents.append(entity)

    def drop(self, parent, levelmanager, entity):
        '''Place an entity to the ground'''
        self.remove_from_bag(entity)
        if self.quiver and self.quiver.id == entity.id:
            self.quiver = None
        elif self.head and self.head.id == entity.id:
            self.head = None
        elif self.body and self.body.id == entity.id:
            self.body = None
        elif self.feet and self.feet.id == entity.id:
            self.feet = None
        elif self.mainHand and self.mainHand.id == entity.id:
            self.mainHand = None
        elif self.offHand and self.offHand.id == entity.id:
            self.offHand = None

        levelmanager.place_entity(parent.z, entity, (parent.row,parent.col))

    
    def pickup(self, parent, levelmanager):
        '''Pick up ONE entity from the ground'''
        entitylist = levelmanager.Levels[parent.z].EntityLayer[parent.row][parent.col]
        for ent in entitylist:
            if ent.layer == layer.Layer.OBJECT_LAYER:
                self.collect(ent)
                levelmanager.remove_entity(ent)
                break

    def action(self, parent, levelmanager, messenger, event, row, col, z, rng):
        '''Handle an inventory action'''
        cost = self.cost
        action = event[0]
        if len(event) > 1:
            key = event[1]
            cmd = event[2:]
            entity,valid = self.get_entity_from_key(key)
            if entity is None or not valid:
                messenger.add_text('Invalid inventory key!')
                return
            # Equip
            if action == 'e':
                Logger.info(f'Equipping: {entity}')
                self.equip(entity)
            # Unequip
            elif action == 'u':
                Logger.info(f'Unequipping: {entity}')
                self.unequip(entity)
            # Apply
            elif action == 'a':
                Logger.info(f'Applying: {entity}')
                success = self.apply(entity, cmd, parent,
                                     row, col, z, messenger, rng)
                if success:
                    cost = parent.speed
            # Drop
            elif action == 'd':
                Logger.info(f'Drop: {entity}')
                self.drop(parent, levelmanager, entity)
        else:
            # Pick up
            if action == ',':
                Logger.info(f'Pick up')
                self.pickup(parent, levelmanager)
        return cost

    def apply(self, entity, cmd, parent, row, col, z, messenger, rng):
        '''Trigger the apply on an entity'''
        success = False
        result = entity.on_apply(cmd, parent, row, col, z)
        if result is None:
            messenger.add_text('Nothing happens')
        if 'Rune' in entity.name:
            success = True
            keep_rune = self.SpellLibrary.use_rune(entity, rng)
            if not keep_rune:
                self.contents = [item for item in self.contents if item.id != entity.id]
        return success

    def get_apply_info(self, char):
        '''Return the ApplyInfo data for an object'''
        entity = None
        if char == 'Q':
            entity = self.quiver
        elif char == 'M':
            entity = self.mainHand
        elif char == 'O':
            entity = self.offHand
        elif char == 'H':
            entity = self.head
        elif char == 'B':
            entity = self.body
        elif char == 'F':
            entity = self.feet
        elif char == 'A':
            entity = self.ability
        else:
            key = ord(char) - 97
            Logger.info(f'Inventory key: {key} {char}')
            if key < len(self.contents):
                entity = self.contents[key]
            else:
                raise
        if entity and hasattr(entity, 'ApplyInfo'):
            return entity.ApplyInfo
        return None

    def get_firing_actions(self, projectile):
        '''Returns the firing action string, defaults to throw'''
        if self.mainHand and hasattr(self.mainHand, 'ItemTraits'):
            mtraits = self.mainHand.ItemTraits
            if projectile.typeid in mtraits.fire_bonus_items:
                return mtraits.fire_you_action, mtraits.fire_it_action
            elif self.offHand and hasattr(self.offHand, 'ItemTraits'):
                otraits = self.offHand.ItemTraits
                if projectile.typeid in otraits.fire_bonus_items:
                    return otraits.fire_you_action, otraits.fire_it_action
        return 'throw', 'throws'

    def get_item_melee_dmg(self, item):
        '''Returns the damage and damage type'''
        if item and hasattr(item, 'ItemTraits'):
            return item.ItemTraits.melee_damage, item.ItemTraits.melee_damage_type
        return 0, None

    def calculate_melee_damage(self):
        '''Get the damage based off of the inventory objects'''
        dmg = 0
        if self.mainHand:
            mhdmg,_ = self.get_item_melee_dmg(self.mainHand)
            dmg += mhdmg
            if self.offHand:
                ohdmg,_ = self.get_item_melee_dmg(self.offHand)
                dmg += ohdmg
        elif self.ability:
            admg,_ = self.get_item_melee_dmg(self.ability)
            dmg += admg
        return dmg

    def calculate_range_damage(self, projectile):
        '''Get the damage based off projectile and support items'''
        dmg = 0
        dmgtype = None
        if projectile and hasattr(projectile, 'ItemTraits'):
            dmg += projectile.ItemTraits.throw_damage
            dmgtype = projectile.ItemTraits.throw_damage_type
        if projectile and dmg == 0:
            dmg += projectile.size * 2
            dmgtype = DamageType.BLUDGEON
        return dmg,dmgtype

    def calculate_melee_accuracy(self, base_accuracy):
        '''Get the total melee accuracy'''
        accuracy = base_accuracy
        if self.mainHand and hasattr(self.mainHand, 'ItemTraits'):
            accuracy += self.mainHand.ItemTraits.accuracy
            if self.offHand and hasattr(self.offHand, 'ItemTraits'):
                accuracy += self.offHand.ItemTraits.accuracy
        elif self.ability and hasattr(self.ability, 'ItemTraits'):
            accuracy += self.ability.ItemTraits.accuracy
        if self.body and hasattr(self.body, 'ItemTraits'):
            accuracy += self.body.ItemTraits.accuracy
        return accuracy

    def calculate_throw_accuracy(self, base_accuracy, projectile):
        '''Get the total range accuracy'''
        fire_accuracy_bonus = 0
        accuracy = base_accuracy
        if projectile:
            if self.mainHand and hasattr(self.mainHand, 'ItemTraits'):
                accuracy += self.mainHand.ItemTraits.accuracy
                if projectile.typeid in self.mainHand.ItemTraits.fire_bonus_items:
                    fire_accuracy_bonus += self.mainHand.ItemTraits.fire_accuracy
                if self.offHand and hasattr(self.offHand, 'ItemTraits'):
                    accuracy += self.offHand.ItemTraits.accuracy
                    if (projectile.typeid in self.offHand.ItemTraits.fire_bonus_items and
                        fire_accuracy_bonus == 0):
                        fire_accuracy_bonus += self.offHand.ItemTraits.fire_accuracy
            elif self.ability and hasattr(self.ability, 'ItemTraits'):
                accuracy += self.ability.ItemTraits.accuracy
            if self.body and hasattr(self.body, 'ItemTraits'):
                accuracy += self.body.ItemTraits.accuracy
        accuracy += fire_accuracy_bonus
        if accuracy < 0:
            accuracy = 0
        if accuracy >= 100:
            accuracy = 99
        return accuracy

    def calculate_armor(self):
        '''Get the total armor reduction'''
        reduction = 0
        if self.head and hasattr(self.head, 'ItemTraits'):
            reduction += self.head.ItemTraits.armor
        if self.body and hasattr(self.body, 'ItemTraits'):
            reduction += self.body.ItemTraits.armor
        if self.feet and hasattr(self.feet, 'ItemTraits'):
            reduction += self.feet.ItemTraits.armor
        return reduction

    def roll_melee_attack(self, item, rng, base_accuracy):
        '''Create the attack traits structure based on the roll'''
        attacktraits = AttackTraits()
        if item:
            attacktraits.item = item
            attacktraits.result = AttackResult.FAIL
            roll = rng.randint(1,100)
            if roll <= self.calculate_melee_accuracy(base_accuracy):
                attacktraits.result = AttackResult.SUCCESS
                attacktraits.damage, attacktraits.dmgtype = self.get_item_melee_dmg(item)
                if hasattr(item, 'ItemTraits'):
                    attacktraits.you_action = item.ItemTraits.melee_you_action
                    attacktraits.it_action = item.ItemTraits.melee_it_action
                else:
                    attacktraits.you_action = 'slap'
                    attacktraits.it_action = 'slaps'
        return attacktraits

    def roll_mainHand_attack(self, rng, base_accuracy):
        '''Wrapper for main hand item'''
        return self.roll_melee_attack(self.mainHand, rng, base_accuracy)

    def roll_offHand_attack(self, rng, base_accuracy):
        '''Wrapper for off hand item'''
        return self.roll_melee_attack(self.offHand, rng, base_accuracy)

    def roll_ability_attack(self, rng, base_accuracy):
        '''Wrapper for ability'''
        return self.roll_melee_attack(self.ability, rng, base_accuracy)

    def add_to_quiver(self, entity):
        '''Tries to add an item to the quiver, returns False if it cannot'''
        # try to slot it
        if self.quiver is None:
            self.quiver = entity
            return True
        # try to group on it
        elif hasattr(self.quiver, 'Group'):
            if self.quiver.Group.group_up(entity):
                return True
        return False
    
    def has_ammo(self):
        '''Simple check if there is ammo for the quiver to shoot'''
        if self.quiver is None:
            return False
        return True
    
    def fire_quiver(self):
        '''
        Returns the entity being fired from the quiver
        Returns None if there is no entity
        '''
        if self.quiver is None:
            return None
        elif hasattr(self.quiver, 'Group'):
            entity = self.quiver.Group.pop_one()
            if entity is None:
                entity = self.quiver
                self.quiver = None
            return entity
        else:
            entity = self.quiver
            self.quiver = None
            return entity 

    def has_key(self):
        '''Check if inventory has a key'''
        for it in self.contents:
            if it.typeid == typeid.TID.KEY:
                return True
        return False
    
    def get_key(self):
        '''Get a key in the inventory'''
        key = None
        for idx,it in enumerate(self.contents):
            if it.typeid == typeid.TID.KEY:
                key = self.contents.pop(idx)
                break
        return key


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
            return True
        return False

class AttackResult(enum.IntEnum):
    INVALID = -1
    FAIL = 0
    SUCCESS = 1

@dataclasses.dataclass
class AttackTraits:
    item: typing.Any = None
    result: AttackResult = AttackResult.INVALID
    damage: int = 0
    dmgtype: DamageType = DamageType.NONE
    you_action: str = ''
    it_action: str = ''

@dataclasses.dataclass
class ItemTraits:
    itemtype: ItemType

    melee_damage: int = 0
    melee_damage_type: DamageType = DamageType.NONE 
    melee_you_action: str = 'smack'
    melee_it_action: str = 'smacks'

    throw_damage: int = 0 
    throw_damage_type: DamageType = DamageType.NONE
    throw_you_action: str = 'throw'
    throw_it_action: str = 'throws'

    accuracy: int = 0 

    armor: int = 0 

    apply_damage: int = 0 

    fire_damage: int = 0
    fire_accuracy: int = 0
    fire_bonus_items: list[typeid.TID] = dataclasses.field(default_factory=list)
    fire_you_action: str = 'shoot'
    fire_it_action: str = 'shoots'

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
        return dmg, DamageType.BLUDGEON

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


