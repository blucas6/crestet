import config
import utility

class AnimationFrame:
    '''Data structure to hold a single animation frame'''
    def __init__(self, frame, delay=config.DEFAULT_ANIM_DELAY):
        # probably will add color buffer here in the future
        # that way animations can have many colors
        self.frame = frame
        '''A single 2D frame buffer of what to display'''
        self.delay = delay
        '''Delay between frames (engine will sleep)'''

class Animation:
    '''
    Holds all data for a single animation
    '''
    def __init__(self, pos, frames: list, delays: list, fg, bg=-1,
                 always_visible=False):
        self.pos = pos
        '''Position of the animation relative to the map'''
        self.animation_frames = []
        '''List of animation frames'''
        '''Color of the animation'''
        self.fg = fg
        '''Foreground color of animation'''
        self.bg = bg
        '''Background color of animation'''
        self.always_visible = always_visible
        '''Animations will not be cut with player FOV'''

        # load animation frames
        if not delays:
            delays = [config.DEFAULT_ANIM_DELAY for _ in frames]
        for frame,delay in zip(frames,delays):
            af = AnimationFrame(frame, delay)
            self.animation_frames.append(af)

class Animator:
    '''
    Holds the animation queue
    '''
    def __init__(self):
        self.AnimationQueue = []
        '''Queue of animation objects'''

    def queueUp(self, levelmanager, animation: Animation):
        '''
        Queue an animation object to be displayed
        Only queue current level animations
        '''
        if levelmanager.currentz == animation.pos[2]:
            self.AnimationQueue.append(animation)
    
    def clearQueue(self):
        '''
        Clears the animation queue
        '''
        self.AnimationQueue = []

    def queue_up_line_anim(self, levelmanager,
                           row, col,
                           objr, objc, z,
                           color,
                           glyph='*'):
        '''Queue up a simple line animation from pt1 to pt2'''
        entitylayer = levelmanager.Levels[z].EntityLayer
        grid,pts = utility.get_path_pts(entitylayer, row, col, objr, objc)
        pts = pts[1:]
        frames = []
        delays = []
        for idx,pt in enumerate(pts):
            frame = [['' for _ in row] for row in grid]
            for jdx,pt in enumerate(pts[:idx+1]):
                frame[pt[0]][pt[1]] = glyph
            frames.append(frame)
            delays.append(config.THROW_ANIM_DELAY)
        origin = [0, 0, z, -1]
        anim = Animation(pos=origin,
                                   frames=frames,
                                   delays=delays,
                                   fg=color)
        self.queueUp(levelmanager, anim)
        

