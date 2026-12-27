import config
import fruit
import forest
import layer
import animation
import color
import dataclasses
import room
import biosphere
import wall
import inspect 
import rune
import item
import monster
import utility 
import copy
import entity
import algo
import tower
import json
import level
import enum
from dataclasses import dataclass
import logging

Logger = logging.getLogger(__name__)

@enum.unique
class SpecialLevel(enum.StrEnum):
    BOSS = 'boss'
    FOREST = 'forest'

@dataclass
class LevelLayout:
    '''Configuration data for each level'''
    floor: bool
    '''Generate the floor'''
    outer_walls: bool
    '''Generate the outer walls'''
    upstair: bool
    '''Generate an upstairs'''
    downstair: bool
    '''Generate a downstairs'''
    min_walls: int
    '''Minimum amount of walls to place inside'''
    min_barrels: int
    '''Minimum amount of barrels on the level'''
    lights: int
    '''Minimum amount of lights'''
    items: int
    '''Minimum amount of items on the level'''
    runes: int
    '''Minimum amount of runes on the level'''
    mons: bool
    '''If there are monsters on the level'''
    plants: int
    '''Amount of plants on the level'''
    rooms: int
    '''Chance that a room spawns on the level'''
    keys: bool

    upstair_pos: tuple = ()
    '''Location of the upstairs on the level'''
    downstair_pos: tuple = ()
    '''Location of the downstairs on the level'''
    all_rooms: list[room.Room] = dataclasses.field(default_factory=list)

class Generator:
    '''Reads from a config file to build all level objects'''
    def __init__(self):
        self.levelrows = 0
        '''How many rows in a level'''
        self.levelcols = 0
        '''How many columns in a level'''
        self.total_levels = 0
        '''Total levels in the game'''
        self.level_layouts: list[LevelLayout] = []
        '''List of all LevelLayout objects'''
        self.wall_shapes = {}
        '''Wall shapes for inner wall generation'''
        self.monster_classes = []
        '''Collection of monster classes'''
        self.wall_classes = []
        '''Collection of wall classes'''
        self.spawn_items = []
        '''Collection of item classes'''
        self.chest_items = []
        '''Collection of possible chest item classes'''
        self.rune_classes = []
        '''Collection of rune classes'''
        self.forest_mon_classes = []
        '''Collection of forest monster classes'''
        self.plant_classes = []
        '''Collection of plant classes'''
        self.all_pts = []
        '''All points in the level'''
        self.special_levels = {}
        '''Special levels'''
        self.LevelManager = None
        '''Connection to Level Manager'''
        self.RNG = None
        '''Connection to rng seed'''
        self.Animator = None
        '''Connection to Animator'''
        self.Messenger = None

    def init(self, levelmanager, rng, animator, messenger):
        self.LevelManager = levelmanager
        self.RNG = rng
        self.Animator = animator
        self.Messenger = messenger

    def load_classes(self):
        '''Gather all object classes from files'''
        self.monster_classes = [
            obj for name,obj in inspect.getmembers(monster, inspect.isclass)
            if obj.__module__ == monster.__name__ and hasattr(obj, 'difficulty')
        ]
        self.wall_classes = [
            obj for name,obj in inspect.getmembers(wall, inspect.isclass)
            if obj.__module__ == wall.__name__
        ]
        self.spawn_items = [
            obj for name,obj in inspect.getmembers(item, inspect.isclass)
            if obj.__module__ == item.__name__ and hasattr(obj, 'spawn')
        ]
        self.chest_items = [
            obj for name,obj in inspect.getmembers(item, inspect.isclass)
            if obj.__module__ == item.__name__ and hasattr(obj, 'chest_value')
        ]
        self.rune_classes = [
            obj for name,obj in inspect.getmembers(rune, inspect.isclass)
            if obj.__module__ == rune.__name__
        ]

        for runeclass in self.rune_classes:
            self.chest_items.append(runeclass)

        self.forest_mon_classes = [
            obj for name,obj in inspect.getmembers(forest, inspect.isclass)
            if obj.__module__ == forest.__name__ and hasattr(obj, 'difficulty')
        ]

        self.plant_classes = [
            obj for name,obj in inspect.getmembers(fruit, inspect.isclass)
            if obj.__module__ == fruit.__name__
        ]

        Logger.info(f'Classes Loaded: {self.monster_classes}')
        Logger.info(f'Classes Loaded: {self.wall_classes}')
        Logger.info(f'Classes Loaded: {self.spawn_items}')
        Logger.info(f'Classes Loaded: {self.chest_items}')
        Logger.info(f'Classes Loaded: {self.rune_classes}')
        Logger.info(f'Classes Loaded: {self.forest_mon_classes}')
        Logger.info(f'Classes Loaded: {self.plant_classes}')

    def load_config(self, levelrows, levelcols):
        '''Read the config file and load the level layout objects'''
        self.level_layouts = []
        self.levelrows = levelrows
        self.levelcols = levelcols
        self.all_pts = utility.get_pts(self.levelrows, self.levelcols)
        try:
            data = None
            with open(config.LEVEL_CONFIG_FILE, 'r') as jfile:
                data = json.load(jfile)

            # set up the generator class members
            self.total_levels = data['total_levels']
            self.wall_shapes = data['wall_shapes']
            self.special_levels = data['special_levels']

            # load each level config
            levellayout = LevelLayout(**data['0'])
            self.level_layouts.append(levellayout)

            # if no level was specified, use the previous level config
            for ix in range(1,self.total_levels):
                if str(ix) in data:
                    levelgen = LevelLayout(**data[str(ix)])
                self.level_layouts.append(copy.deepcopy(levelgen))
            
        except Exception as ex:
            Logger.error(f'Generator parsing error: {ex}')
            raise

    def generate_tower(self):
        '''Generate the entire tower'''
        self.generate_levels()
        Logger.info(f'----- Generating Special Levels -----')
        self.generate_special_levels()
        Logger.info(f'----- FINISHED LEVEL GENERATION -----')

    def generate_special_levels(self):
        '''Generate special levels and swap them for the normal levels'''
        for level_name, level_range in self.special_levels.items():
            try:
                level_type = SpecialLevel(level_name)
            except Exception as e:
                Logger.error(f'{e}')
                break
            levelz = self.RNG.randint(level_range[0], level_range[1]) - 1
            special_level = level.Level(rows=self.levelrows,
                                        cols=self.levelcols,
                                        z=levelz,
                                        generator=self,
                                        messenger=self.Messenger)
            special_level.key_spawned = True
            self.LevelManager.Levels[levelz] = special_level
            if level_type == SpecialLevel.BOSS:
                self.generate_boss(special_level, self.level_layouts[levelz])
            elif level_type == SpecialLevel.FOREST:
                self.generate_forest(special_level, self.level_layouts[levelz])

    def generate_forest(self, currlevel, level_layout):
        '''Generate the forest special level'''
        currlevel.spawn_classes = self.forest_mon_classes
        currlevel.special_message = 'You feel a sense of calm in the garden.'
        self.generate_floor(currlevel)
        self.generate_outer_walls(currlevel)
        self.generate_plants(currlevel, 150)
        downstair_pos = self.generate_downstair(currlevel, level_layout)
        upstair_pos = self.generate_upstair(currlevel, level_layout)

        corners = [(1,1), (1,self.levelcols-2), (self.levelrows-2,1), (self.levelrows-2, self.levelcols-2)]
        rowadd = int(self.levelrows/5)
        coladd = int(self.levelcols/7)
        nw = (corners[0][0] + rowadd, corners[0][1] + coladd)
        self.LevelManager.add_to_level(forest.Fountain(), nw, currlevel.z)
        ne = (corners[1][0] + rowadd, corners[1][1] - coladd)
        self.LevelManager.add_to_level(forest.Fountain(), ne, currlevel.z)
        sw = (corners[2][0] - rowadd, corners[2][1] + coladd)
        self.LevelManager.add_to_level(forest.Fountain(), sw, currlevel.z)
        se = (corners[3][0] - rowadd, corners[3][1] - coladd)
        self.LevelManager.add_to_level(forest.Fountain(), se, currlevel.z)

        deers = self.RNG.randint(1, 5)
        for _ in range(deers):
            deer = forest.Deer()
            self.place_mon_randomly(currlevel, deer)
        buck = forest.Buck()
        self.place_mon_randomly(currlevel, buck)

    def generate_boss(self, currlevel, level_layout):
        '''Generate the boss level'''
        currlevel.spawn_classes = None
        currlevel.special_message = 'You are in grave danger.'
        self.generate_floor(currlevel)
        self.generate_outer_walls(currlevel)

        corners = [(1,1), (1,self.levelcols-2), (self.levelrows-2,1), (self.levelrows-2, self.levelcols-2)]
        for corner in corners:
            self.LevelManager.add_to_level(tower.Bookcase(), corner, currlevel.z)
        bookrows = int(self.levelrows/2)-4
        bookcols = int(self.levelcols/2)-7
        for idx in range(bookrows):
            poswest = (2+idx, 1)
            self.LevelManager.add_to_level(tower.Bookcase(), poswest, currlevel.z)
            poseast = (2+idx, self.levelcols-2)
            self.LevelManager.add_to_level(tower.Bookcase(), poseast, currlevel.z)
            poswest = (self.levelrows-3-idx, 1)
            self.LevelManager.add_to_level(tower.Bookcase(), poswest, currlevel.z)
            poseast = (self.levelrows-3-idx, self.levelcols-2)
            self.LevelManager.add_to_level(tower.Bookcase(), poseast, currlevel.z)
        for idx in range(bookcols):
            posnorth = (1, 2+idx)
            self.LevelManager.add_to_level(tower.Bookcase(), posnorth, currlevel.z)
            possouth = (self.levelrows-2, 2+idx)
            self.LevelManager.add_to_level(tower.Bookcase(), possouth, currlevel.z)
            posnorth = (1, self.levelcols-2-idx)
            self.LevelManager.add_to_level(tower.Bookcase(), posnorth, currlevel.z)
            possouth = (self.levelrows-2, self.levelcols-2-idx)
            self.LevelManager.add_to_level(tower.Bookcase(), possouth, currlevel.z)

        desk_amount = int(self.levelcols/7)
        desk_row = 3
        if self.RNG.randint(0,1) == 0:
            desk_row = self.levelrows-4
        for idx in range(1,desk_amount):
            mid = int(self.levelcols/2)
            poseast = (desk_row, mid+idx)
            self.LevelManager.add_to_level(tower.Desk(), poseast, currlevel.z)
            poswest = (desk_row, mid-idx)
            self.LevelManager.add_to_level(tower.Desk(), poswest, currlevel.z)

        downstair_pos = self.generate_downstair(currlevel, level_layout)
            
        self.place_mon_randomly(currlevel, monster.Wizard())

    def place_mon_randomly(self, currlevel, new_mon):
        '''Place a monster randomly on the level'''
        attempt = 0
        randpts = utility.generate_rand_pts(self.all_pts, self.RNG)
        while attempt < config.MAX_RETRIES:
            attempt += 1
            r,c = next(randpts, (None,None))
            Logger.info(f'Attempt mon gen: {attempt} {(r,c)} mon: {new_mon}')
            if r is None or c is None:
                Logger.warning(f'Gen mon max rand pts!')
                break
            if not self.LevelManager.is_entity_pos_valid(currlevel,
                                                         new_mon, (r,c)):
                continue
            if self.LevelManager.add_to_level(new_mon, (r,c), currlevel.z):
                Logger.info(f'Added mon to level: {new_mon}')
                break

        if attempt >= config.MAX_RETRIES:
            Logger.warning('Generate random mon max retries!')

    def generate_levels(self):
        '''Go through each level layout and set up the level'''

        self.LevelManager.totallevels = self.total_levels

        Logger.info(f'Generating Levels: {self.total_levels}')

        for z,level_layout in enumerate(self.level_layouts):
            # keep track of stair positions
            upstair_pos = []
            downstair_pos = []
            # add level to level manager list before building the level
            currlevel = level.Level(rows=self.levelrows,
                                    cols=self.levelcols,
                                    z=z,
                                    generator=self,
                                    messenger=self.Messenger)
            self.LevelManager.Levels.append(currlevel)

            currlevel.key_spawned = not level_layout.keys
            currlevel.spawn_classes = self.monster_classes
            
            if level_layout.floor:
                self.generate_floor(currlevel)
            if level_layout.outer_walls:
                self.generate_outer_walls(currlevel)
            if level_layout.rooms > 0:
                gen_rooms = self.generate_rooms(currlevel, level_layout.rooms)
                level_layout.all_rooms = gen_rooms
            if level_layout.min_walls > 0:
                self.generate_walls(currlevel,
                                    level_layout.min_walls,
                                    level_layout.all_rooms)
            if level_layout.upstair:
                # save the upstairs position to the following level's
                # downstairs position
                upstair_pos = self.generate_upstair(currlevel,
                                                level_layout)
                self.level_layouts[z].upstair_pos = upstair_pos
                if z+1 < len(self.level_layouts):
                    self.level_layouts[z+1].downstair_pos = upstair_pos
            if level_layout.downstair:
                downstair_pos = self.generate_downstair(currlevel, level_layout)
            # clear path before any items are placed
            if z == config.PLAYERZ:
                if level_layout.upstair:
                    Logger.info(f'Clearing path for player')
                    # make path for player to upstair
                    self.generate_clear_path(currlevel,
                                             config.PLAYERPOS, upstair_pos,
                                             level_layout.all_rooms)
            if upstair_pos and downstair_pos:
                self.generate_clear_path(currlevel,
                                         upstair_pos, downstair_pos,
                                         level_layout.all_rooms)
            for theroom in level_layout.all_rooms:
                if theroom.door_pos:
                    if z == config.PLAYERZ:
                        self.generate_clear_path(currlevel,
                                                 config.PLAYERPOS,
                                                 theroom.door_pos,
                                                 level_layout.all_rooms)
                    else:
                        self.generate_clear_path(currlevel,
                                                 downstair_pos,
                                                 theroom.door_pos,
                                                 level_layout.all_rooms)
            if level_layout.min_barrels > 0:
                self.generate_barrels(currlevel,
                                      level_layout.min_barrels,
                                      level_layout.all_rooms)
            if level_layout.mons:
                Logger.info(f'Generating mons z:{z}')
                self.generate_mons(self.monster_classes, currlevel, 0,
                                   currlevel.LevelDifficulty.max)
            if level_layout.items > 0:
                self.generate_items(currlevel, level_layout.items)
            if level_layout.runes > 0:
                self.generate_runes(currlevel, level_layout.runes)
            if level_layout.plants > 0:
                self.generate_plants(currlevel, level_layout.plants)
            if level_layout.lights > 0:
                self.generate_lights(currlevel, level_layout,
                                     level_layout.all_rooms)
            # make sure player can be placed, even after placing all items down
            if z == config.PLAYERZ:
                self.LevelManager.add_to_level(tower.Floor(),
                                          config.PLAYERPOS,
                                          currlevel.z,
                                          overwrite=True)

    def generate_floor(self, currlevel):
        '''Adds floors to the entity array'''
        for r in range(self.levelrows):
            for c in range(self.levelcols):
                self.LevelManager.add_to_level(tower.Floor(),
                                          [r,c],
                                          currlevel.z,
                                          overwrite=True)

    def generate_outer_walls(self, currlevel):
        '''Adds surrounding walls to the entity array'''
        for r in range(self.levelrows):
            for c in range(self.levelcols):
                if (r == 0 or c == 0 or r == self.levelrows-1 or
                    c == self.levelcols-1):
                    wall_piece = self.get_wall_piece()
                    self.LevelManager.add_to_level(wall_piece,
                                              [r,c],
                                              currlevel.z,
                                              overwrite=True)

    def generate_upstair(self, currlevel, level_layout):
        '''Places an upstairs in a random spot, returns the placement'''
        pts = copy.copy(self.all_pts)
        for room in level_layout.all_rooms:
            for pt in room.pts:
                pts.remove(pt)
        if level_layout.downstair_pos in pts:
            Logger.info(f'Remove downstair from upstair gen: {level_layout.downstair_pos}')
            pts.remove(level_layout.downstair_pos)
        if level_layout.upstair_pos:
            r,c = level_layout.upstair_pos
        else:
            r,c = utility.get_random_pt(self.RNG, pts)
        self.LevelManager.add_to_level(tower.StairUp(),
                                  [r,c],
                                  currlevel.z,
                                  overwrite=True)
        Logger.info(f'Placed UPSTAIR z:{currlevel.z}: {(r,c)}')
        return (r,c)
    
    def generate_downstair(self, currlevel, levellayout):
        '''Places the downstairs at the designated spot, returns the placement'''
        if not levellayout.downstair_pos:
            Logger.error(f'ERROR: downstair position is empty! z:{currlevel.z}')
            return ()
        self.LevelManager.add_to_level(tower.StairDown(),
                                  levellayout.downstair_pos,
                                  currlevel.z,
                                  overwrite=True)
        Logger.info(f'Placed DOWNSTAIR z:{currlevel.z} {levellayout.downstair_pos}')
        return levellayout.downstair_pos

    def generate_clear_path(self, currlevel, a, b, all_rooms):
        '''Creates a floor path between points a -> b'''
        if not a or not b:
            Logger.error(f'Error: Clearing a path between {a}->{b} cannot be None!')
            return
        grid = [[max([ent.layer for ent in elist]) for elist in row]
                    for row in currlevel.EntityLayer]
        for theroom in all_rooms:
            for pt in theroom.pts:
                grid[pt[0]][pt[1]] = layer.Layer.WALL_LAYER + 10
        pts = algo.dijkstra(grid, tuple(a), tuple(b), diagonals=False)
        Logger.info(f'Clear Path ({currlevel.z}): {a} -> {b}\n{pts}')
        if pts:
            for pt in pts:
                maxlayer = max([x.layer for x in currlevel.EntityLayer[pt[0]][pt[1]]])
                if maxlayer >= layer.Layer.WALL_LAYER:
                    self.LevelManager.add_to_level(tower.Floor(),
                                              pt,
                                              currlevel.z,
                                              overwrite=True)

    def generate_walls(self, currlevel, minwalls, all_rooms):
        '''
        Generates walls on the level using predetermined shapes
        Minimum walls counts how many wall spaces need to be covered in the level
        '''
        wallsplaced = 0
        attempt = 0
        # go through until minimum wall amount was reached or max tries
        pts = copy.copy(self.all_pts)
        while wallsplaced < minwalls and attempt < config.MAX_RETRIES and pts:
            attempt += 1
            idx = self.RNG.randint(0,len(pts)-1)
            pt = pts.pop(idx)
            # grab a shape and rotate it
            shape = self.wall_shapes[self.RNG.randint(0,len(self.wall_shapes)-1)]
            times = self.RNG.randint(0,3)
            for _ in range(times):
                shape = [list(row) for row in zip(*shape[::-1])]
            for sr,srows in enumerate(shape):
                for sc,scols in enumerate(srows):
                    if not scols:
                        continue

                    place_at = [pt[0]+sr,pt[1]+sc]

                    if self.in_any_rooms(place_at, all_rooms):
                        continue

                    wall_piece = self.get_wall_piece()

                    if not self.LevelManager.is_entity_pos_valid(currlevel, wall_piece, place_at):
                        continue

                    if self.LevelManager.add_to_level(wall_piece, place_at, currlevel.z):
                        wallsplaced += 1
                        if wallsplaced >= minwalls:
                            return

        Logger.warning(f'WALL GEN MAX RETRIES')

    def generate_barrels(self, currlevel, min_barrels, all_rooms):
        '''Add barrels to the level'''
        barrels_placed = 0
        attempt = 0
        pts = copy.copy(self.all_pts)
        while barrels_placed < min_barrels and attempt < config.MAX_RETRIES and pts:
            attempt += 1
            idx = self.RNG.randint(0,len(pts)-1)
            pt = pts.pop(idx)
            shape = self.wall_shapes[self.RNG.randint(0,len(self.wall_shapes)-1)]
            times = self.RNG.randint(0,3)
            for _ in range(times):
                shape = [list(row) for row in zip(*shape[::-1])]
            for sr,srows in enumerate(shape):
                for sc,scols in enumerate(srows):
                    if not scols:
                        continue
                    place_at = [pt[0]+sr, pt[1]+sc]
                    if self.in_any_rooms(place_at, all_rooms):
                        continue
                    barrel = tower.Barrel()
                    if not self.LevelManager.is_entity_pos_valid(currlevel, barrel, place_at):
                        continue
                    if self.LevelManager.add_to_level(barrel,
                                                 place_at,
                                                 currlevel.z):
                        barrels_placed += 1
            if barrels_placed >= min_barrels:
                return
        Logger.warning(f'BARREL GEN MAX RETRIES')

    def generate_lights(self, currlevel, level_layout, all_rooms):
        '''Add lights to the level'''
        pts = copy.copy(self.all_pts)
        for theroom in all_rooms:
            for pt in theroom.pts:
                pts.remove(pt)
        for stairpos in [level_layout.upstair_pos,level_layout.downstair_pos]:
            if stairpos and stairpos in pts:
                pts.remove(stairpos)
        for _ in range(level_layout.lights):
            r,c = utility.get_random_pt(self.RNG, pts)
            _,myentity  = utility.get_max_entity(currlevel.EntityLayer[r][c])
            valid = all([False if type(ent) == tower.Light else True for ent in currlevel.EntityLayer[r][c]])
            if myentity.layer < layer.Layer.WALL_LAYER and valid:
                light = tower.Light()
                self.LevelManager.add_to_level(light, (r,c), currlevel.z)

    def generate_mons(self, spawn_classes, currlevel, starting_difficulty, level_difficulty):
        '''Add monsters to the level'''

        all_mons = [m for m in spawn_classes if m.difficulty <= level_difficulty]
        if len(all_mons) <= 0:
            Logger.error(f'Level:{currlevel.z} Monster spawner empty!')
            return
        attempt = 0
        while (starting_difficulty < level_difficulty and
               attempt < config.MAX_RETRIES):
            attempt += 1
            Logger.info(f'Attempt mons gen: {attempt} difficulty: {starting_difficulty} ({level_difficulty})')
            r,c = utility.get_random_pt(self.RNG, self.all_pts)
            if len(all_mons) <= 1:
                n = 0
            else:
                n = self.RNG.randint(0, len(all_mons)-1)
            new_mon = all_mons[n]()
            if not self.LevelManager.is_entity_pos_valid(currlevel, new_mon, (r,c)):
                continue
            if self.LevelManager.add_to_level(new_mon, (r,c), currlevel.z):
                starting_difficulty += new_mon.difficulty
                Logger.info(f'Adding new mon to level: {new_mon}')
                self.generate_pack_mons(spawn_classes,
                                        currlevel,
                                        all_mons[n],
                                        (r,c))
        if attempt >= config.MAX_RETRIES:
            Logger.warning('Generate mons max retries!')

    def generate_pack_mons(self, spawn_classes, currlevel, mon, pos):
        '''Generate pack monsters based on pack leader'''

        if not hasattr(mon, 'pack') or not hasattr(mon, 'packtype'):
            return

        packmons = [m for m in spawn_classes if m.__name__ in mon.packtype]
        if not packmons:
            Logger.warning(f'Monster pack list empty!')
            return

        for ix in range(mon.pack):
            attempt = 0
            genpts = utility.generate_surrounding_pts(self.RNG)
            while attempt < config.MAX_RETRIES:
                attempt += 1
                if len(packmons) == 1:
                    n = 0
                else:
                    n = self.RNG.randint(0, len(packmons)-1)
                new_mon = packmons[n]()
                dx,dy = next(genpts, (None,None))
                if dx == None or dy == None:
                    Logger.warning('Generate pack mons max nearby points!')
                    break
                r = pos[0]+dx
                c = pos[1]+dy
                Logger.info(f'Pack mons trying point: ({r},{c})')
                if not self.LevelManager.is_entity_pos_valid(currlevel, new_mon, (r,c)):
                    continue
                if self.LevelManager.add_to_level(new_mon, (r,c), currlevel.z):
                    Logger.info(f'Adding pack mon to level: {new_mon}')
                    break
            if attempt >= config.MAX_RETRIES:
                Logger.warning('Generate pack mons max retries!')

    def generate_mon_amount(self, spawn_classes, currlevel, starting_difficulty, level_difficulty, fixed_amount, fovpoints):
        '''Add monsters to level by a certain amount'''
        generated_amount = 0
        all_mons = [m for m in spawn_classes if m.difficulty <= level_difficulty]
        attempt = 0
        while (starting_difficulty < level_difficulty and
               attempt < config.MAX_RETRIES and
               generated_amount < fixed_amount):
            attempt += 1
            Logger.info(f'Attempt fixed mons gen: {attempt} difficulty: {starting_difficulty} ({level_difficulty})')
            pt = utility.get_random_pt(self.RNG, self.all_pts, invalidpts=fovpoints)
            r = pt[0]
            c = pt[1]
            n = self.RNG.randint(0, len(all_mons)-1)
            new_mon = all_mons[n]()
            if not self.LevelManager.is_entity_pos_valid(currlevel, new_mon, (r,c)):
                continue
            if self.LevelManager.add_to_level(new_mon, (r,c), currlevel.z):
                starting_difficulty += new_mon.difficulty
                generated_amount += 1
                Logger.info(f'Adding new mon to level: {new_mon}')
                self.generate_pack_mons(spawn_classes,
                                        currlevel,
                                        all_mons[n],
                                        (r,c))
        if attempt >= config.MAX_RETRIES:
            Logger.warning('Generate mons max retries!')

    def generate_items(self, currlevel, item_amount):
        '''Add items to the level'''
        attempt = 0
        while item_amount > 0 and attempt < config.MAX_RETRIES:
            r,c = utility.get_random_pt(self.RNG, self.all_pts)
            new_item = None
            n = self.RNG.randint(0, len(self.spawn_items)-1)
            new_item = self.spawn_items[n]()
            if not self.LevelManager.is_entity_pos_valid(currlevel, new_item, (r,c)):
                continue
            if self.LevelManager.add_to_level(new_item, (r,c), currlevel.z):
                item_amount -= 1

    def generate_runes(self, currlevel, rune_amount):
        '''Add runes to the level'''
        attempt = 0
        while rune_amount > 0 and attempt < config.MAX_RETRIES:
            r,c = utility.get_random_pt(self.RNG, self.all_pts)
            n = self.RNG.randint(0, len(self.rune_classes)-1)
            new_rune = self.rune_classes[n]()
            if not self.LevelManager.is_entity_pos_valid(currlevel, new_rune, (r,c)):
                continue
            if self.LevelManager.add_to_level(new_rune, (r,c), currlevel.z):
                rune_amount -= 1

    def generate_key(self, currlevel, key_amount=1):
        '''Drop a key onto the level'''
        pts = copy.copy(self.all_pts)
        attempt = 0
        while attempt < config.MAX_RETRIES and pts and key_amount > 0:
            attempt += 1
            idx = self.RNG.randint(0,len(pts)-1)
            point = pts.pop(idx)
            r = point[0]
            c = point[1]
            key = room.Key()
            if not self.LevelManager.is_entity_pos_valid(currlevel, key, (r,c)):
                continue
            if self.LevelManager.add_to_level(key, (r,c), currlevel.z):
                key_amount -= 1
                frames = []
                delays = []
                for row in range(r):
                    frame = [['' for _ in grow] for grow in currlevel.EntityLayer]
                    for rx in range(row):
                        frame[rx][c] = '▓'
                    frames.append(frame)
                    delays.append(config.DROP_ANIM_DELAY)
                frame = [['' for _ in grow] for grow in currlevel.EntityLayer]
                frame[r][c] = '*'
                if utility.inbounds(frame, r-1, c-1):
                    frame[r-1][c-1] = '\\'
                if utility.inbounds(frame, r-1, c+1):
                    frame[r-1][c+1] = '/'
                if utility.inbounds(frame, r+1, c-1):
                    frame[r+1][c-1] = '/'
                if utility.inbounds(frame, r+1, c+1):
                    frame[r+1][c+1] = '\\'
                frames.append(frame)
                delays.append(config.DROP_ANIM_DELAY)
                origin = [0, 0, currlevel.z, 0]
                anim = animation.Animation(pos=origin,
                                           frames=frames,
                                           delays=delays,
                                           fg=color.COLOR.BRIGHT_YELLOW,
                                           always_visible=True)
                self.Animator.queueUp(self.LevelManager, anim)

    def generate_plants(self, currlevel, plant_amount):
        '''Add plants to the level'''
        current_plants = 0
        attempt = 0
        pts = copy.copy(self.all_pts)
        while (current_plants < plant_amount and
               attempt < config.MAX_RETRIES and pts):
            attempt += 1
            idx = self.RNG.randint(0,len(pts)-1)
            pt = pts.pop(idx)
            first_pad = utility.get_one_layer_pts(pt, self.levelrows,
                                                  self.levelcols, shape='cross')
            n = self.RNG.randint(0, len(self.plant_classes)-1)
            plant_class = self.plant_classes[n]
            for pos in first_pad:
                second_pad = utility.get_one_layer_pts(pos, self.levelrows,
                                                       self.levelcols,
                                                       shape='cross')
                for pos2 in second_pad:
                    plant_present = False
                    for ent in currlevel.EntityLayer[pos2[0]][pos2[1]]:
                        if ent.layer == layer.Layer.PLANT_LAYER:
                            plant_present = True
                    if plant_present:
                        continue
                    plant = plant_class()
                    if self.RNG.randint(1,3) == 1:
                        if not self.LevelManager.is_entity_pos_valid(currlevel,
                                                                 plant, pos2):
                            continue
                        if self.LevelManager.add_to_level(plant,
                                                          pos2, currlevel.z):
                            current_plants += 1
                        if current_plants >= plant_amount:
                            return
        Logger.warning(f'PLANT GEN MAX RETRIES')

    def generate_rooms(self, currlevel, room_chance):
        '''Add a random room to the level'''
        if self.RNG.randint(1,100) > room_chance:
            return []
        gen_rooms = []
        rooms = 0
        attempt = 0
        pts = [[self.levelrows-1,0], [0,self.levelcols-1], [self.levelrows-1,self.levelcols-1]]
        if currlevel.z != 0:
            pts.append([0,0])
        while rooms < 1 and attempt < config.MAX_RETRIES and pts:
            attempt += 1
            idx = self.RNG.randint(0,len(pts)-1)
            origin = pts.pop(idx)
            min_size = 4
            max_size = 7

            row_size = self.RNG.randint(min_size, max_size)
            col_size = self.RNG.randint(min_size, max_size)

            if origin[0] > self.levelrows/2:
                origin[0] = origin[0] - row_size
            if origin[1] > self.levelcols/2:
                origin[1] = origin[1] - col_size
            
            theroom = room.Room(origin, row_size, col_size)
            theroom.place_room(self.LevelManager, currlevel, self.RNG)
            gen_rooms.append(theroom)
            rooms += 1
        return gen_rooms

    def get_wall_piece(self):
        '''Return a random wall'''
        return self.wall_classes[self.RNG.randint(0, len(self.wall_classes)-1)]()

    def in_any_rooms(self, pt, all_rooms):
        '''Returns if a point is in a room on the level'''
        for theroom in all_rooms:
            if theroom.inroom(pt):
                return True
        return False
    
    def get_chest_items(self, max_value=1):
        '''Return a list of chest items for a max value'''
        all_items = [i for i in self.chest_items if i.chest_value <= max_value]
        for i in self.chest_items:
            Logger.info(f'{i}')
            Logger.info(f'{i.chest_value} <= {max_value}')
        attempt = 0
        value = 0
        chest_bag = []
        while value < max_value and attempt < config.MAX_RETRIES:
            n = self.RNG.randint(0, len(all_items)-1)
            bag_item = all_items[n]()
            value += bag_item.chest_value
            chest_bag.append(bag_item)
            Logger.info(f'Chest generation adding: {bag_item}')
        return chest_bag


