import state
import component
import generator
import traceback
import timing as tt
import message
import config
import level
import display
import curses.ascii
import random
import secrets
import menu
import animation
import utility
import logging
import entity

Logger = logging.getLogger(__name__)

class Manager:
    def __init__(self):
        self.StateMachine = state.StateMachine()
        '''Controls the state of the game'''
        self.LevelManager = level.LevelManager()
        '''Handles the levels'''
        self.MenuManager = menu.MenuManager()
        '''Holds all information for displaying menus'''
        self.Animator = animation.Animator()
        '''Holds the animation queue'''
        self.Messager = message.Messager()
        '''Connection to the message queue instance'''
        self.Generator = generator.Generator()
        '''Sets up all levels from the config'''
        self.RNG = None

class Game:
    '''
    Game class controls the entire game execution from start to finish
    '''
    def __init__(self, seed=None, msgblocking=True, usedisplay=True,
                 timing=False):
        # Properties
        self.running = False
        '''If the game is running'''
        self.seed = seed 
        '''Random seed for random calls'''
        self.messageblocking = msgblocking
        '''Set to true to pause on multiple messages being displayed'''
        self.usedisplay = usedisplay
        '''Decides if to set up the game for displaying'''
        self.previousevent = ''
        '''Used for key motions of multiple characters'''
        self.turn = 0
        '''Keeps track of game turn'''
        self.playerFOV = True
        '''Use player FOV to generate map'''
        self.viewing_level = -1

        # Objects
        self.Manager = Manager()
        self.Display = display.Display()
        '''Utility class to organize displaying to the engine'''

        # Timing
        tt.Timing.allowTiming = timing

    def start(self):
        '''
        Entry point for the game to start, will call the main loop after
        full initialization
        '''
        self.display_setup()
        self.game_setup()

    def display_setup(self, timedelay: int=0):
        '''
        Sets up the display for outputting to the screen
        '''
        # setup display
        self.Display.init(self.usedisplay,
                          levelorigin=config.LEVELORIGIN,
                          timedelay=timedelay)

    def game_setup(self):
        '''
        Sets up the game from a fresh start
        '''
        try:
            # timing measurement if using timing
            tt.Timing.reset()
            tt.Timing.start('Game Setup')

            # start running
            self.running = True
            # reset turn
            self.turn = 0
            # set up seed
            if self.seed is None:
                self.seed = secrets.randbits(64)
            self.Manager.RNG = random.Random(self.seed)

            Logger.info(f'Game Settings:')
            Logger.info(f'  Running: {self.running}')
            Logger.info(f'  Seed: {self.seed}')
            Logger.info(f'  Messages Will Block: {self.messageblocking}')
            Logger.info(f'  Display: {self.Display.displayon}')
            Logger.info(f'  Turn: {self.turn}')
            Logger.info(f'  Player FOV: {self.playerFOV}')
            Logger.info(f'  Timing: {tt.Timing.allowTiming}')
            Logger.info(f'  Total Levels: {self.Manager.LevelManager.totallevels}')

            # level manager
            self.Manager.LevelManager.init(
                                   levelrows=config.LEVELROWS,
                                   levelcols=config.LEVELCOLS)
            # load generator with object classes
            self.Manager.Generator.load_classes()
            # load generator and run the generation
            self.Manager.Generator.load_config(config.LEVELROWS,
                                               config.LEVELCOLS)
            self.Manager.Generator.generate_levels(self.Manager)

            # menus
            leveling = self.Manager.LevelManager.Player.Leveling
            lvl = leveling.curr_level
            xp = leveling.xp
            nextlv = leveling.nextlv
            self.Manager.MenuManager.init(self.Manager.Messager,
                                  self.messageblocking,
                                  self.turn, lvl, xp, nextlv)

            # run loop a bunch
            for _ in range(config.PRE_LOOPS):
                self.loop(energy=25, event='.')

            # reset all turn counters
            self.turn = 0
            self.Manager.LevelManager.reset_turns(self.turn)
            self.update_menus()

            # add player to the map
            self.Manager.LevelManager.place_player(self.Manager,
                                                   config.PLAYERPOS,
                                                   config.PLAYERZ)
            # update player FOV
            self.Manager.LevelManager.Player.update_mental_map(
                    self.Manager.LevelManager.get_curr_level()
                )

            tt.Timing.end()

        except Exception as ex:
            self.end(errorex=ex, stack=traceback.format_exc())

    def main(self):
        '''Main loop'''
        if not self.running:
            return
        try:
            self.display_out()
            while self.running:
                event = self.Manager.Display.Engine.read_input()
                self.game_loop(event)
            self.end()
        except Exception as ex:
            self.end(errorex=ex, stack=traceback.format_exc())

    def game_loop(self, event):
        '''
        Single game loop based on an event
        '''
        eventtype,event = self.process_events(event)
        if eventtype == state.Event.CLEAR:
            self.clear_state()
        elif eventtype == state.Event.BLANK:
            # clear the previous message
            self.Manager.MenuManager.MessageMenu.clear()
            self.messages()
        elif eventtype == state.Event.EVENT:
            # event was valid, save it
            self.previousevent = event

            # update the player before the rest of the game
            energy = self.Manager.LevelManager.update_player(self.Manager)

            # render player move
            self.display_out()

            # update the game
            self.loop(energy, event)
        # output screen buffer to terminal
        if eventtype != state.Event.NA:
            self.display_out()

    def process_events(self, event):
        '''
        Gets an event and it's respective energy (continuously polling)
        '''
        if self.StateMachine.GameState != state.GameState.RUNNING:
            eventtype,event = self.event_type(event)
        else:
            # do not check for events if running
            eventtype = state.Event.EVENT
            event = ' '
            self.Display.pause_engine(config.CHARGE_FRAME_DELAY)
        return eventtype,event

    def clear_state(self):
        '''Clears all active states'''
        # clear the message queue
        self.Manager.MenuManager.MessageMenu.clear()
        # grab new message
        self.messages()
        # update inventory menu
        self.Manager.MenuManager.InventoryMenu.update(
                self.LevelManager.Player.Inventory)
        # clear any engine cursors
        self.Display.clear_cursor()
        # clear viewing level 
        self.viewing_level = -1

    def loop(self, energy, event):
        '''
        Execute one loop in the game loop
        '''

        Logger.info(f'GAMESTATE: {self.Manager.StateMachine.GameState}')

        # check for ending the game
        if not self.Manager.StateMachine.GameState == state.GameState.END:
            if self.win():
                self.Manager.StateMachine.new_state('endgame')
                self.Manager.Messager.add_text('You won!')
            elif self.lose():
                self.Manager.StateMachine.new_state('endgame')
                self.Manager.Messager.add_text('You died!')

        # increment the turn
        self.turn += 1

        if (self.Manager.StateMachine.GameState == state.GameState.INTERACTING and
            self.Manager.StateMachine.callback):
            self.Manager.StateMachine.callback(self.Manager.StateMachine, self.Manager.MenuManager, event)
        else:
            # update all entities
            self.Manager.LevelManager.update_all(self.Manager)

            # end the player charge, get back into playing mode
            if (self.Manager.StateMachine.GameState == state.GameState.RUNNING and
                not self.Manager.LevelManager.Player.Charge.charging):
                self.Manager.StateMachine.new_state('endrun')

        # update player FOV
        self.Manager.LevelManager.Player.update_mental_map(self.Manager.LevelManager.get_curr_level())

        # update all menus
        self.update_menus()

    def update_menus(self):
        '''Updates all menu texts'''
        # clear current message
        self.Manager.MenuManager.MessageMenu.clear()

        # update and grab any messages in the queue
        self.messages()

        ## MENUS
        # update status menu
        player = self.Manager.LevelManager.Player
        lvl = player.Leveling.curr_level
        currxp = player.Leveling.xp
        nextlv = player.Leveling.nextlv
        self.Manager.MenuManager.StatusMenu.update(self.turn, lvl, currxp, nextlv)

        # update health menu
        self.Manager.MenuManager.HealthMenu.update(player.Health)

        # update menu z level
        self.Manager.MenuManager.DepthMenu.update(self.LevelManager.currentz)

        # update inventory menu
        self.Manager.MenuManager.InventoryMenu.update(player.Inventory)

        # update combat menu
        self.Manager.MenuManager.CombatMenu.update(player.Combat, player.Inventory)

    def display_out(self):
        player = self.Manager.LevelManager.Player

        if self.Manager.StateMachine.GameState == state.GameState.VIEWING:
            currlevel = self.Manager.LevelManager.Levels[self.viewing_level]
        else:
            currlevel = self.Manager.LevelManager.get_curr_level()

        # get the either the entire level or the FOV
        if (self.Manager.StateMachine.GameState != state.GameState.VIEWING and
            self.playerFOV):
            entitylayer = player.Brain.mentalmap
            if not entitylayer and currlevel:
                entitylayer = currlevel.EntityLayer
        elif currlevel:
            entitylayer = currlevel.EntityLayer
        else:
            entitylayer = []

        # make sure there is a level to grab from
        # make sure player is not blind
        # display handles the light coloring
        if currlevel and entity.StatusEffect.BLIND not in player.status:
            lightlayer = currlevel.LightLayer
        else:
            lightlayer = []

        self.Display.render(entitylayer, lightlayer, self.Manager.MenuManager)

    def win(self):
        '''Returns true if the game has been won'''
        if self.Manager.LevelManager.Player.z == self.Manager.LevelManager.totallevels-1:
            return True
        return False

    def lose(self):
        '''Returns if the game is lost'''
        Logger.info(f'CHECK FOR LOSE: {self.Manager.LevelManager.Player.Health.alive}')
        if not self.Manager.LevelManager.Player.Health.alive:
            return True
        return False 

    def end(self, errorex=None, stack=''):
        '''Called when the game ends'''
        self.running = False
        self.Display.close_engine()
        tt.Timing.show()
        if errorex:
            error_str = f'\n**Critical Failure**\n{type(errorex).__name__}: {errorex}\n\n{stack}' 
            Logger.info(error_str)
            print(error_str)

    def messages(self):
        '''Deal with messages in the queue'''
        self.Manager.MenuManager.MessageMenu.update(
                self.Manager.LevelManager.Player.Brain.fovpoints,
                self.Manager.LevelManager.currentz,
                self.Manager.LevelManager.Player.status)
        if self.Manager.Messager.MsgQueue:
            # still more messages to process, msg queue should never be full if
            # non blocking mode is on
            self.Manager.StateMachine.new_state('msgQFull')
        else:
            self.Manager.StateMachine.new_state('msgQEmpty')

    def observation_event(self, event):
        if not event.isdigit():
            return state.Event.NA, event
        key = int(event)
        row,col = utility.get_new_pos(self.Display.cursor_position, key)
        self.Display.cursor_position = [row,col]
        if self.Manager.LevelManager.within_level((row,col), self.Manager.LevelManager.currentz):
            msg = ''
            map = []
            if self.playerFOV:
                map = self.Manager.LevelManager.Player.Brain.mentalmap[row][col]
            else:
                level = self.Manager.LevelManager.get_curr_level()
                if level:
                    map = level.EntityLayer[row][col]
            for ix,ent in enumerate(map):
                msg += ent.name
                if ix != len(map)-1:
                    msg += ','
            self.Manager.Messager.add_text(msg)
        return state.Event.BLANK, event

    def view_event(self, event):
        if self.viewing_level == -1:
            self.viewing_level = self.Manager.LevelManager.Player.z
        if event == '<':
            if self.viewing_level + 1 < len(self.Manager.LevelManager.Levels):
                self.viewing_level += 1
        elif event == '>':
            if self.viewing_level - 1 >= 0:
                self.viewing_level -= 1
        self.Manager.Messager.add_text(f'Viewing Level: {self.viewing_level+1}')
        return state.Event.BLANK, event
    
    def motion_event(self, event):
        '''Handles events that are part of a motion'''
        Logger.info(f'Motion: {self.previousevent} {event}')

        # Throwing/Charge Action
        directions = ['t', '5', 'F', 'c'] 
        if self.previousevent in directions:
            self.Manager.StateMachine.new_state('done')
            # expects a direction
            if not event.isdigit() or event == '5':
                self.Manager.Messager.add_text('Invalid direction!')
                return state.Event.CLEAR,event
            # valid direction increment turn
            # return the combined event
            if self.previousevent == '5':
                self.Manager.StateMachine.new_state('startrun')
            return state.Event.EVENT,self.previousevent+event

        # Inventory Action
        elif self.previousevent == 'e' or self.previousevent == 'u' or self.previousevent == 'd':
            self.Manager.StateMachine.new_state('done')
            return state.Event.EVENT,self.previousevent+event
        elif self.previousevent == 'a':
            # check to see if additional user input is required
            applyinfo = None
            try:
                applyinfo = self.Manager.LevelManager.Player.Inventory.get_apply_info(event)
            except Exception as e:
                self.Manager.Messager.add_text('Invalid inventory key!')
                self.Manager.StateMachine.new_state('done')
                return state.Event.CLEAR,event

            # direction request
            if applyinfo == component.ApplyInfo.DIRECTION:
                self.Manager.Messager.add_text('Direction?')
                self.previousevent += event
                return state.Event.CLEAR,event

            # no additional info
            self.Manager.StateMachine.new_state('done')
            return state.Event.EVENT,self.previousevent+event
        elif self.previousevent[0] == 'a':
            applyinfo = self.Manager.LevelManager.Player.Inventory.get_apply_info(self.previousevent[1])
            if (applyinfo == component.ApplyInfo.DIRECTION and 
                (not event.isdigit() or event == '5')):
                self.Manager.Messager.add_text('Invalid direction!')
                return state.Event.CLEAR,event
            else:
                # additional info event from apply received
                self.Manager.StateMachine.new_state('done')
                return state.Event.EVENT,self.previousevent+event
        return state.Event.CLEAR,event

    def player_event(self, event):
        '''Process all events that are player actions'''
        # Multi key action
        multikey_list = ['t', '5', 'e', 'u', 'F', 'a', 'd', 'c']
        if event in multikey_list:
            # throw
            if event == 't':
                if not self.Manager.LevelManager.Player.Inventory.has_ammo():
                    self.Manager.Messager.add_text('No ammo.')
                    return state.Event.CLEAR,event
                else:
                    self.Manager.Messager.add_text('Direction?')
            # equip
            elif event == 'e':
                self.Manager.Messager.add_text('Equip what?')
            # unequip
            elif event == 'u':
                self.Manager.Messager.add_text('Unequip what?')
            # apply
            elif event == 'a':
                self.Manager.Messager.add_text('Apply what?')
            # drop 
            elif event == 'd':
                self.Manager.Messager.add_text('Drop what?')
            else:
                self.Manager.Messager.add_text('Direction?')
            self.Manager.StateMachine.new_state('motion')
            self.previousevent = event
            return state.Event.CLEAR,event
        else:
            # Player
            return state.Event.EVENT,event

    def reset(self, new_seed=False):
        '''Restarts the game, new seed will generate a new game'''
        if new_seed:
            self.seed = None
        self.Manager.StateMachine.new_state('reset')
        self.Manager.MenuManager.showinteract = False
        self.game_setup()

    def event_type(self, event):
        '''
        Process key press event from engine
            NA:    does not count as an action
            CLEAR: will not cause an update because turn counter does not increase, updates menus
            EVENT: counts as a energy for updating entities
        '''
        # Disregard empty events
        if not event:
            return state.Event.NA,event
        # GAME ACTIONS
        if event == 'q':
            # QUIT
            self.running = False
        elif event == 'r':
            # RESET
            self.reset()
            return state.Event.BLANK,event
        elif event == 'R':
            # RESET with new SEED
            self.reset(new_seed=True)
            return state.Event.BLANK,event
        elif event == 'f':
            # TOGGLE FOV
            self.playerFOV = not self.playerFOV
            return state.Event.BLANK,event
        elif event == ' ' or event == chr(curses.ascii.ESC):
            # DO NOTHING - clears msg queue and previous event
            self.previousevent = ''
            self.Manager.StateMachine.new_state('done')
            return state.Event.CLEAR,event
        elif event == 'o':
            # START OBSERVATION TOOL
            self.Manager.StateMachine.new_state('looking')
            if self.Manager.StateMachine.GameState == state.GameState.LOOKING:
                self.Display.cursor_on = True
                prow, pcol = (self.Manager.LevelManager.Player.row,
                              self.Manager.LevelManager.Player.col)
                self.Display.cursor_position = [prow,pcol]
                self.Manager.Messager.add_text('-- Observation Tool --')
            return state.Event.BLANK,event
        elif event == 'v':
            # START VIEW MODE
            self.Manager.StateMachine.new_state('viewing')
            if self.Manager.StateMachine.GameState == state.GameState.VIEWING:
                self.Manager.Messager.add_text('-- View Mode --')
                self.viewing_level = self.LevelManager.Player.z
            return state.Event.BLANK,event
        elif self.Manager.StateMachine.GameState == state.GameState.MOTION:
            # MOTION
            return self.motion_event(event)
        elif self.Manager.StateMachine.GameState == state.GameState.PLAYING:
            # PLAYER ACTIONS
            return self.player_event(event)
        elif self.Manager.StateMachine.GameState == state.GameState.INTERACTING:
            # INTERACTING
            return state.Event.EVENT,event
        elif self.Manager.StateMachine.GameState == state.GameState.LOOKING:
            # OBSERVATION TOOL
            return self.observation_event(event)
        elif self.Manager.StateMachine.GameState == state.GameState.VIEWING:
            # VIEW MODE
            return self.view_event(event)

        # Defaults to returning NA for no action
        return state.Event.NA,event

