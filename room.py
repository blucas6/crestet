import entity
import inventory
import layer
import typeid
import color
import utility
import wall
import logging
import tower
import component
import item

Logger = logging.getLogger(__name__)

class Key(entity.Entity):
    def __init__(self):
        super().__init__(typeid=typeid.TID.KEY,
                         name='Key',
                         glyph='}',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.VERY_SMALL,
                         fg=color.COLOR.YELLOW)
        self.ItemTraits = component.ItemTraits(
                itemtype=inventory.ItemType.NOEQUIP)

class Chest(entity.Entity):
    def __init__(self):
        super().__init__(typeid=typeid.TID.BED,
                         name='Chest',
                         glyph='±',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.MEDIUM,
                         fg=color.COLOR.YELLOW)
        self.bag = []
        self.max_value = 0
        '''Bag is a list of items the chest contains'''

    def update_state(self):
        '''Update the chest color'''
        if self.bag:
            self.fg = color.COLOR.YELLOW
        else:
            self.fg = color.COLOR.GREY

    def on_init(self, levelmanager, generator, rng, animator, messenger, menumanager, statemachine):
        '''Fill chest with items'''
        super().on_init(levelmanager, generator, rng, animator, messenger, menumanager, statemachine)
        Logger.info(f'Chest initialization')
        self.bag = self.Generator.get_chest_items(self.max_value)
        self.update_state()

    def on_top(self, entity):
        '''Spill items if the entity carries a key'''
        if not hasattr(entity, 'Inventory'):
            return
        Logger.info(f'Chest on top trigger')
        if self.bag:
            if not entity.Inventory.has_key():
                self.Messenger.add_no_key_message(entity)
            else:
                key = entity.Inventory.get_key()
                currlevel = self.LevelManager.Levels[self.z]
                for pt in utility.generate_surrounding_pts(self.RNG):
                    if not self.bag:
                        Logger.info(f'chest empty')
                        break
                    chest_item = self.bag[-1]
                    r = pt[0] + self.row
                    c = pt[1] + self.col
                    if not self.LevelManager.is_entity_pos_valid(currlevel, chest_item, (r,c)):
                        continue
                    maxlayer = utility.get_max_layer(currlevel.EntityLayer[r][c])
                    if maxlayer < layer.Layer.STAIR_LAYER:
                        if self.LevelManager.add_to_level(chest_item, (r,c), currlevel.z):
                            Logger.info(f'chest placed {chest_item}')
                            self.bag.pop()
            self.update_state()

class Bed(entity.Entity):
    def __init__(self):
        super().__init__(typeid=typeid.TID.BED,
                         name='Bed',
                         glyph='¬',
                         layer=layer.Layer.BARREL_LAYER,
                         size=entity.Size.MEDIUM,
                         fg=color.COLOR.CYAN)
        self.Breakable = component.Breakable(max_dmg=1, smashed_item=item.Wood())

class Dresser(entity.Entity):
    def __init__(self):
        super().__init__(typeid=typeid.TID.DRESSER,
                         name='Dresser',
                         glyph='ʭ',
                         layer=layer.Layer.BARREL_LAYER,
                         size=entity.Size.MEDIUM,
                         fg=color.COLOR.YELLOW)
        self.Breakable = component.Breakable(max_dmg=1, smashed_item=item.Wood())

class Room:
    def __init__(self, origin, row_size, col_size):
        self.origin = origin
        '''Top left point of the room'''
        self.row_size = row_size
        '''Room height'''
        self.col_size = col_size
        '''Room width'''
        self.pts = set()
        '''All the points in the room'''
        self.furniture_pts = []
        '''Available points for furniture'''
        self.door_pos = None
        '''Record of where the door was placed'''

        self.get_room_pts()

    def get_room_pts(self):
        '''Set up the room points'''
        self.pts = set()
        for rw in range(self.row_size+1):
            for cl in range(self.col_size+1):
                self.pts.add((self.origin[0]+rw, self.origin[1]+cl))
                if (rw == 1 or rw == self.row_size-1) and (cl > 0 and cl < self.col_size-1):
                    self.furniture_pts.append((self.origin[0]+rw, self.origin[1]+cl))

    def inroom(self, pt):
        '''Check point list if a point is in a room'''
        if tuple(pt) in self.pts:
            return True
        return False

    def place_room(self, levelmanager, currlevel, rng):
        '''Put the room onto the level'''
        Logger.info(f'Placing room: {self.origin} r:{self.row_size} c:{self.col_size}')
        outer_walls = []
        for rw in range(self.row_size+1):
            if rw == 0 or rw == self.row_size:
                for cl in range(self.col_size+1):
                    pos = [self.origin[0] + rw, self.origin[1] + cl]
                    if not levelmanager.is_entity_pos_valid(currlevel, wall.Limestone(), pos):
                        continue
                    if levelmanager.add_to_level(wall.Limestone(), pos, currlevel.z):
                        if cl > 0 and cl < self.col_size:
                            outer_walls.append(pos)
            else:
                for cl in range(self.col_size+1):
                    pos = [self.origin[0] + rw, self.origin[1] + cl]
                    if cl == 0 or cl == self.col_size:
                        if not levelmanager.is_entity_pos_valid(currlevel, wall.Limestone(), pos):
                            continue
                        if levelmanager.add_to_level(wall.Limestone(), pos, currlevel.z):
                            outer_walls.append(pos)
                    else:
                        levelmanager.add_to_level(tower.StoneFloor(), pos, currlevel.z, overwrite=True)

        self.door_pos = outer_walls[rng.randint(0, len(outer_walls)-1)]
        levelmanager.add_to_level(tower.StoneFloor(), self.door_pos, currlevel.z, overwrite=True)
        levelmanager.add_to_level(tower.Door(), self.door_pos, currlevel.z)

        idx = rng.randint(0, len(self.furniture_pts)-1)
        bed_pos = self.furniture_pts[idx]
        levelmanager.add_to_level(Bed(), bed_pos, currlevel.z)
        self.furniture_pts.pop(idx)

        idx = rng.randint(0, len(self.furniture_pts)-1)
        dresser_pos = self.furniture_pts[idx]
        levelmanager.add_to_level(Dresser(), dresser_pos, currlevel.z)
        self.furniture_pts.pop(idx)

        idx = rng.randint(0, len(self.furniture_pts)-1)
        chest_pos = self.furniture_pts[idx]
        chest = Chest()
        chest.max_value = currlevel.z + 1
        levelmanager.add_to_level(chest, chest_pos, currlevel.z)
        self.furniture_pts.pop(idx)


