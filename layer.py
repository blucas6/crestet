import enum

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

