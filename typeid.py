from enum import IntEnum, unique

@unique
class TID(IntEnum):
    NOTHING         = 0
    PLAYER          = 1

    UNKNOWN         = 2
    UNKNOWNSTRUCT   = 3

    SANDSTONE       = 11
    LIMESTONE       = 12
    QUARRYSTONE     = 13
    RUBBLE          = 14

    BARREL          = 21
    FLOOR           = 22
    STAIRUP         = 23
    STAIRDOWN       = 24
    LIGHT           = 25
    STONEFLOOR      = 26
    DOOR            = 27
    BED             = 28
    DRESSER         = 29
    KEY             = 30
    BOOKCASE        = 31
    DESK            = 32
    FOUNTAIN        = 33

    PLANT           = 41
    MULBERRIES      = 42
    PEAR            = 43
    POTMARIGOLD     = 44
    SNOWDROP        = 45
    PRIMROSE        = 46

    ARROW           = 52
    WOOD            = 53
    SHORTSWORD      = 54
    DART            = 55
    GAMBESON        = 56
    SNAIL_SHELL     = 57
    PRECIOUS_STONE  = 58
    CORPSE          = 59
    BLOWPIPE        = 60
    BRIGANDINE      = 61
    CHAINMAIL       = 62
    BOW             = 63
    STAFF           = 64
    ANTLER          = 65
    LONGSWORD       = 66
    WINGEDSANDALS   = 67
    CUDGEL          = 68

    RAVEN           = 101
    GOBLIN          = 102
    NEWT            = 103
    JELLY           = 104
    HUMAN           = 105
    LYNX            = 106
    SNAIL           = 107
    GOBLINLEADER    = 108
    ELF             = 109
    WIZARD          = 110
    DEER            = 111
    BUCK            = 112
    FORESTORC       = 113
    ORCSHAMAN       = 114
    HILLORC         = 115

    EMBER           = 501
    SNOW            = 502
    DASH            = 503
    MAGIC           = 504

    BITE            = 801
    FIST            = 802
    PECK            = 803
    CLAW            = 804
    LICK            = 805
    HEADBUTT        = 806
    POUNCE          = 807
    OCCUPY          = 808
