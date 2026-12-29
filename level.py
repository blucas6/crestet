import config
import layer 
import typeid
import utility
import item
import message
import timing
import player
import entity as e
import biosphere
import logging

Logger = logging.getLogger(__name__)

class LevelDifficulty:
    '''Keep track of level difficulty'''
    def __init__(self, z) -> None:
        self.max = int(1 + (z+1) + (z+1)/2)
        '''Level max difficulty'''
        self.current = 0
        '''Level current difficulty'''

class MonsTracker:
    '''Track monsters on the level'''
    def __init__(self, z):
        self.z = z
        '''Z level'''
        self.level_cleared = False
        '''If level was cleared for the first time'''
        self.total_mons = 0
        '''Total monsters on the level'''
        self.total_mons_last = 0
        '''Total monsters on the level from last turn'''

    def add_mon(self):
        '''Add a monster to the amount'''
        self.total_mons += 1

    def remove_mon(self):
        '''Remove a monster from the amount'''
        self.total_mons -= 1
        if self.total_mons < 0:
            self.total_mons = 0
    
    def upkeep(self, playerpos):
        '''Update the total monster number and check for clearing'''
        if (not self.level_cleared and
                self.total_mons_last > 0 and
                self.total_mons <= 0):
            self.level_cleared = True
        self.total_mons_last = self.total_mons

class Level:
    def __init__(self, rows, cols, z, generator, messenger):
        self.rows = rows
        '''Total height of the level'''
        self.cols = cols
        '''Total width of the level'''
        self.z = z
        '''Level index'''
        self.EntityLayer = [[[] for _ in range(self.cols)]
                                for _ in range(self.rows)]
        '''Holds all entities on the level'''
        self.LightLayer = [[0 for _ in range(self.cols)]
                                for _ in range(self.rows)]
        '''Tracks all lit spaces on level'''
        self.LevelDifficulty = LevelDifficulty(self.z)
        '''Level difficulty'''
        self.MonsTracker = MonsTracker(self.z)
        '''Track monsters and level clear'''
        self.regen_timer = [config.LEVEL_REGEN_TURNS, config.LEVEL_REGEN_TURNS]
        '''How quickly monsters regenerate'''
        self.player_has_visited = False
        '''Track if player has entered the level'''
        self.key_spawned = False
        '''Should a key spawn upon level clear'''
        self.spawn_classes = []
        '''Types of monsters that can spawn'''
        self.special_message = ''
        self.Generator = generator
        '''Connection to generator'''
        self.Messenger = messenger

    def add_entity_record(self, entity, levelmanager, rng):
        '''Record an entity entering the level'''
        if entity.layer == layer.Layer.MONSTER_LAYER:
            # check for a special entrance message
            if entity.typeid == typeid.TID.PLAYER and self.special_message:
                self.Messenger.add_text(self.special_message)

            # track when player first visits the level
            # adjust level difficulty based on player level
            if entity.typeid == typeid.TID.PLAYER and not self.player_has_visited:
                self.player_has_visited = True
                # spawn more monsters if the player is under leveled
                if hasattr(entity, 'Leveling'):
                    plevel = entity.Leveling.curr_level
                    new_difficulty = int(1 + plevel + plevel/2)
                    if new_difficulty > self.LevelDifficulty.max:
                        Logger.info(f'Adding difficulty: {self.LevelDifficulty.max} -> {new_difficulty}')
                        self.Generator.generate_mons(self.spawn_classes,
                                                     self,
                                                     self.LevelDifficulty.max,
                                                     new_difficulty)
                        self.LevelDifficulty.max = new_difficulty
            # update level difficulty based on monsters
            elif entity.typeid != typeid.TID.PLAYER:
                self.MonsTracker.add_mon()
                self.LevelDifficulty.current += entity.difficulty

    def remove_entity_record(self, entity):
        '''Record an entity leaving the level'''
        if entity.layer == layer.Layer.MONSTER_LAYER and entity.typeid != typeid.TID.PLAYER:
            self.MonsTracker.remove_mon()
            self.LevelDifficulty.current -= entity.difficulty
            Logger.info(f'removing: {entity} mon:{self.MonsTracker.total_mons} cd:{self.LevelDifficulty.current}')

    def upkeep(self, messenger, playerpos, fovpoints):
        '''Do level upkeep'''

        # check if level has been cleared
        self.MonsTracker.upkeep(playerpos)

        if self.MonsTracker.level_cleared and not self.key_spawned:
            messenger.add_level_clear_message(self.z, playerpos)
            self.key_spawned = True
            self.Generator.generate_key(self)

        # spawn new monsters if level is cleared
        if (self.MonsTracker.level_cleared and
            self.LevelDifficulty.current < self.LevelDifficulty.max):
            self.regen_timer[0] -= 1
            if self.regen_timer[0] <= 0:
                self.regen_timer[0] = self.regen_timer[1]
                self.Generator.generate_mon_amount(self.spawn_classes,
                                                   self,
                                                   self.LevelDifficulty.current,
                                                   self.LevelDifficulty.max,
                                                   1, fovpoints)

class LevelManager:
    '''
    Contains all level objects and handles all level interactions
    '''
    def __init__(self):
        self.totallevels = 0
        '''Total amount of levels in tower'''
        self.currentz = -1
        '''Current z level the player is on'''
        self.levelrows = 0
        '''Each level row amount'''
        self.levelcols = 0
        '''Each level column amount'''
        self.Levels: list[Level] = []
        '''Holds all level objects'''
        self.Player: player.Player = None
        '''Player object'''
        self.Messenger = None
        '''Connection to message queue from game'''
        self.Generator = None
        self.Display = None
        self.Animator = None
        self.MenuManager = None
        self.StateMachine = None
        self.RNG = None
    
    def init(self,
             levelrows, levelcols,
             messenger,
             generator,
             display,
             animator,
             menumanager,
             statemachine,
             rng):
        self.levelrows = levelrows
        self.levelcols = levelcols
        self.Messenger = messenger
        self.Generator = generator
        self.Display = display
        self.Animator = animator
        self.MenuManager = menumanager
        self.StateMachine = statemachine
        self.RNG = rng
        self.Levels = []
        self.Player = player.Player()
        '''
        self.Player.on_init(self,
                            self.Generator,
                            self.RNG,
                            self.Animator,
                            self.Messenger,
                            self.MenuManager,
                            self.StateMachine)
                            '''

    def place_player(self, playerpos, playerz):
        '''
        Place the player on the level

        Setting the currentz tells the displayer what level to view
        '''
        self.add_to_level(self.Player, playerpos, playerz)
        self.currentz = playerz

    def add_to_level(self, entity, pos, z, overwrite=False):
        '''Adds an entity to the level and calls the init hook'''
        entity.on_init(self,
                       self.Generator,
                       self.RNG,
                       self.Animator, 
                       self.Messenger,
                       self.MenuManager,
                       self.StateMachine)
        success = self.place_entity(z, entity, pos, overwrite)
        if success:
            self.Levels[z].add_entity_record(entity, self, self.RNG)
        return success

    def place_entity(self, z, entity, pos, overwrite=False):
        '''Place an entity into the level'''

        if not entity:
            Logger.error(f'Error: cannot place null entity')
            return False

        if z < 0 or z >= len(self.Levels):
            return False

        level = self.Levels[z]

        if not self.is_entity_pos_valid(level, entity, pos, overwrite=overwrite):
            Logger.error(f'Error: Entity {entity.name} cannot be placed: {pos} z:{z}')
            return False
        
        r = pos[0]
        c = pos[1]

        # if overwriting, reset the index 
        if overwrite == True:
            level.EntityLayer[r][c] = [entity]
            entity.set_pos(r, c, level.z, 0)
        # if adding, append to the end
        else:
            # check max entity count, excess objects will be deleted
            entity_amount = len(level.EntityLayer[r][c])
            deleteidx = 0
            while entity_amount+1 > config.LEVELMAX_ENTITIES:
                check_ent = level.EntityLayer[r][c][deleteidx]
                if check_ent.layer == layer.Layer.OBJECT_LAYER:
                    Logger.warning(f'CULLING: {check_ent}')
                    self.remove_entity(check_ent)
                entity_amount = len(level.EntityLayer[r][c])
                deleteidx += 1
            # once there is room, place the entity
            level.EntityLayer[r][c].append(entity)
            idx = len(level.EntityLayer[r][c])-1
            entity.set_pos(r, c, level.z, idx)
            # trigger the on placed hook because entity was placed
            entity.on_placed()
            # trigger the on top hook because entity was placed on top of other entities
            for ent in level.EntityLayer[r][c]:
                if ent.id != entity.id:
                    ent.on_top(entity)
        Logger.debug(f'Entity {entity} placed at {level.EntityLayer[r][c]}')
        return True

    def is_entity_pos_valid(self, level, entity, pos, overwrite=False):
        '''Checks if an entity and a new position would be valid'''
        
        if not pos:
            return False

        if not self.within_level(pos, level.z):
            return False

        # if overwriting, specific position will always work
        if overwrite:
            return True

        # if there is nothing, placement works
        if len(level.EntityLayer[pos[0]][pos[1]]) == 0:
            return True

        # if square already has a high layer, can't place
        maxlayer = utility.get_max_layer(level.EntityLayer[pos[0]][pos[1]])
        if maxlayer >= layer.Layer.WALL_LAYER:
            return False
        # barrels and monsters cannot be placed on each other
        if (maxlayer >= layer.Layer.BARREL_LAYER and
            (entity.layer == layer.Layer.BARREL_LAYER or
             entity.layer == layer.Layer.MONSTER_LAYER)):
            return False
        if (maxlayer >= layer.Layer.DOOR_LAYER and
            entity.layer > layer.Layer.FLOOR_LAYER):
            return False
        return True

    def get_curr_level(self):
        '''Returns the current level or None if the current z index points to nothing'''
        if self.currentz > -1 and self.currentz < len(self.Levels):
            return self.Levels[self.currentz]
        return None

    def update_level(self, level, energy, currentturn):
        '''Updates all entities on a single level with a given amount of energy'''
        if not level:
            return

        # clear light layer, do not create a new list just update
        for r in range(self.levelrows):
            for c in range(self.levelcols):
                level.LightLayer[r][c] = 0

        # energy
        for row in level.EntityLayer:
            for entitylist in row:
                for entity in entitylist:
                    entity.energy += energy

        # update loop
        self.level_update_loop(level, currentturn)

        # level upkeep
        level.upkeep(self.Messenger,
                     self.Player.pos(),
                     self.Player.Brain.fovpoints)

    def level_update_loop(self, level, currentturn):
        '''Run the update loop'''
        done_turn = False
        while not done_turn:
            done_turn = True
            for row in level.EntityLayer:
                for entitylist in row:
                    # create a manual loop since entities might be removed
                    # during an update loop
                    index = 0
                    currlistsize = len(entitylist)
                    while index < currlistsize:
                        try:
                            entity = entitylist[index]
                        except:
                            Logger.error(f'ERROR: z:{level.z}')
                            Logger.error(f'ERROR: {entitylist}')
                            Logger.error(f'ERROR: idx:{index}')
                            raise
                        done = self.update_entity(entity, currentturn)
                        # some entities need more turns
                        if not done: done_turn = False
                        # entity list changed, restart the index
                        if currlistsize != len(entitylist):
                            index = 0
                        else:
                            index += 1
                        # get the list size 
                        currlistsize = len(entitylist)

    def update_player(self, event):
        '''Updates the player and returns the energy used'''
        Logger.info(f'-------- TURN UPDATE ({self.Player.turn + 1}) ---------')
        self.Player.energy = 100
        self.Player.update_status()
        self.Player.update_state()
        Logger.info(f'Player status: {self.Player.status}')
        self.Player.do_action(event)
        self.Player.turn += 1

        # update the level the player is on
        self.currentz = self.Player.z

        # play animations from the turn
        self.Display.play_animations(self.Animator,
                                     self.currentz,
                                     self.Player.Brain.fovpoints)

        # calculate how much energy the player used
        energy = 100 - self.Player.energy
        if energy == 100:
            # player rested
            energy = self.Player.speed
        return energy

    def update_all(self, energy, currentturn):
        '''Go through all entities and update them'''

        timing.Timing.start('Game Loop')

        Logger.info(f'-- TURN:{currentturn+1} ENERGY: {energy} --')

        for level in self.Levels:
            self.update_level(level,
                              energy,
                              currentturn)

        timing.Timing.end()

    def update_entity(self, entity, currentturn):
        '''Update a single entity'''
        if entity.turn > currentturn:
            return True
        energystart = entity.energy
        entity.update_state()
        entity.update_status()
        entity.take_turn()
        # play animations from the turn
        self.Display.play_animations(self.Animator,
                                     self.currentz,
                                     self.Player.Brain.fovpoints)

        # increment turn only when done with all actions
        energyend = entity.energy
        if entity.energy == 0 or energystart == energyend:
            entity.turn += 1
            return True
        return False

    def within_level(self, pos, z):
        '''Returns if a position is valid within the map'''
        if (z > -1 and z < len(self.Levels) and
            pos[0] < len(self.Levels[z].EntityLayer) and 
            pos[1] < len(self.Levels[z].EntityLayer[0])
            and pos[0] >= 0 and pos[1] >= 0):
            return True
        return False

    def move_entity(self, entity, pos):
        '''Moves an entity from one place to a new position if valid'''

        level = self.Levels[entity.z]

        if not self.is_entity_pos_valid(level, entity, pos):
            Logger.error(f'Moving entity failed: invalid {entity} -> {pos}')
            return False

        # move is valid - delete old entity
        entity = self.remove_entity(entity)

        # add entity to new position
        self.place_entity(level.z, entity, pos)

        return True
    
    def move_entity_z(self, entity, newz, newpos):
        '''Moves an entity to a new z level'''

        if newz >= len(self.Levels) or newz < 0:
            Logger.error(f'Error: {entity} cannot go past last level!')
            return

        oldlevel = self.Levels[entity.z]
        newlevel = self.Levels[newz]

        if not self.is_entity_pos_valid(newlevel, entity, newpos):
            Logger.error(f'Error: {entity} moving to z:{newz} is invalid!')
            return False

        entity = self.remove_entity(entity)

        oldlevel.remove_entity_record(entity)

        if entity.typeid == typeid.TID.PLAYER:
            self.currentz = newlevel.z 

        self.place_entity(newlevel.z, entity, newpos)

        newlevel.add_entity_record(entity, self, self.RNG)

        entity.on_zchange(newlevel)

        return True

    def remove_entity(self, entity):
        '''
        Deletes an entity from the current position and returns it
        Uses entity position data to identify the entity
        '''
        r = entity.row
        c = entity.col
        idx = entity.idx
        z = entity.z
        level = self.Levels[z]
        # decrement the index for the other entities on the square
        for ix in range(idx, len(level.EntityLayer[r][c])):
            level.EntityLayer[r][c][ix].idx -= 1
        return level.EntityLayer[r][c].pop(idx)

    def permanently_remove_entity(self, entity):
        '''Remove an entity and record the removal in the level'''
        self.remove_entity(entity)
        level = self.Levels[entity.z]
        level.remove_entity_record(entity)

    def reset_turns(self, turn):
        '''Pass in a turn number to reset all entities to that turn'''
        for level in self.Levels:
            for row in level.EntityLayer:
                for col in row:
                    for ent in col:
                        ent.turn = turn

