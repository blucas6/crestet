import algo
import config
import math
import layer
import logging
import copy

Logger = logging.getLogger(__name__)

ONE_LAYER_CIRCLE = [(1,-1),(1,0),(1,1),(0,-1),(0,0),(0,1),(-1,-1),(-1,0),(-1,1)]
ONE_LAYER_CROSS = [(0,0), (-1,0), (1,0), (0,-1), (0,1)]
TWO_LAYER_CIRCLE = [(-2,-2),(-2,-1),(-2,0),(-2,1),(-2,2),(-1,-2),(-1,2),(0,-2),(0,2),(1,-2),(1,2),(2,-2),(2,-1),(2,0),(2,1),(2,2)]

ONE_LAYER_CONE = {
        1: [(0,-1),(1,-1),(1,0)],
        2: [(1,-1),(1,0),(1,1)],
        3: [(1,0),(1,1),(0,1)],
        4: [(-1,-1),(0,-1),(1,-1)],
        5: [],
        6: [(-1,1),(0,1),(1,1)],
        7: [(0,-1),(-1,-1),(-1,0)],
        8: [(-1,-1),(-1,0),(-1,1)],
        9: [(-1,0),(-1,1),(0,1)]
}

TWO_LAYER_CONE = {
        1: [(0,-2),(2,0)],
        2: [(2,-2),(2,-1),(2,0),(2,1),(2,2)],
        3: [(2,0),(0,2)],
        4: [(-2,-2),(-1,-2),(0,-2),(1,-2),(2,-2)],
        5: [],
        6: [(-2,2),(-1,2),(0,2),(1,2),(2,2)],
        7: [(0,-2),(-2,0)],
        8: [(-2,-2),(-2,-1),(-2,0),(-2,1),(-2,2)],
        9: [(-2,0),(0,2)]
}

THREE_LAYER = {
        1: [(1,-2),(2,-1)],
        2: [(3,-1),(3,0),(3,1)],
        3: [(2,1),(1,2)],
        4: [(-1,-3),(0,-3),(1,-3)],
        5: [],
        6: [(-1,3),(0,3),(1,3)],
        7: [(-1,-2),(-2,-1)],
        8: [(-3,-1),(-3,0),(-3,1)],
        9: [(-2,1),(-1,2)]
}

def get_cone_from_key(key, cone):
    try:
        return cone[key]
    except:
        return []

def generate_rand_pts(allpts, rng):
    '''Yield random points without repeating values'''
    pts = copy.copy(allpts)
    while pts:
        if len(pts) == 1:
            yield pts.pop()
        else:
            yield pts.pop(rng.randint(0, len(pts)-1))

def generate_surrounding_pts(rng):
    '''Yield points starting from one layer and then two layers around'''
    pts = copy.copy(ONE_LAYER_CIRCLE)
    rng.shuffle(pts)
    for pt in pts:
        yield pt
    pts = copy.copy(TWO_LAYER_CIRCLE)
    rng.shuffle(pts)
    for pt in pts:
        yield pt

def is_pt_near(src, dest):
    '''Returns true for points that are touching'''
    for pt in ONE_LAYER_CIRCLE:
        nearpt = (pt[0] + src[0], pt[1] + src[1])
        if nearpt == dest:
            return True
    return False

def get_one_layer_pts(pos, rows, cols, shape='circle'):
    '''
    Pass in a position to return all points around that position
    '''
    useshape = []
    if shape == 'circle':
        useshape = ONE_LAYER_CIRCLE
    elif shape == 'cross':
        useshape = ONE_LAYER_CROSS
    pts = []
    for r,c in useshape:
        row = pos[0] + r
        col = pos[1] + c
        if row > -1 and col > -1 and row < rows and col < cols:
            pts.append([row,col])
    return pts

def key_to_direction(key):
    '''Send a key (1, 2, ...) and get result (dx,dy)'''
    return ONE_LAYER_CIRCLE[int(key)-1]

def get_max_layer(entitylist):
    '''Returns the highest layer in the entity list'''
    try:
        return max([int(x.layer) for x in entitylist])
    except:
        return -1

def get_max_entity(entitylist):
    '''Returns the index and the entity with the largest layer'''
    return max(enumerate(entitylist), key=lambda x: x[1].layer)

def get_new_pos(currpos, key):
    '''Pass a position and a direction key to get a new position'''
    return currpos[0] + ONE_LAYER_CIRCLE[key-1][0],currpos[1] + ONE_LAYER_CIRCLE[key-1][1]

def find_last_position(direction_key, start_row, start_col, entitylayer,
                       stop_at=[layer.Layer.MONSTER_LAYER,
                                layer.Layer.BARREL_LAYER],
                       stop_before=[layer.Layer.WALL_LAYER]):
    '''
    Returns the final position of an object traveling in a direction
    '''
    direction = ONE_LAYER_CIRCLE[int(direction_key)-1]
    objr = start_row
    objc = start_col

    while True:
        r,c = objr + direction[0], objc + direction[1]
        if entitylayer:
            maxlayer = max([x.layer for x in entitylayer[r][c]])
            if maxlayer in stop_at:
                objr, objc = r, c
                break
            elif maxlayer in stop_before:
                break
        objr, objc = r, c
    return objr,objc

def entitylayer_to_grid(entitylayer, max_layer):
    '''Get a 0,1 grid from an layer.Layer'''
    return [[1 if get_max_layer(elist) > max_layer
             else 0
            for elist in row]
            for row in entitylayer]

def soft_entitylayer_to_grid(entitylayer):
    return [[20 if get_max_layer(elist) == layer.Layer.WALL_LAYER
             else get_max_layer(elist)
             for elist in row] for row in entitylayer]

def get_path_pts(entitylayer, start_row, start_col, end_row, end_col):
    '''Return a boolean grid and a pts list for the path from start to end'''
    # construct a grid of [0-1] (makes sure path to end point is valid)
    grid = entitylayer_to_grid(entitylayer, layer.Layer.MONSTER_LAYER)
    returncode, pts = algo.astar(grid, (start_row,start_col), (end_row,end_col))
    if returncode != algo.ASTAR.SUCCESS:
        Logger.error(f'Error: failed to find path -> {returncode.name}')
        return grid, []
    return grid, pts

def get_pts(rows, cols):
    '''Get all points within a length and width'''
    pts = []
    for r in range(rows):
        for c in range(cols): 
            pts.append((r,c)) 
    return pts

def get_random_pt(rng, allpts, invalidpts=[]):
    '''Get a random pt from an array'''
    invalidpts = set(invalidpts)
    validpts = [pt for pt in allpts if pt not in invalidpts] 
    if len(validpts) == 1:
        return validpts[0]
    else:
        return validpts[rng.randint(0, len(validpts)-1)]

def find_entities_by_typeid(currlevel, pts, typeid):
    '''In a set of FOV points, check if the entity exists'''
    ents = []
    for pt in pts:
        for ent in currlevel.EntityLayer[pt[0]][pt[1]]:
            if ent.typeid == typeid:
                ents.append(pt)
    return ents

def inbounds(grid, r, c):
    '''
    Checks if a position is valid within the screen buffer
    '''
    if (r > len(grid)-1 or r < 0 or c > len(grid[r])-1 or c < 0):
        return False
    return True

def dist(pta, ptb):
    return math.sqrt(
        (pta[0]-ptb[0])*(pta[0]-ptb[0]) + (pta[1]-ptb[1])*(pta[1]-ptb[1])
    )

def points_aligned(pta, ptb):
    drow = pta[0] - ptb[0]
    dcol = pta[1] - ptb[1]
    if drow == 0 or dcol == 0 or abs(drow) == abs(dcol):
        return True
    return False

def get_line_between_pts(pta, ptb, entitylayer):
    line = []
    dr = pta[0] - ptb[0]
    dc = pta[1] - ptb[1]
    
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

    posr = ptb[0]
    posc = ptb[1]
    while inbounds(entitylayer, posr+dr, posc+dc):
        posr += dr
        posc += dc
        line.append((posr, posc))
    return line

