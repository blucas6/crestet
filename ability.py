import entity
import inventory
import layer
import config
import color
import component
import utility
import typeid

class OccupyHand(entity.Entity):
    def __init__(self):
        super().__init__(typeid=typeid.TID.OCCUPY,
                         name='Occupy Hand',
                         glyph=config.ABILITY_GLYPH,
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.VERY_SMALL,
                         fg=color.COLOR.PINK)

class HeadButt(entity.Entity):
    def __init__(self):
        super().__init__(typeid=typeid.TID.HEADBUTT,
                         name='HeadButt',
                         glyph=config.ABILITY_GLYPH,
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.VERY_SMALL,
                         fg=color.COLOR.PINK)
        self.ItemTraits = inventory.ItemTraits(itemtype=inventory.ItemType.ABILITY,
                                               melee_damage=4,
                                               melee_you_action='head butt',
                                               melee_it_action='head butts')
    
class Lick(entity.Entity):
    def __init__(self):
        super().__init__(typeid=typeid.TID.LICK,
                         name='Lick',
                         glyph=config.ABILITY_GLYPH,
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.VERY_SMALL,
                         fg=color.COLOR.PINK)
        self.ItemTraits = inventory.ItemTraits(itemtype=inventory.ItemType.ABILITY,
                                               melee_damage=1,
                                               melee_you_action='lick',
                                               melee_it_action='licks')

    def on_apply(self, cmd, parent, row, col, z):
        entitylayer = self.LevelManager.Levels[z].EntityLayer
        for ent in entitylayer[row][col]:
            ent.apply_status(entity.StatusEffect.POISON)

class Pounce(entity.Entity):
    def __init__(self):
        super().__init__(typeid=typeid.TID.POUNCE,
                         name='Pounce',
                         glyph=config.ABILITY_GLYPH,
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.VERY_SMALL,
                         fg=color.COLOR.PINK)
        self.ItemTraits = inventory.ItemTraits(itemtype=inventory.ItemType.ABILITY,
                                               melee_damage=4,
                                               melee_you_action='pounce on',
                                               melee_it_action='pounces on')
class Claw(entity.Entity):
    def __init__(self):
        super().__init__(typeid=typeid.TID.CLAW,
                         name='Claw',
                         glyph=config.ABILITY_GLYPH,
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.VERY_SMALL,
                         fg=color.COLOR.PINK)
        self.ItemTraits = inventory.ItemTraits(itemtype=inventory.ItemType.ABILITY,
                                               melee_damage=1,
                                               melee_you_action='claw',
                                               melee_it_action='claws')

class Bite(entity.Entity):
    def __init__(self):
        super().__init__(typeid=typeid.TID.BITE,
                         name='Bite',
                         glyph=config.ABILITY_GLYPH,
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.VERY_SMALL,
                         fg=color.COLOR.PINK)
        self.ItemTraits = inventory.ItemTraits(itemtype=inventory.ItemType.ABILITY,
                                               melee_damage=2,
                                               melee_you_action='bite',
                                               melee_it_action='bites')

class Fist(entity.Entity):
    def __init__(self):
        super().__init__(typeid=typeid.TID.FIST,
                         name='Fist',
                         glyph=config.ABILITY_GLYPH,
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.VERY_SMALL,
                         fg=color.COLOR.PINK)
        self.ItemTraits = inventory.ItemTraits(itemtype=inventory.ItemType.ABILITY,
                                               melee_damage=2,
                                               melee_you_action='punch',
                                               melee_it_action='punches')

class Peck(entity.Entity):
    def __init__(self):
        super().__init__(typeid=typeid.TID.PECK,
                         name='Peck',
                         glyph=config.ABILITY_GLYPH,
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.VERY_SMALL,
                         fg=color.COLOR.PINK)
        self.ItemTraits = inventory.ItemTraits(itemtype=inventory.ItemType.ABILITY,
                                               melee_damage=2,
                                               melee_you_action='peck',
                                               melee_it_action='pecks')

    def on_apply(self, cmd, parent, row, col, z):
        '''Abilities get applied on damage'''
        entitylayer = self.LevelManager.Levels[z].EntityLayer
        for ent in entitylayer[row][col]:
            ent.apply_status(entity.StatusEffect.BLIND)

