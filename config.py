### CONFIGURATION FILES
LEVEL_CONFIG_FILE = 'levels.json'
'''Contains the json for setting up the levels'''

### SETTINGS
THROWING_BREAKS = True
'''Projectiles may break on impact'''
ENABLE_WIN = True
'''Check for a win, off for testing'''

### ANIMATIONS
THROW_ANIM_DELAY = 0.01
'''Delay travel time in throwing animation'''
CHARGE_FRAME_DELAY = 0.01
'''Delay between frames when running'''
EXPLOSION_ANIM_DELAY = 0.05
'''Jelly explosion animation'''
DEFAULT_ANIM_DELAY = 1
'''Default animation delay'''
POISON_ANIM_DELAY = 0.1
'''Poison tick animation'''
DROP_ANIM_DELAY = 0.2
'''Key drop animation'''
DASH_ANIM_DELAY = 0.2
'''Dash rune animation'''
ANGER_ANIM_DELAY = 0.3
'''New aggressor animation'''
FIRE_ANIM_DELAY = 0.1
'''Fire animation'''

### LEVEL
LEVELORIGIN = (2,2)
'''Where the levels are displayed on the screen'''
LEVELROWS = 14
'''Amount of rows in the level grid'''
LEVELCOLS = 34
'''Amount of columns in the level grid'''
MAX_RETRIES = 1000
'''Amount of retries during generation for randomness'''
LEVELMAX_ENTITIES = 10
'''Maximum entities on a square'''
PRE_LOOPS = 1
'''Amount of game loops to run before starting the game'''
LEVEL_REGEN_TURNS = 30

## PLAYER
PLAYERPOS = [1,1]
'''Starting player position'''
PLAYERZ = 0
'''Starting player z index'''
PLAYERFOV = 20
'''Player FOV range'''
PLAYERHEALTH = 100
'''Player health amount'''

MONS_IDLE = [0,4]
'''Likeliness of brain transition'''

FROZEN_TURNS = 10
BLIND_TURNS = 18
POISON_TURNS = 4

## NEWT
NEWT_HEALTH = 5
NEWT_SIGHTRANGE = 6
NEWT_XP = 1

## JELLY
JELLY_HEALTH = 1
JELLY_SPLASHDMG = 5
JELLY_XP = 1

## GOBLIN
GOBLIN_HEALTH = 4
GOBLIN_SIGHTRANGE = 6
GOBLIN_XP = 1

## GOBLIN LEADER
GOBLINLEADER_HEALTH = 6
GOBLINLEADER_SIGHTRANGE = 6
GOBLINLEADER_XP = 2

## RAVEN
RAVEN_HEALTH = 3
RAVEN_SIGHTRANGE = 8
RAVEN_XP = 1

## LYNX
LYNX_HEALTH = 7
LYNX_SIGHTRANGE = 7
LYNX_XP = 2

## SNAIL
SNAIL_HEALTH = 20
SNAIL_SIGHTRANGE = 4
SNAIL_XP = 5

## ELF
ELF_HEALTH = 6
ELF_SIGHTRANGE = 7
ELF_XP = 3

## WIZARD
WIZARD_HEALTH = 10
WIZARD_SIGHTRANGE = 10
WIZARD_XP = 10

### MENUS
STATUSMENU_ORIGIN = (20,1)
STATUSMENU_SZ = [1,25]
MESSAGEMENU_ORIGIN = (0,0)
MESSAGEMENU_SZ = [1,60]
HEALTHMENU_ORIGIN = (18,1)
HEALTHMENU_BAR = 15
DEPTHMENU_ORIGIN = (19,1)
DEPTHMENU_SZ = [1,20]
INVENTORYMENU_ORIGIN = (2, 43)
INVENTORYMENU_SZ = [20,30]
INTERACTMENU_ORIGIN = (5, 5)
INTERACTMENU_SZ = [3,20]
COMBATMENU_ORIGIN = (21,1)
COMBATMENU_SZ = [5,30]
SPELLMENU_ORIGIN = (2, 43)
SPELLMENU_SZ = [20,30]

### ENGINE
CURSOR_HIGHLIGHT = 2

### SIMULATORS
SIM_LEVEL_CONFIG = '.tmp/levels.json'

### MISC
ABILITY_GLYPH = '!'
