import entity
import inventory
import layer
import color
import component
import typeid

class Corpse(entity.Entity):
    def __init__(self):
        super().__init__(typeid=typeid.TID.CORPSE,
                         name='Corpse',
                         glyph='%',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.MEDIUM,
                         fg=color.COLOR.WHITE)
        self.ItemTraits = inventory.ItemTraits(itemtype=inventory.ItemType.HAND,
                                               melee_damage=1)
        self.rot_counter = 30
        '''Corpses will rot'''

    def update_state(self):
        '''Destroy corpse after rotted'''
        if self.rot_counter <= 0:
            self.death()
        self.rot_counter -= 1

class PreciousStone(entity.Entity):
    def __init__(self):
        super().__init__(typeid=typeid.TID.PRECIOUS_STONE,
                         name='Precious Stone',
                         glyph='`',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.VERY_SMALL,
                         fg=color.COLOR.GREY)
        self.ItemTraits = inventory.ItemTraits(itemtype=inventory.ItemType.QUIVER)

class SnailShell(entity.Entity):
    def __init__(self):
        super().__init__(typeid=typeid.TID.SNAIL_SHELL,
                         name='Snail Shell',
                         glyph='æ',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.SMALL,
                         fg=color.COLOR.GREY)
        self.ItemTraits = inventory.ItemTraits(itemtype=inventory.ItemType.HAND,
                                               melee_damage=1)

class Wood(entity.Entity):
    def __init__(self):
        super().__init__(typeid=typeid.TID.WOOD,
                         name='Wood',
                         glyph='#',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.SMALL,
                         fg=color.COLOR.YELLOW)
        self.ItemTraits = inventory.ItemTraits(itemtype=inventory.ItemType.HAND,
                                               melee_damage=1)
        self.Group = component.Group(parent = self,
                                     unstack_name = 'Wood',
                                     unstack_glyph = '#',
                                     stack_name = 'Wood Stack',
                                     stack_glyph = '#')

