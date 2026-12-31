import enum
import layer
import typeid
import tower
import algo
import utility
import entity
import config
import logging

Logger = logging.getLogger(__name__)

class FOVMemory(enum.Enum):
    '''
    Types of FOV Memory:
        0: remember nothing
        1: remember only the object layer
        2: remmeber only the objects and barrels
        3: remember everything
    '''
    NOTHING = 0,
    OBJECTS = 1,
    OBJECTS_BARRELS = 2
    EVERYTHING = 3

class BrainState(enum.Enum):
    '''Used to keep track of what state the brain is in'''
    IDLE = 0
    '''Do nothing'''
    MOVE = 1
    '''Move around randomly'''

class Brain:
    '''
    Brain component, if an entity needs to make decisions
    '''
    def __init__(self, sightrange, blockinglayer):
        self.sightrange = sightrange
        '''How far FOV will check'''
        self.blockinglayer = blockinglayer
        '''Highest level (exclusive) FOV will see through'''

    def getFOV(self, level, mypos, status):
        '''Use FOV algorithm to get which points are visible'''
        if not level:
            return []
        if entity.StatusEffect.BLIND in status:
            return []
        grid = [[max([int(x.layer) for x in level.EntityLayer[r][c]]) if level.EntityLayer[r][c] else 0
                 for c in range(len(level.EntityLayer[r]))]
                    for r in range(len(level.EntityLayer))]
        return list(algo.RecursiveShadow(grid,
                               mypos,
                               self.sightrange,
                               int(self.blockinglayer)))

    def level_change(self, *_):
        '''Base case, brain child classes can override this trigger'''
        pass

class SimpleBrain(Brain):
    '''
    For monsters that can move around and attack
    '''
    def __init__(self, sightrange, blockinglayer):
        super().__init__(sightrange, blockinglayer)

        self.state = BrainState.IDLE
        '''Current brain state'''

    def get_action(self, currlevel, mypos, energy, rng, speed, status, inventory=None):
        '''Returns an action'''

        action = self.check_for_energy(energy, speed)
        if action:
            return action

        fovpts = self.getFOV(currlevel, mypos, status)

        action = self.check_for_player(currlevel, mypos, inventory, status, fovpts)
        if action:
            return action

        action = self.random_move(currlevel, mypos, rng)
        if action:
            return action

        return '.'

    def random_move(self, currlevel, mypos, rng):
        if self.state == BrainState.MOVE:
            actions = ['1', '2', '3', '4', '6', '7', '8', '9']
            # get which moves are legal
            possible_actions = []
            for key in actions:
                direction = utility.key_to_direction(key)
                r,c = mypos[0] + direction[0], mypos[1] + direction[1]
                if utility.inbounds(currlevel.EntityLayer, r, c):
                    maxlayer = utility.get_max_layer(currlevel.EntityLayer[r][c])
                    if (maxlayer < layer.Layer.MONSTER_LAYER or
                        maxlayer == layer.Layer.DOOR_LAYER):
                        possible_actions.append(key)
            # pick a random move
            if not possible_actions:
                return '.'
            if len(possible_actions) == 1:
                return possible_actions[0]
            move = possible_actions[rng.randint(0, len(possible_actions)-1)]
            if rng.randint(*config.MONS_IDLE) == 0:
                self.state = BrainState.IDLE
            return move

        # rest if not able to do anything
        if rng.randint(*config.MONS_IDLE) == 0:
            self.state = BrainState.MOVE
        return None

    def check_for_player(self, currlevel, mypos, inventory, status, fovpoints):
        '''Try to find player in fov'''
        players = utility.find_entities_by_typeid(currlevel, fovpoints,
                                                  typeid.TID.PLAYER)
        playerpos = None
        if players:
            playerpos = players[0]

        # if the player is near, try to attack
        if playerpos:
            if self.throw_attack_possible(mypos, playerpos, inventory, currlevel.EntityLayer):
                return self.throw_attack(mypos, playerpos)
            else:
                grid = utility.entitylayer_to_grid(currlevel.EntityLayer,
                                                   layer.Layer.OBJECT_LAYER)
                return self.find_path(grid, mypos, playerpos)
        return None

    def check_for_energy(self, energy, speed):
        '''Do nothing if not enough energy'''
        if energy < speed:
            return '`'
        return None

    def throw_attack_possible(self, mypos, playerpos, inventory, entitylayer):
        '''Check if the player is reachable by a throw'''
        if inventory == None:
            return False
        if not inventory.has_ammo():
            Logger.info(f'throw attack no ammo')
            return False
        drow = abs(mypos[0] - playerpos[0])
        dcol = abs(mypos[1] - playerpos[1])
        if drow == 0 or dcol == 0 or drow == dcol:
            return True
        Logger.info(f'throw attack not in sight')
        return False

    def throw_attack(self, mypos, playerpos):
        '''Get the throw command'''
        d = self.move_towards_pt(mypos, playerpos)
        return 't' + str(d)

    def find_path(self, grid, mypos, dest, partialok=False):
        '''Finds a path using A* to the player position'''
        if mypos is None or dest is None:
            Logger.error(f'FIND PATH missing SOURCE or DEST!')
        # set the source/dest positions to open
        grid[mypos[0]][mypos[1]] = 0
        grid[dest[0]][dest[1]] = 0
        # call A* to get a set of pts
        returncode, pts = algo.astar(grid, mypos, dest)
        if (returncode == algo.ASTAR.SUCCESS or
            (partialok and algo.ASTAR.PARTIAL)):
            return self.move_towards_pt(mypos, pts[1])
        Logger.error(f'Error: brain failed to find path -> {returncode}')
        return None
    
    def find_best_path(self, grid, mypos, dest, currlevel):
        '''Get a path even if the destination is blocked off'''
        pts = algo.dijkstra(grid, tuple(mypos), tuple(dest))
        if pts is not None and len(pts) > 1:
            # path found
            entitylist = currlevel.EntityLayer[pts[1][0]][pts[1][1]]
            _,max_entity = utility.get_max_entity(entitylist)
            # only attack player
            if (max_entity.layer < layer.Layer.BARREL_LAYER or
                max_entity.typeid == typeid.TID.PLAYER):
                return self.move_towards_pt(mypos, pts[1])
            # wait until path is clear
            return '.'
        return None
    
    def move_towards_pt(self, mypos, otherpos):
        '''Moves towards a point on the map'''
        if otherpos[0] > mypos[0]:
            if otherpos[1] > mypos[1]:
                return '3'
            elif otherpos[1] < mypos[1]:
                return '1'
            else:
                return '2'
        elif otherpos[0] < mypos[0]:
            if otherpos[1] > mypos[1]:
                return '9'
            elif otherpos[1] < mypos[1]:
                return '7'
            else:
                return '8'
        else:
            if otherpos[1] > mypos[1]:
                return '6'
            elif otherpos[1] < mypos[1]:
                return '4'
        return '.'

class OrcBrain(SimpleBrain):
    def __init__(self, sightrange, blockinglayer):
        super().__init__(sightrange, blockinglayer)
        self.help_pos = None

    def get_action(self, currlevel, mypos, energy, rng, speed, status, inventory=None):
        '''Returns an action'''

        action = self.check_for_energy(energy, speed)
        if action:
            return action

        fovpts = self.getFOV(currlevel, mypos, status)

        action = self.check_for_player(currlevel, mypos,
                                       inventory, status, fovpts)
        if action:
            self.help_pos = None
            return action

        if self.help_pos:
            Logger.info(f'Orc following: {self.help_pos}')
            grid = utility.soft_entitylayer_to_grid(currlevel.EntityLayer)
            action = self.find_best_path(grid, mypos, self.help_pos, currlevel)
            if action:
                return action

        action = self.random_move(currlevel, mypos, rng)
        if action:
            return action

        return '.'

    def check_for_player(self, currlevel, mypos, inventory, status, fovpoints):
        '''Try to find player in fov'''
        players = utility.find_entities_by_typeid(currlevel, fovpoints,
                                                  typeid.TID.PLAYER)
        playerpos = None
        if players:
            playerpos = players[0]

        # if the player is near, try to attack
        if playerpos:
            self.tell_others(playerpos, currlevel)
            if self.throw_attack_possible(mypos, playerpos, inventory, currlevel.EntityLayer):
                return self.throw_attack(mypos, playerpos)
            else:
                grid = utility.entitylayer_to_grid(currlevel.EntityLayer,
                                                   layer.Layer.OBJECT_LAYER)
                return self.find_path(grid, mypos, playerpos)
        return None

    def tell_others(self, player_pos, currlevel):
        for row in currlevel.EntityLayer:
            for entitylist in row:
                for ent in entitylist:
                    if (ent.typeid == typeid.TID.FORESTORC or 
                        ent.typeid == typeid.TID.ORCSHAMAN or
                        ent.typeid == typeid.TID.HILLORC):
                        ent.Brain.help_pos = player_pos

class BuckBrain(SimpleBrain):
    def __init__(self, sightrange, blockinglayer):
        super().__init__(sightrange, blockinglayer)
        self.aggressor = None

    def check_for_player(self, currlevel, mypos, inventory, status, fovpoints):
        if self.aggressor:
            aggressors = utility.find_entities_by_typeid(currlevel, fovpoints,
                                                      self.aggressor.typeid)
            aggressor_pos = None
            if aggressors:
                aggressor_pos = aggressors[0]

            if aggressor_pos:
                grid = utility.entitylayer_to_grid(currlevel.EntityLayer,
                                                   layer.Layer.OBJECT_LAYER)
                return self.find_path(grid, mypos, aggressor_pos)
            else:
                self.aggressor = None
        return None
    
    def new_aggressor(self, aggressor, currlevel, mypos, status):
        if self.aggressor is None or self.aggressor.id != aggressor.id:
            fovpts = self.getFOV(currlevel, mypos, status)
            aggressors = utility.find_entities_by_typeid(currlevel, fovpts,
                                                      aggressor.typeid)

            if aggressors:
                self.aggressor = aggressor
                return True
        return False

class PacifistBrain(SimpleBrain):
    def __init__(self, sightrange, blockinglayer):
        super().__init__(sightrange, blockinglayer)

    def get_action(self, currlevel, mypos, energy, rng, speed, status, inventory=None):
        action = self.check_for_energy(energy, speed)
        if action:
            return action

        fovpts = self.getFOV(currlevel, mypos, status)
        action = self.check_for_player(currlevel, mypos, inventory, status, fovpts, rng)
        if action:
            return action

        action = self.random_move(currlevel, mypos, rng)
        if action:
            return action

        return '.'

    def check_for_player(self, currlevel, mypos, inventory, status, fovpoints, rng):
        players = utility.find_entities_by_typeid(currlevel, fovpoints,
                                                  typeid.TID.PLAYER)
        playerpos = None
        if players:
            playerpos = players[0]

        if playerpos:
            return self.get_escape(currlevel, mypos, playerpos, rng)

        return None
    
    def get_escape(self, currlevel, mypos, playerpos, rng):
        possible_moves = ['.']
        if mypos[0] < playerpos[0]:
            if mypos[1] > playerpos[1]:
                possible_moves = [['9'], ['8','6'], ['7','3'], ['4','2'], ['1']]
            elif mypos[1] < playerpos[1]:
                possible_moves = [['7'], ['8','4'], ['9','1'], ['6','2'], ['3']]
            else:
                possible_moves = [['8'], ['7','9'], ['4','6'], ['1','3'], ['2']]
        elif mypos[0] > playerpos[0]:
            if mypos[1] > playerpos[1]:
                possible_moves = [['3'], ['2','6'], ['1','9'], ['4','8'], ['7']]
            elif mypos[1] < playerpos[1]:
                possible_moves = [['1'], ['2','4'], ['7','3'], ['8','6'], ['9']]
            else:
                possible_moves = [['2'], ['1','3'], ['4','6'], ['7','9'], ['8']]
        else:
            if mypos[1] < playerpos[1]:
                possible_moves = [['4'], ['7','1'], ['8','2'], ['9','3'], ['6']]
            elif mypos[1] > playerpos[1]:
                possible_moves = [['6'], ['9','3'], ['8','2'], ['7','1'], ['4']]
        for moves in possible_moves:
            while moves:
                if len(moves) <= 1:
                    n = 0
                else:
                    n = rng.randint(0, len(moves)-1)
                Logger.info(f'Pacifist: moves:{moves} n:{n}')
                key = moves.pop(n)
                dx,dy = utility.key_to_direction(key)
                r,c = mypos[0]+dx, mypos[1]+dy
                if not utility.inbounds(currlevel.EntityLayer, r, c):
                    continue
                maxlayer = utility.get_max_layer(currlevel.EntityLayer[r][c])
                if (maxlayer < layer.Layer.MONSTER_LAYER or
                    maxlayer == layer.Layer.DOOR_LAYER):
                    return key
        return '.'
    
    def move_away(self, currlevel, mypos, playerpos):
        if mypos[0] < playerpos[0]:
            if mypos[1] > playerpos[1]:
                return '9'
            elif mypos[1] < playerpos[1]:
                return '7'
            else:
                return '8'
        elif mypos[0] > playerpos[0]:
            if mypos[1] > playerpos[1]:
                return '3'
            elif mypos[1] < playerpos[1]:
                return '1'
            else:
                return '2'
        else:
            if mypos[1] < playerpos[1]:
                return '4'
            elif mypos[1] > playerpos[1]:
                return '6'
        return '.'

class SpellCaster(SimpleBrain):
    def __init__(self, sightrange, blockinglayer):
        super().__init__(sightrange, blockinglayer)

    def get_action(self, currlevel, mypos, energy, rng, speed, status, inventory=None):
        action = self.check_for_energy(energy, speed)
        if action:
            return action

        fovpts = self.getFOV(currlevel, mypos, status)
        action = self.check_for_player(currlevel, mypos, inventory, status, fovpts)
        if action:
            return action

        action = self.random_move(currlevel, mypos, rng)
        if action:
            return action

        return '.'

    def check_for_player(self, currlevel, mypos, inventory, status, fovpoints):
        players = utility.find_entities_by_typeid(currlevel, fovpoints,
                                                  typeid.TID.PLAYER)
        playerpos = None
        if players:
            playerpos = players[0]

        if playerpos:
            spell_attack = self.spell_attack_possible(mypos,
                                                      playerpos,
                                                      inventory,
                                                      currlevel.EntityLayer)
            if spell_attack:
                return spell_attack
            elif self.throw_attack_possible(mypos, playerpos, inventory, currlevel.EntityLayer):
                return self.throw_attack(mypos, playerpos)
            else:
                grid = utility.entitylayer_to_grid(currlevel.EntityLayer,
                                                   layer.Layer.OBJECT_LAYER)
                return self.find_path(grid, mypos, playerpos)
        return None

    def spell_attack_possible(self, mypos, playerpos, inventory, entitylayer):
        runes_available, library = inventory.get_all_runes()
        if ('Magic Rune' in runes_available and
            utility.points_aligned(mypos, playerpos)):
            apply = 'a'
            char = library['Magic Rune']
            d = self.move_towards_pt(mypos, playerpos)
            return apply + char + d
        return ''

class PackBrain(SimpleBrain):
    '''
    Same as SimpleBrain, but will stay close to the pack leader
    '''
    def __init__(self, sightrange, blockinglayer, pack_leader=None):
        super().__init__(sightrange, blockinglayer)

        self.pack_leader = pack_leader
        '''Pack leader type id entity to follow'''

    def get_action(self, currlevel, mypos, energy, rng, speed, status, inventory=None):
        '''Returns an action'''

        action = self.check_for_energy(energy, speed)
        if action:
            return action

        fovpts = self.getFOV(currlevel, mypos, status)
        action = self.check_for_player(currlevel, mypos, inventory, status, fovpts)
        if action:
            return action

        action = self.check_for_leader(currlevel, mypos, fovpts, rng)
        if action:
            return action

        action = self.random_move(currlevel, mypos, rng)
        if action:
            return action

        return '.'

    def check_for_leader(self, currlevel, mypos, fovpts, rng):
        '''Try to find the pack leader on the level'''
        leaders = utility.find_entities_by_typeid(currlevel, fovpts,
                                                  self.pack_leader)
        leaderpos = None
        if leaders:
            leaderpos = leaders[rng.randint(0,len(leaders)-1)]

        if leaderpos and not utility.is_pt_near(mypos, leaderpos):
            grid = utility.entitylayer_to_grid(currlevel.EntityLayer,
                                               layer.Layer.OBJECT_LAYER)
            return self.find_path(grid, mypos, leaderpos)
        return None

class TroopBrain(SimpleBrain):
    '''
    Same as SimpleBrain, but will fight as a unit
    '''
    def __init__(self, sightrange, blockinglayer, ally=None):
        super().__init__(sightrange, blockinglayer)
        
        self.ally = ally

    def check_for_player(self, currlevel, mypos, inventory, status, fovpoints):
        '''Try to find player in fov'''
        players = utility.find_entities_by_typeid(currlevel, fovpoints,
                                                  typeid.TID.PLAYER)
        playerpos = None
        if players:
            playerpos = players[0]

        # if the player is near, try to attack
        if playerpos:
            if self.throw_attack_possible(mypos, playerpos, inventory, currlevel.EntityLayer):
                return self.throw_attack(mypos, playerpos)
            else:
                grid = utility.entitylayer_to_grid(currlevel.EntityLayer,
                                                   layer.Layer.OBJECT_LAYER)
                allies = utility.find_entities_by_typeid(currlevel,
                                                         fovpoints, self.ally)
                for allypt in allies:
                    if utility.points_aligned(playerpos, allypt):
                        linepts = utility.get_line_between_pts(playerpos,
                                                               allypt,
                                                        currlevel.EntityLayer)
                        for pt in linepts:
                            grid[pt[0]][pt[1]] = 1
                    
                return self.find_path(grid, mypos, playerpos)
        return None

    def check_for_allies(self, currlevel, mypos, fovpts, rng):
        allies = utility.find_entities_by_typeid(currlevel, fovpts, self.ally)

        allypos = None
        if allies:
            allypos = allies[rng.randint(0,len(allies)-1)]

        if allypos and utility.dist(mypos, allypos) > 4:
            grid = utility.entitylayer_to_grid(currlevel.EntityLayer,
                                               layer.Layer.OBJECT_LAYER)
            return self.find_path(grid, mypos, allypos)
        return None

    def get_action(self, currlevel, mypos, energy, rng, speed,
                   status, inventory=None):
        '''Returns an action'''

        action = self.check_for_energy(energy, speed)
        if action:
            return action

        fovpts = self.getFOV(currlevel, mypos, status)

        action = self.check_for_player(currlevel, mypos, inventory, status, fovpts)
        if action:
            return action

        action = self.check_for_allies(currlevel, mypos, fovpts, rng)
        if action:
            return action

        action = self.random_move(currlevel, mypos, rng)
        if action:
            return action

        return '.'

    def throw_attack_possible(self, mypos, playerpos, inventory, entitylayer):
        '''
        Checks if a throw attack will hit the player
        Checks if a throw attack will hit an ally
        '''
        if not inventory.has_ammo():
            return False

        if not utility.points_aligned(playerpos, mypos):
            Logger.info(f'throw unaligned {playerpos} {mypos}')
            return False

        dr = playerpos[0] - mypos[0]
        dc = playerpos[1] - mypos[1]
        
        if dr > 0:
            dr = 1
        elif dr < 0:
            dr = -1
        else:
            dr = 0
        if dc > 0:
            dc = 1
        elif dc < 0:
            dc = -1
        else:
            dc = 0

        valid = True
        posr = mypos[0]
        posc = mypos[1]
        while utility.inbounds(entitylayer, posr+dr, posc+dc):
            posr += dr
            posc += dc
            for ent in entitylayer[posr][posc]:
                if ent.typeid == self.ally:
                    Logger.info(f'throw not attack possible pt: {posr},{posc} {ent} = {self.ally}')
                    valid = False
                    break
        return valid

class FOVBrain(Brain):
    '''
    For entities that have memory
    '''
    def __init__(self, sightrange, blockinglayer):
        super().__init__(sightrange, blockinglayer)
        self.mentalmap = []
        '''Current view of the map'''
        self.fovpoints = []
        '''Store current turns fov points to reuse'''
        self.objectmap = []
        '''All remembered objects (and barrels if set)'''
        self.wallmap = []
        '''All remembered walls'''
        self.fovmemory = FOVMemory.OBJECTS
        '''Decides the type of FOV'''

    def level_change(self, curr_level):
        '''Implement trigger to clear the current memory'''
        self.clear_memory(curr_level.rows, curr_level.cols)
        self.clear_objects(curr_level.rows, curr_level.cols)
        self.clear_walls(curr_level.rows, curr_level.cols)

    def clear_memory(self, rows, cols):
        '''Resets the map memory'''
        self.mentalmap = [[[] for _ in range(cols)] for _ in range(rows)]

    def clear_objects(self, rows, cols):
        '''Resets the object memory'''
        self.objectmap = [[[] for _ in range(cols)] for _ in range(rows)]

    def clear_walls(self, rows, cols):
        '''Resets the wall memory'''
        self.wallmap = [[[] for _ in range(cols)] for _ in range(rows)]

    def update_mental_map(self, level, myrow, mycol, status):
        '''Updates the mental map'''

        if not level:
            return

        # create these maps if they don't exist
        if not self.objectmap:
            self.clear_objects(level.rows, level.cols)
        if not self.wallmap:
            self.clear_walls(level.rows, level.cols)

        # clear the mental map except if remembering everything
        if self.fovmemory != FOVMemory.EVERYTHING or not self.mentalmap:
            self.clear_memory(level.rows, level.cols)

        # get the current FOV points
        self.fovpoints = self.getFOV(level, [myrow,mycol], status)

        # get the current blind points if needed
        blindpts = []
        if entity.StatusEffect.BLIND in status:
            blindpts = utility.get_one_layer_pts((myrow, mycol), level.rows, level.cols)

        # optional types of FOV memory
        if self.fovmemory == FOVMemory.NOTHING:
            self.mental_map_load_FOV(level, self.fovpoints, blindpts, status, myrow, mycol)
        elif self.fovmemory == FOVMemory.OBJECTS:
            self.mental_map_load_FOV(level, self.fovpoints, blindpts, status, myrow, mycol)
            self.object_map_save(level, self.fovpoints, blindpts, status)
            self.wall_map_save(level, self.fovpoints, status)
        elif self.fovmemory == FOVMemory.OBJECTS_BARRELS:
            self.mental_map_load_FOV(level, self.fovpoints, blindpts, status, myrow, mycol)
            self.object_map_save(level, self.fovpoints, blindpts, status)
            self.wall_map_save(level, self.fovpoints, status)
        elif self.fovmemory == FOVMemory.EVERYTHING:
            if entity.StatusEffect.BLIND in status:
                self.clear_memory(level.rows, level.cols)
            self.mental_map_load_FOV(level, self.fovpoints, blindpts, status, myrow, mycol)

        # add light layer to FOV
        if not entity.StatusEffect.BLIND in status:
            for r,row in enumerate(level.LightLayer):
                for c,col in enumerate(row):
                    if col:
                        self.mentalmap[r][c] = level.EntityLayer[r][c]

        # add back objects/walls that are not in current fov
        for r,row in enumerate(self.objectmap):
            for c,col in enumerate(row):
                if self.mentalmap[r][c]:
                    continue
                if self.objectmap[r][c]:
                    self.mentalmap[r][c] = self.objectmap[r][c]
                if self.wallmap[r][c]:
                    self.mentalmap[r][c] = self.wallmap[r][c]

    def mental_map_load_FOV(self, level, fovpts, blindpts, status, myrow, mycol):
        '''Load the mental map with the current vision'''
        # normal vision
        if not entity.StatusEffect.BLIND in status:
            for r,c in fovpts:
                self.mentalmap[r][c] = level.EntityLayer[r][c]
        # blind
        else:
            for r,c in blindpts:
                # add player always
                if myrow == r and mycol == c:
                    for ent in level.EntityLayer[r][c]:
                        if ent.typeid == typeid.TID.PLAYER:
                            self.mentalmap[r][c] = [ent]
                # add other nearby objects as blurry
                else:
                    self.mentalmap[r][c] = []
                    for ent in level.EntityLayer[r][c]:
                        if ent.layer == layer.Layer.MONSTER_LAYER:
                            self.mentalmap[r][c].append(tower.UnknownEntity())
                        elif (ent.layer == layer.Layer.WALL_LAYER or
                            ent.layer == layer.Layer.BARREL_LAYER):
                            self.mentalmap[r][c].append(tower.UnknownStructure())
                        elif (ent.layer == layer.Layer.OBJECT_LAYER or 
                              ent.layer == layer.Layer.STAIR_LAYER):
                            self.mentalmap[r][c].append(ent)

    def object_map_save(self, level, fovpts, blindpts, status):
        '''Save objects within view'''
        pts = []
        if entity.StatusEffect.BLIND in status:
            pts = blindpts
        else:
            pts = fovpts
        for r,c in pts:
            self.objectmap[r][c] = []
            maxlayer = utility.get_max_layer(level.EntityLayer[r][c])
            # save only objects/stairs that are visible
            if maxlayer < layer.Layer.BARREL_LAYER:
                for ent in level.EntityLayer[r][c]:
                    if (ent.layer == layer.Layer.OBJECT_LAYER or
                        ent.layer == layer.Layer.STAIR_LAYER):
                        self.objectmap[r][c].append(ent)
            # save barrels only for that type of FOV
            elif self.fovmemory == FOVMemory.OBJECTS_BARRELS:
                self.objectmap[r][c] = []
                for ent in level.EntityLayer[r][c]:
                    if ent.layer == layer.Layer.BARREL_LAYER:
                        self.objectmap[r][c].append(ent)

    def wall_map_save(self, level, fovpts, status):
        '''Save walls in view'''
        if entity.StatusEffect.BLIND in status:
            return
        for r,c in fovpts:
            maxlayer = utility.get_max_layer(level.EntityLayer[r][c])
            if maxlayer >= layer.Layer.DOOR_LAYER:
                self.wallmap[r][c] = []
                for ent in level.EntityLayer[r][c]:
                    if ent.layer == layer.Layer.WALL_LAYER:
                        self.wallmap[r][c].append(ent)

