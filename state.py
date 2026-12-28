import enum
import logging

Logger = logging.getLogger(__name__)

class Event(enum.Enum):
    '''
    Event types from user

    NA    : not an event - nothing happens
    CLEAR : clearing event - reset menus and message window, render screen
    BLANK : empty event - check message loop and render the screen, no clearing or game loop
    EVENT : normal event - full game loop
    '''
    NA = -1
    CLEAR = 0
    BLANK = 1
    EVENT = 2

class GameState(enum.Enum):
    '''
    Game States:
        1: User inputting actions to the player
        2: Game is over (winning/losing)
        3: Pausing will block player actions
        4: Motion will block player actions until the second event arrives
        5: Charging will update the game without user interactions
    '''
    PLAYING = 1
    END = 2
    PAUSEONMSG = 3
    MOTION = 4
    CHARGING = 5
    INTERACTING = 6
    LOOKING = 7
    VIEWING = 8

class StateMachine:
    def __init__(self):
        self.GameState = GameState.PLAYING
        self.StateStack = []
        '''Current state of the game'''
        self.callback = None

    def new_state(self, newstate):
        '''
        Change the game state
        '''
        if newstate == 'msgQFull' and self.GameState != GameState.END:
            # too many messages to display, block user input until resolved
            self.StateStack.append(self.GameState)
            self.GameState = GameState.PAUSEONMSG
        elif newstate == 'msgQEmpty' and self.GameState == GameState.PAUSEONMSG:
            # if paused and msg queue is cleared, go back to normal
            self.GameState = self.StateStack.pop()
        elif newstate == 'endgame':
            self.GameState = GameState.END
        elif newstate == 'reset':
            self.GameState = GameState.PLAYING
        elif newstate == 'motion' and self.GameState == GameState.PLAYING:
            # start the key motion
            self.StateStack.append(self.GameState)
            self.GameState = GameState.MOTION
        elif newstate == 'done' and (self.GameState == GameState.MOTION or
                                     self.GameState == GameState.INTERACTING or
                                     self.GameState == GameState.LOOKING or
                                     self.GameState == GameState.VIEWING or 
                                     self.GameState == GameState.PAUSEONMSG):
            # end the key motion
            self.GameState = self.StateStack.pop()
        elif newstate == 'startrun' and self.GameState == GameState.PLAYING:
            # start the charge
            self.GameState = GameState.CHARGING
        elif newstate == 'endrun' and self.GameState == GameState.CHARGING:
            # end the charge
            self.GameState = GameState.PLAYING
        elif (newstate == 'interact' and
             (self.GameState == GameState.PLAYING or self.GameState == self.GameState.CHARGING)):
            self.StateStack.append(self.GameState)
            self.GameState = GameState.INTERACTING
        elif newstate == 'looking' and (self.GameState == GameState.PLAYING or
                                        self.GameState == GameState.END):
            self.StateStack.append(self.GameState)
            self.GameState = GameState.LOOKING
        elif newstate == 'viewing' and (self.GameState == GameState.PLAYING or
                                        self.GameState == GameState.END):
            self.StateStack.append(self.GameState)
            self.GameState = GameState.VIEWING

        Logger.info(f'{newstate}->{self.GameState} ({self.StateStack})')


