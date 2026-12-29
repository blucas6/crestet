import unittest
import weapon
import inspect
import typeid
import entity
import brain
import sys
import argparse
import utility
import item
import wall
import tower
import time
import os
import environment
import config
import json
import logging
import monster

# configure the logger here since not running from main
logging.basicConfig(
    level = logging.INFO,
    filename = 'test.log',
    filemode = 'w',
    format = "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

Logger = logging.getLogger(__name__)

class TestSuite(unittest.TestCase):
    '''
    Crestet Unit Test Suite
    '''
    displayon = False
    '''Run the unit tests with the display'''
    turn_delay = 0.3
    '''Turn delay for running with a display'''

    @classmethod
    def setUpClass(cls):
        '''Set up the entire environment'''
        Logger.info('=== UNIT TEST SETUP ===')

        # make small arena
        config.LEVELROWS = 8
        config.LEVELCOLS = 20

        # turn off breaking
        config.THROWING_BREAKS = False
        config.ENABLE_WIN = False

        # create .tmp for config files
        if not os.path.exists(os.path.dirname(config.SIM_LEVEL_CONFIG)):
            os.makedirs(os.path.dirname(config.SIM_LEVEL_CONFIG))

        # recreate the config
        data = None
        with open(config.LEVEL_CONFIG_FILE, 'r') as jfile:
            data = json.load(jfile)

        data['total_levels'] = 2
        data['special_levels'] = {}
        data['0']['floor'] = True
        data['0']['outer_walls'] = True
        data['0']['upstair'] = False
        data['0']['downstair'] = False
        data['0']['min_walls'] = 0
        data['0']['min_barrels'] = 0
        data['0']['lights'] = False
        data['0']['items'] = 0
        data['0']['runes'] = 0
        data['0']['mons'] = False
        data['0']['plants'] = 0
        data['0']['rooms'] = 0
        data['0']['keys'] = False
        data['1']['floor'] = True
        data['1']['outer_walls'] = True
        data['1']['upstair'] = False
        data['1']['downstair'] = False
        data['1']['min_walls'] = 0
        data['1']['min_barrels'] = 0
        data['1']['lights'] = False
        data['1']['items'] = 0
        data['1']['runes'] = 0
        data['1']['mons'] = False
        data['1']['plants'] = 0
        data['1']['rooms'] = 0
        data['1']['keys'] = False

        with open(config.SIM_LEVEL_CONFIG, 'w+') as jfile:
            json.dump(data, jfile, indent=4)

        # set the new config file
        config.LEVEL_CONFIG_FILE = config.SIM_LEVEL_CONFIG

        # load the environment
        TestSuite.environment = environment.Environment(
            seed='', display=TestSuite.displayon, timing=False)
        TestSuite.environment.start()
        TestSuite.Game = TestSuite.environment.Game
        TestSuite.LevelManager = TestSuite.Game.LevelManager
        TestSuite.Generator = TestSuite.Game.Generator
        TestSuite.RNG = TestSuite.Game.RNG
        TestSuite.Animator = TestSuite.Game.Animator
        TestSuite.Messenger = TestSuite.Game.Messenger
        TestSuite.MenuManager = TestSuite.Game.MenuManager
        TestSuite.StateMachine = TestSuite.Game.StateMachine
        TestSuite.Display = TestSuite.Game.Display
        TestSuite.Args = [TestSuite.LevelManager,
                          TestSuite.Generator,
                          TestSuite.RNG,
                          TestSuite.Animator,
                          TestSuite.Messenger,
                          TestSuite.MenuManager,
                          TestSuite.StateMachine]

        if not TestSuite.environment.Game.running:
            print('FAILED to start the environment')
            exit()

    @classmethod
    def tearDownClass(cls):
        '''Clean up the environment at the end'''
        TestSuite.environment.end()

    def setUp(self):
        '''Reset the environment before every test'''
        Logger.info('')
        Logger.info('')
        Logger.info(f'EXECUTING: {self._testMethodName}')
        TestSuite.environment.reset(new_seed=True)
        TestSuite.Messenger.add_text(f'{self._testMethodName}')

    def loop(self, action=''):
        '''Runs a single loop of the game, with rendering'''
        if self.displayon:
            TestSuite.environment.render()
            time.sleep(self.turn_delay)
        TestSuite.Game.game_loop(str(action))
        if self.displayon:
            TestSuite.environment.render()
            time.sleep(self.turn_delay)

    def test_place_player_valid(self):
        '''Checks that entities are placed correctly'''
        player = TestSuite.LevelManager.Player
        entitylayer = TestSuite.LevelManager.Levels[0].EntityLayer

        self.assertEqual(player.pos(), [1, 1, 0, 1])
        self.assertIn(player, entitylayer[1][1])
        self.assertEqual(tower.Floor().name, entitylayer[1][1][0].name)
        self.assertEqual(2, len(entitylayer[1][1]))

    def test_place_entity_invalid_wall(self):
        '''Checks that entities cannot be placed in walls'''
        entitylayer = TestSuite.LevelManager.Levels[0].EntityLayer

        wll = wall.Sandstone()
        TestSuite.LevelManager.add_to_level(wll, (0,0), 0)
        self.assertTrue(TestSuite.environment.Game.running)
        self.assertNotIn(wll, entitylayer[0][0])
        self.assertEqual(1, len(TestSuite.LevelManager.Levels[0].EntityLayer[0][0]))

    def test_place_entity_invalid_level(self):
        '''Checks that entities cannot be placed in levels that don't exist'''
        entitylayer = TestSuite.LevelManager.Levels[0].EntityLayer

        wll = wall.Sandstone()
        self.assertEqual(2, len(TestSuite.LevelManager.Levels))
        TestSuite.LevelManager.add_to_level(wll, (0,0), 5)
        self.assertEqual(2, len(TestSuite.LevelManager.Levels))
        self.assertTrue(TestSuite.environment.Game.running)
        self.assertNotIn(wll, entitylayer[0][0])
        self.assertEqual(1, len(TestSuite.LevelManager.Levels[0].EntityLayer[0][0]))

    def test_move_valid(self):
        '''Checks that the player can move correctly'''
        player = TestSuite.LevelManager.Player
        entitylayer = TestSuite.LevelManager.Levels[0].EntityLayer

        for _ in range(4):
            self.loop('6')
        self.assertEqual(player.pos(), [1, 5, 0, 1])
        self.assertIn(player, entitylayer[1][5])

    def test_move_invalid(self):
        '''Checks that the player cannot move into a wall'''
        player = TestSuite.LevelManager.Player
        entitylayer = TestSuite.LevelManager.Levels[0].EntityLayer

        self.loop('4')
        self.assertEqual(player.pos(), [1, 1, 0, 1])
        self.assertIn(player, entitylayer[1][1])

    def test_push_barrel_valid(self):
        '''Checks that the player can move a barrel'''
        player = TestSuite.LevelManager.Player
        entitylayer = TestSuite.LevelManager.Levels[0].EntityLayer

        barrel = tower.Barrel()
        TestSuite.LevelManager.add_to_level(barrel, (1,2), 0)
        for _ in range(4):
            self.loop('6')
        self.assertEqual(player.pos(), [1, 5, 0, 1])
        self.assertIn(player, entitylayer[1][5])
        self.assertEqual(2, len(entitylayer[1][5]))
        self.assertEqual(barrel.pos(), [1, 6, 0, 1])
        self.assertIn(barrel, entitylayer[1][6])
        self.assertEqual(2, len(entitylayer[1][6]))

    def test_push_barrel_invalid(self):
        '''Checks that the player cannot move the barrel into a wall'''
        player = TestSuite.LevelManager.Player
        entitylayer = TestSuite.LevelManager.Levels[0].EntityLayer
        
        self.loop('6')
        barrel = tower.Barrel()
        TestSuite.LevelManager.add_to_level(barrel, (1,1), 0)
        self.loop('4')
        self.assertTrue(TestSuite.environment.Game.running)
        self.assertEqual(player.pos(), [1, 2, 0, 1])
        self.assertIn(player, entitylayer[1][2])
        self.assertEqual(2, len(entitylayer[1][2]))
        self.assertEqual(barrel.pos(), [1, 1, 0, 1])
        self.assertIn(barrel, entitylayer[1][1])
        self.assertEqual(2, len(entitylayer[1][1]))

    def test_throw_valid(self):
        '''Checks that the player can throw an object'''
        player = TestSuite.LevelManager.Player
        entitylayer = TestSuite.LevelManager.Levels[0].EntityLayer

        dart = weapon.Dart()
        dart.on_init(*TestSuite.Args)
        player.Inventory.equip(dart)
        self.loop('6')
        self.loop('t4')
        self.assertEqual(dart.pos(), [1, 1, 0, 1])
        self.assertIn(dart, entitylayer[1][1])
        self.assertEqual(2, len(entitylayer[1][1]))

    def test_throw_invalid(self):
        '''Checks that the player cannot throw an object if not equipped'''
        entitylayer = TestSuite.LevelManager.Levels[0].EntityLayer

        dart = weapon.Dart()
        dart.on_init(*TestSuite.Args)

        self.loop('6')
        self.loop('t4')
        self.assertNotEqual(dart.pos(), [1, 1, 0, 1])
        self.assertNotIn(dart, entitylayer[1][1])
        self.assertEqual(1, len(entitylayer[1][1]))

    def test_light_layer(self):
        '''Checks that the lights add to the light layer'''
        lightlayer = TestSuite.LevelManager.Levels[0].LightLayer

        light = tower.Light()
        TestSuite.LevelManager.add_to_level(light, (3,3), 0)
        self.loop('.')
        pts = utility.get_one_layer_pts((3,3), len(lightlayer), len(lightlayer[0]))
        for pt in pts:
            self.assertTrue(lightlayer[pt[0]][pt[1]])

    def test_light_off(self):
        '''Checks that the lights can be turned off'''
        lightlayer = TestSuite.LevelManager.Levels[0].LightLayer

        light = tower.Light()
        TestSuite.LevelManager.add_to_level(light, (3,3), 0)
        self.loop('3')
        self.loop('3')
        pts = utility.get_one_layer_pts((3,3), len(lightlayer), len(lightlayer[0]))
        for pt in pts:
            self.assertFalse(lightlayer[pt[0]][pt[1]])

    def test_barrel_break(self):
        '''Checks that a barrel can be broken'''
        player = TestSuite.LevelManager.Player
        entitylayer = TestSuite.LevelManager.Levels[0].EntityLayer

        player.Combat.base_melee_accuracy = 100
        barrel = tower.Barrel()
        TestSuite.LevelManager.add_to_level(barrel, (1,2), 0)
        self.loop('F6')
        self.assertEqual(item.Wood().name, entitylayer[1][2][1].name)

    def test_fov_barrel_memory(self):
        '''Checks that barrels can be remembered'''
        player = TestSuite.LevelManager.Player
        lightlayer = TestSuite.LevelManager.Levels[0].LightLayer

        player.Brain.sightrange = 2
        player.Brain.fovmemory = brain.FOVMemory.OBJECTS_BARRELS
        row = 1
        col = 4
        r,c = TestSuite.Display.level_to_screen_pos(row, col)
        TestSuite.LevelManager.add_to_level(tower.Barrel(), (row,col), 0) 
        self.loop('.')
        self.assertEqual(TestSuite.Display.unknownglyph,
                         TestSuite.Display.screenbuffer[r][c])
        for _ in range(2):
            self.loop('6')
        for _ in range(2):
            self.loop('4')
        self.assertEqual('0', TestSuite.Display.screenbuffer[r][c])

    def test_fov_hidden_object(self):
        '''Checks that the FOV will not reveal hidden objects'''
        player = TestSuite.LevelManager.Player
        lightlayer = TestSuite.LevelManager.Levels[0].LightLayer

        player.Brain.sightrange = 2
        row = 1
        col = 4
        TestSuite.LevelManager.add_to_level(weapon.Dart(), (row,col), 0)
        TestSuite.LevelManager.add_to_level(tower.Barrel(), (row,col), 0)
        self.loop('.')
        for _ in range(2):
            self.loop('6')
        for _ in range(2):
            self.loop('4')
        r,c = TestSuite.Display.level_to_screen_pos(row, col)
        self.assertEqual(TestSuite.Display.unknownglyph,
                         TestSuite.Display.screenbuffer[r][c])

    def test_fov_blind_barrel(self):
        '''Checks that barrels will be hidden when blinded'''
        player = TestSuite.LevelManager.Player
        lightlayer = TestSuite.LevelManager.Levels[0].LightLayer

        row = 1
        col = 4
        r,c = TestSuite.Display.level_to_screen_pos(row, col)
        TestSuite.LevelManager.add_to_level(tower.Barrel(), (row,col), 0)
        self.loop('.')
        self.assertEqual('0', TestSuite.Display.screenbuffer[r][c])
        player.apply_status(entity.StatusEffect.BLIND)
        self.loop('.')
        self.assertEqual(' ', TestSuite.Display.screenbuffer[r][c])

    def test_fov_blind_object_memory(self):
        '''Checks that objects will be remembered when blinded'''
        player = TestSuite.LevelManager.Player
        lightlayer = TestSuite.LevelManager.Levels[0].LightLayer

        row = 1
        col = 4
        r,c = TestSuite.Display.level_to_screen_pos(row, col)
        TestSuite.LevelManager.add_to_level(weapon.Dart(), (row,col), 0)
        self.loop('.')
        self.assertEqual(')', TestSuite.Display.screenbuffer[r][c])
        player.apply_status(entity.StatusEffect.BLIND)
        self.loop('.')
        self.assertEqual(')', TestSuite.Display.screenbuffer[r][c])

    def test_above_level_message(self):
        '''Checks that a message created above the current level is not added to the message queue'''
        player = TestSuite.LevelManager.Player

        row = 1
        col = 1
        mon = monster.Jelly()
        TestSuite.LevelManager.add_to_level(mon, (row,col), 1)
        self.loop('6')
        self.assertEqual(len(TestSuite.Messenger.MsgQueue), 0)
        mon.death()
        self.assertEqual(len(TestSuite.Messenger.MsgQueue), 0)
        self.loop('6')
        self.assertEqual(len(TestSuite.Messenger.MsgQueue), 0)

    def test_inside_fov_message(self):
        '''Checks message is published for inside FOV messages'''
        player = TestSuite.environment.Game.LevelManager.Player

        seen = 'The Jelly explodes!'
        mon = monster.Jelly()
        TestSuite.LevelManager.add_to_level(mon, (4,7), 0)
        self.loop('6')
        mon.death()
        self.assertEqual(len(TestSuite.Messenger.MsgQueue), 1)
        self.loop('6')
        self.assertEqual(TestSuite.MenuManager.MessageMenu.msg, seen)
        self.assertEqual(len(TestSuite.Messenger.MsgQueue), 0)

    def test_outside_fov_message(self):
        '''Checks alternate message is published for outside FOV messages'''
        player = TestSuite.LevelManager.Player

        unseen = 'You hear a burst!'
        mon = monster.Jelly()
        TestSuite.LevelManager.add_to_level(mon, (4,7), 0)
        TestSuite.LevelManager.add_to_level(wall.Sandstone(), (1,3), 0)
        TestSuite.LevelManager.add_to_level(wall.Sandstone(), (2,3), 0)
        TestSuite.LevelManager.add_to_level(wall.Sandstone(), (3,3), 0)
        TestSuite.LevelManager.add_to_level(wall.Sandstone(), (4,3), 0)
        TestSuite.LevelManager.add_to_level(wall.Sandstone(), (4,2), 0)
        TestSuite.LevelManager.add_to_level(wall.Sandstone(), (4,1), 0)
        self.loop('6')
        mon.death()
        self.assertEqual(len(TestSuite.Messenger.MsgQueue), 1)
        self.loop('6')
        self.assertEqual(TestSuite.MenuManager.MessageMenu.msg, unseen)
        self.assertEqual(len(TestSuite.Messenger.MsgQueue), 0)

    def test_blind_message(self):
        '''Checks alternate is published while blind'''
        player = TestSuite.environment.Game.LevelManager.Player

        unseen = 'You hear a burst!'
        mon = monster.Jelly()
        TestSuite.LevelManager.add_to_level(mon, (4,7), 0)
        player.apply_status(entity.StatusEffect.BLIND)
        self.loop('6')
        mon.death()
        self.assertEqual(len(TestSuite.Messenger.MsgQueue), 1)
        self.loop('6')
        self.assertEqual(TestSuite.MenuManager.MessageMenu.msg, unseen)
        self.assertEqual(len(TestSuite.Messenger.MsgQueue), 0)

    def test_animation_valid(self):
        '''Checks that animations are produced correctly'''
        player = TestSuite.environment.Game.LevelManager.Player

        origin = [4,7]
        mon = monster.Jelly()
        TestSuite.LevelManager.add_to_level(mon, origin, 0)
        self.loop('6')
        mon.death()
        lframes, lcolors, tdelays = TestSuite.Display.get_animation_frames(
                TestSuite.Animator,
                TestSuite.LevelManager.currentz,
                player.Brain.fovpoints
        )
        pos = TestSuite.Display.level_to_screen_pos(*origin)
        frame = lframes[1]
        explosion = [
            row[pos[1]-1:pos[1]+2] for row in frame[pos[0]-1:pos[0]+2]
        ]
        real_explosion = [
            ['/', '-', '\\'],
            ['|', ' ', '|'],
            ['\\','-', '/']
        ]
        self.loop('4')
        self.assertEqual(real_explosion, explosion)

    def test_animation_above_level(self):
        '''Checks that outside current level animations are rejected'''
        player = TestSuite.environment.Game.LevelManager.Player

        origin = [4,7]
        mon = monster.Jelly()
        TestSuite.LevelManager.add_to_level(mon, origin, 1)
        self.loop('6')
        mon.death()
        lframes, lcolors, tdelays = TestSuite.Display.get_animation_frames(
                TestSuite.Animator,
                TestSuite.LevelManager.currentz,
                player.Brain.fovpoints
        )
        pos = TestSuite.Display.level_to_screen_pos(*origin)
        self.loop('4')
        self.assertEqual([], lframes)

    def test_animation_fov(self):
        '''Checks that animations only get displayed inside FOV'''
        player = TestSuite.environment.Game.LevelManager.Player

        player.Brain.sightrange = 3
        origin = [3,4]
        mon = monster.Jelly()
        TestSuite.LevelManager.add_to_level(mon, origin, 0)
        self.loop('4')
        mon.death()
        lframes, lcolors, tdelays = TestSuite.Display.get_animation_frames(
                TestSuite.Animator,
                TestSuite.LevelManager.currentz,
                player.Brain.fovpoints
        )
        pos = TestSuite.Display.level_to_screen_pos(*origin)
        frame = lframes[1]
        explosion = [
            row[pos[1]-1:pos[1]+2] for row in frame[pos[0]-1:pos[0]+2]
        ]
        real_explosion = [
            ['/', ' ', ' '],
            ['|', ' ', ' '],
            [' ',' ', ' ']
        ]
        self.loop('4')
        self.assertEqual(real_explosion, explosion)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('-d', '--display', action='store_true',
                        help='Turns the display on\n'\
                                'Display is off by default')
    args,unknown = parser.parse_known_args()
    TestSuite.displayon = args.display
    # reset args to not interfere with unittest args
    sys.argv = [sys.argv[0]] + unknown
    unittest.main()

