import itertools
import typeid
import animation
import config
import utility
import algo
import enum
import logging
import color

Logger = logging.getLogger(__name__)

class StatusEffect(enum.Enum):
    '''Entity status effects'''
    NONE = 0
    FROZEN = 1
    BLIND = 2
    POISON = 3

    def status_lookup(self):
        '''
        Returns the turn cooldown for status effects
        and if any color changes should happen
        '''
        if self == StatusEffect.NONE:
            return 0, None
        elif self == StatusEffect.FROZEN:
            return 8, color.COLOR.BLUE
        elif self == StatusEffect.BLIND:
            return 18, None
        elif self == StatusEffect.POISON:
            return 4, None
        return 0, None

class MoveAction(enum.Enum):
    '''Results of a move request'''
    INVALID = 0
    NOENERGY = 1
    ATTACKED = 2
    MOVED = 3
    PUSHED = 4
    INTERACT = 5

class Speed(enum.IntEnum):
    '''Corresponding energy costs for movements'''
    CRAWLING = 38
    VERY_SLOW = 30
    SLOW = 23
    AVERAGE = 17
    MEDIUM = 12
    SPEEDY = 7
    FAST = 4
    VERY_FAST = 2
    HYPER = 1

@enum.unique
class Layer(enum.IntEnum):
    FLOOR_LAYER = 0
    '''Stackable'''
    OPENDOOR_LAYER = 1
    '''Stackable'''
    PLANT_LAYER = 2
    '''Stackable'''
    STAIR_LAYER = 3
    '''Stackable, will be remembered by FOV'''
    OBJECT_LAYER = 4
    '''Stackable, will be remembered by FOV, can be picked up'''
    BARREL_LAYER = 5
    '''Not stackable, can be pushed'''
    MONSTER_LAYER = 6
    '''Not stackable, will auto attack'''
    DOOR_LAYER = 7
    '''Not stackable, FOV can't go through'''
    WALL_LAYER = 8
    '''Not stackable, will be remembered by FOV'''

class Size(enum.IntEnum):
    '''
    Size Types:
        1: very small, like darts
        2: small, like insects
        3: medium, hobbits or kobolds
        4: large, people
        5: very large, orcs or trolls
        6: giant, yep giants
        7: humongous, titans
    '''
    VERY_SMALL = 1
    SMALL = 2
    MEDIUM = 3
    LARGE = 4
    VERY_LARGE = 5
    GIANT = 6
    HUMONGOUS = 7

class Entity:
    '''
    Base entity class for all objects
    '''

    _id_gen = itertools.count(1)
    '''ID counter for all entities'''

    def __init__(self, typeid, name, glyph, layer, size, fg, bg=-1):
        self.id = next(Entity._id_gen)
        '''Unique ID'''
        self.typeid = typeid
        '''ID corresponding to the specific type of entity'''
        self.name = name
        '''Name of entity'''
        self.glyph = glyph
        '''Glyph for display'''
        self.fg = fg
        '''Foreground color'''
        self.bg = bg
        '''Background color'''
        self.row = -1
        '''Row position'''
        self.col = -1
        '''Column position'''
        self.z = -1
        '''Level z index'''
        self.idx = -1
        '''Index in entity layer'''
        self.layer = layer
        '''Layer level at which the entity resides'''
        self.turn = 0
        '''Keeps track of game turns'''
        self.size = size
        '''Size enum for the entity'''
        self.energy = 0
        '''Energy bank'''
        self.status = {}
        '''Map of current status effects and their respective cooldowns counters'''
        self.LevelManager = None
        Logger.debug(f'Creating new entity: {self} {self.pos()}')

    def __repr__(self):
        return f'[{self.typeid}|{self.name}|{self.id}|({self.row},{self.col},{self.z},{self.idx})]'
    
    def pos(self):
        '''Used for getting the entire position'''
        return [self.row, self.col, self.z, self.idx]

    def set_pos(self, row=-1, col=-1, z=-1, index=-1):
        '''Sets the position of the entity'''
        if row != -1:
            self.row = row
        if col != -1:
            self.col = col
        if z != -1:
            self.z = z
        if index != -1:
            self.idx = index

    def take_turn(self, animator, messager, menumanager, statemachine, rng, generator):
        '''
        Starting point of an entity's turn
        Default behavior is to dump all energy and do nothing
        '''
        if hasattr(self, 'Brain'):
            inventory = None
            if hasattr(self, 'Inventory'):
                inventory = self.Inventory
            self.do_action(
                animator,
                messager,
                menumanager,
                statemachine,
                self.Brain.get_action(
                    self.LevelManager.Levels[self.z],
                    [self.row,self.col],
                    self.energy,
                    rng,
                    self.speed,
                    self.status,
                    self.Inventory
                ),
                rng,
                generator
            )
        else:
            self.energy = 0

    def on_placed(self, messager):
        '''
        Hook gets called when an entity is placed on the level
        '''
        if self.LevelManager is None:
            Logger.error(f'{self}: Empty LevelManager!')
            return

        entitylist = self.LevelManager.Levels[self.z].EntityLayer[self.row][self.col]
        for ent in entitylist:
            if ent.id == self.id:
                continue
            # check to auto eat anything
            if (hasattr(ent, 'Edible') and ent.Edible is not None
                and hasattr(self, 'Health')):
                ent.Edible.get_eaten(self.LevelManager, messager, self)

        # check for auto pickup
        if hasattr(self, 'Inventory'):
            self.Inventory.autopickup(self.LevelManager, entitylist)

    def on_top(self, entity):
        '''
        Hook gets called when another entity is placed in the same square
        
        Base class checks for stacking
        '''
        if hasattr(self, 'Group'):
            self.Group.check_for_group(entity, self.LevelManager)

    def on_zchange(self, curr_level):
        '''Hook gets called when the entity changes z levels'''
        if hasattr(self, 'Brain'):
            self.Brain.level_change(curr_level)

    def on_apply(self,
                 cmd,
                 parent,
                 messager,
                 animator,
                 row, col, z,
                 generator):
        '''Default attempt to apply an entity'''
        pass

    def on_init(self, levelmanager, generator, rng):
        self.LevelManager = levelmanager
        self.Generator = generator
        self.RNG = rng

    def apply_status(self, messager, status_effect):
        '''Add a status effect to the entity'''
        if status_effect in self.status:
            return
        # can't be blinded with no eyes
        if status_effect == StatusEffect.BLIND and not hasattr(self, 'eyes'):
            return
        # can't be poisoned with no health
        if status_effect == StatusEffect.POISON and not hasattr(self, 'Health'):
            return
        Logger.info(f'Applying status effect: {status_effect}')
        messager.add_status_message(self.LevelManager.currentz,
                                    self,
                                    status_effect)
        self.status[status_effect], newbg = status_effect.status_lookup()
        if newbg is not None:
            self.bg = newbg

    def update_status(self, messager, animator, rng, generator):
        '''Triggers every turn, updates each status effect'''
        for status_effect in self.status.keys():
            self.status_effect_upkeep(status_effect)
            if status_effect == StatusEffect.POISON and hasattr(self, 'Health'):
                if self.Health.change_health(-1):
                    self.death(animator, messager)
                frames = []
                frames.append([
                    [self.glyph],
                ])
                anim = animation.Animation(
                    pos=self.pos(),
                    frames=frames,
                    delays=[config.POISON_ANIM_DELAY],
                    fg=self.fg,
                    bg=color.COLOR.GREEN
                )
                animator.queueUp(self.LevelManager, anim)
        self.status = {status: timer for status,timer in self.status.items() if timer > 0}

    def status_effect_upkeep(self, status_effect):
        '''
        Subtracts a turn from the active status effects
        Removes the status effect coloring upon expiration
        '''
        self.status[status_effect] -= 1
        if self.status[status_effect] <= 0:
            self.bg = -1

    def update_state(self):
        '''Gets called after initialization'''
        pass

    def move(self, pos, rng, generator):
        '''Entity moves to a new position'''
        if self.LevelManager.move_entity(self, pos):
            self.energy -= self.speed
            return MoveAction.MOVED
        else:
            return MoveAction.INVALID

    def movement(self, animator, messager, menumanager, statemachine, key, rng, generator):
        '''
        Handle the movement action
        Returns the result of the movement request
            0: invalid
            1: no energy
            2: moved
            3: attacked
            4: pushed
        '''
        # find next position
        row,col = utility.get_new_pos((self.row,self.col), key)

        # check energy cost
        if self.energy < self.speed:
            return MoveAction.NOENERGY

        # check validity
        if not self.LevelManager.within_level((row,col), self.z):
            return MoveAction.INVALID

        # if the entity is able to attack
        # check if there is an entity to attack
        entitylayer = self.LevelManager.Levels[self.z].EntityLayer
        _,entity = utility.get_max_entity(entitylayer[row][col])

        # anything on the monster layer should be able to be attacked
        if entity.layer == Layer.MONSTER_LAYER:

            # check for interactions
            if self.typeid == typeid.TID.PLAYER and hasattr(entity, 'Interact'):
                self.energy -= 1
                entity.Interact.talk(statemachine, menumanager)
                return MoveAction.INTERACT

            # must attack
            elif hasattr(self, 'Combat'):
                self.energy -= self.speed
                self.Combat.attack_melee(self,
                                         self.LevelManager,
                                         animator,
                                         messager,
                                         entity,
                                         rng,
                                         generator)
                return MoveAction.ATTACKED
            else:
                return MoveAction.INVALID

        # anything on the barrel layer should be pushed
        elif entity.layer == Layer.BARREL_LAYER:
            # if charging, break the barrel
            if hasattr(self, 'Charge') and self.Charge.charging:
                if not self.fight(animator,
                                  messager,
                                  key,
                                  rng,
                                  generator):
                    Logger.error('Invalid charge?')
                self.Charge.end()
                return MoveAction.ATTACKED
            # check if entity can be pushed
            nrow,ncol = utility.get_new_pos((row,col), key)
            if self.LevelManager.move_entity(entity, (nrow,ncol)):
                # if pushed, then move
                self.move((row,col), rng, generator)
                return MoveAction.PUSHED
            else:
                return MoveAction.INVALID

        # if there is a door, open it
        elif entity.layer == Layer.DOOR_LAYER:
            if hasattr(self, 'Charge') and self.Charge.charging:
                self.Charge.end()
            if entity.typeid == typeid.TID.DOOR:
                entity.toggle(self.LevelManager.Levels[self.z])
            return MoveAction.PUSHED

        # otherwise just move normally
        return self.move((row,col), rng, generator)

    def fire(self, animator, messager, event, rng, generator):
        '''Checks the inventory for the quiver item and starts the ranged attack'''
        # need inventory and combat component
        if not hasattr(self, 'Inventory') or not hasattr(self, 'Combat'):
            return
        if event[1].isdigit():
            # get the direction
            if self.energy < self.speed:
                Logger.info(f'[{self.name}|{self.id}]: Firing not enough energy')
                return
            # get the ammo entity
            fired_entity = self.Inventory.fire_quiver()
            if fired_entity is None:
                return
            # throw
            self.energy -= self.speed
            return self.Combat.attack_range(
                            self,
                            self.LevelManager,
                            animator,
                            messager,
                            fired_entity,
                            event[1],
                            rng,
                            self.row, self.col, self.z,
                            generator)
    
    def death(self, animator, message):
        '''Entities can add to this method to trigger on death actions'''

        # record that entity is removed from level
        self.LevelManager.permanently_remove_entity(self)

        # drop inventory items
        if hasattr(self, 'Inventory'):
            for item in self.Inventory.get_all_items():
                if item:
                    self.LevelManager.add_to_level(item, self.pos(), self.z)

        # drop corpse
        if hasattr(self, 'Body'):
            self.Body.drop_corpse(self.LevelManager, self.pos(), self.RNG)

        elif hasattr(self, 'Breakable'):
            self.Breakable.smash(self.LevelManager, self.pos(), self.RNG)


    def moveZ(self, animator, messager, incrementz, rng, generator):
        '''Move an to another z level'''
        if self.energy < self.speed:
            return
        # make sure there is a stairwell
        newz = self.z + incrementz
        for ent in self.LevelManager.Levels[self.z].EntityLayer[self.row][self.col]:
            if ent.name == 'Upstair' or ent.name == 'Downstair':
                # make sure there is a level to go to
                if newz >= len(self.LevelManager.Levels):
                    messager.add_level_fail_message(self.LevelManager.currentz,
                                                    self, 1)
                    return
                elif newz < 0:
                    messager.add_level_fail_message(self.LevelManager.currentz,
                                                    self, -1)
                    return
                # check if stair corresponds to the move
                if ((incrementz > 0 and ent.name == 'Upstair') or
                    (incrementz < 0 and ent.name == 'Downstair')):
                    # check if there is a monster/barrel above you
                    entitylayer = self.LevelManager.Levels[newz].EntityLayer
                    _,an_entity = utility.get_max_entity(entitylayer[self.row][self.col])
                    # fight on stairwell
                    if ((an_entity.layer == Layer.MONSTER_LAYER or
                        an_entity.layer == Layer.BARREL_LAYER) and
                        hasattr(self, 'Combat')):
                        # auto fight the entity
                        self.energy -= self.speed
                        self.Combat.attack_melee(self,
                                                 self.LevelManager,
                                                 animator,
                                                 messager,
                                                 an_entity,
                                                 rng,
                                                 generator)
                        return
                    # success
                    else:
                        newpos = [self.row, self.col]
                        if self.LevelManager.move_entity_z(self, newz, newpos):
                            messager.add_stair_message(self.LevelManager.currentz,
                                                       self, incrementz)
                            self.energy -= self.speed
                            return
        # stairwell not on this space
        messager.add_stair_fail_message(self.LevelManager.currentz,
                                        self, incrementz)

    def handle_inventory(self, messager, animator, event, rng, generator):
        '''Talks to the inventory component'''
        Logger.info(f'{self.Inventory}')
        if self.energy >= self.Inventory.cost:
            self.energy -= self.Inventory.cost
            self.Inventory.action(self, self.LevelManager, messager, event, animator,
                                  self.row, self.col, self.z, rng, generator)
            Logger.info(f'{self.Inventory}')

    def handle_charging(self, animator, messager, menumanager, statemachine, event, rng, generator):
        '''Talks to the charge component'''
        Logger.info('HANDLE CHARGING')
        # start the charge
        if event[0] == '5':
            self.Charge.start(int(event[1]))
        result = self.movement(animator,
                               messager,
                               menumanager,
                               statemachine,
                               self.Charge.direction,
                               rng,
                               generator)
        if result == MoveAction.INVALID:
            self.Charge.end()
        elif result == MoveAction.INTERACT:
            self.Charge.end()
        elif result == MoveAction.MOVED:
            self.Charge.distance += 1

    def fight(self, animator, messager, key, rng, generator):
        '''Purposely attack in a direction'''
        # find next position
        row,col = utility.get_new_pos((self.row,self.col), key)
        entitylayer = self.LevelManager.Levels[self.z].EntityLayer
        eidx,entity = utility.get_max_entity(entitylayer[row][col])
        # monsters or barrels can be damaged
        if ((entity.layer == Layer.MONSTER_LAYER or
             entity.layer == Layer.BARREL_LAYER) and
            hasattr(self, 'Combat')):
            self.energy -= self.speed
            self.Combat.attack_melee(self,
                                     self.LevelManager,
                                     animator,
                                     messager,
                                     entity,
                                     rng,
                                     generator)
            return MoveAction.ATTACKED
        return MoveAction.INVALID

    def close(self, messager, key):
        '''Try to close the door object nearby'''
        row,col = utility.get_new_pos((self.row,self.col), key)
        maxlayer = 0
        currlevel = self.LevelManager.Levels[self.z]
        door_idx = -1
        for ent in currlevel.EntityLayer[row][col]:
            if ent.layer > maxlayer:
                maxlayer = ent.layer
            if ent.typeid == typeid.TID.DOOR:
                door_idx = ent.idx
        if door_idx == -1:
            messager.add_no_door_message(self)
            return
        if maxlayer > Layer.OPENDOOR_LAYER:
            messager.add_blocked_door_message(self)
            return
        currlevel.EntityLayer[row][col][door_idx].toggle(currlevel)
    
    def do_action(self, animator, messager, menumanager, statemachine, event, rng, generator):
        '''Pass an event for the entity to preform a certain action'''

        # invalid event
        if not isinstance(event, str):
            return

        # do nothing event
        if event[0] == '`':
            return

        # don't even bother if dead
        if hasattr(self, 'Health') and not self.Health.alive:
            return

        if self.z == self.LevelManager.currentz:
            Logger.info(f'Do action {self} t:{self.turn}: "{event}" energy:{self.energy}')

        # check for status effects
        if StatusEffect.FROZEN in self.status:
            Logger.info(f'[{self.name}|{self.id}]: FROZEN')
            self.energy = 0
            return

        # Run
        # currently charging
        if hasattr(self, 'Charge') and self.Charge.charging:
            self.handle_charging(animator,
                                 messager,
                                 menumanager,
                                 statemachine,
                                 event, rng, generator)
        # starting the charge
        elif hasattr(self, 'Charge') and len(event) > 1 and event[0] == '5':
            self.handle_charging(animator,
                                 messager,
                                 menumanager,
                                 statemachine,
                                 event, rng, generator)
        # Walk
        elif event.isdigit():
            self.movement(animator,
                          messager,
                          menumanager,
                          statemachine,
                          int(event),
                          rng, generator)
        # Z
        elif event == '<': 
            self.moveZ(animator, messager, 1, rng, generator)
        elif event == '>':
            self.moveZ(animator, messager, -1, rng, generator)
        # Inventory
        elif (hasattr(self, 'Inventory') and
            ((len(event) > 1 and
                (event[0] == 'e' or event[0] == 'u' or event[0] == 'a' or event[0] == 'd')
              ) or
              event[0] == ',')):
            self.handle_inventory(messager, animator, event, rng, generator)
        # Throw
        elif event[0] == 't' and len(event) > 1:
            self.fire(animator, messager, event, rng, generator)
        # Fight
        elif event[0] == 'F' and len(event) > 1 and event[1].isdigit():
            self.fight(animator, messager, int(event[1]), rng, generator)
        # Close
        elif event[0] == 'c' and len(event) > 1 and event[1].isdigit():
            self.close(messager, int(event[1]))
        # Rest
        elif event == '.':
            self.energy = 0

