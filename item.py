import entity
import inventory
import layer
import color
import component
import typeid

class Staff(entity.Entity):
    def __init__(self):
        super().__init__(typeid=typeid.TID.STAFF,
                         name='Staff',
                         glyph='/',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.SMALL,
                         fg=color.COLOR.WHITE)
        self.ItemTraits = component.ItemTraits(itemtype=inventory.ItemType.HAND,
                                               melee_damage=2,
                                               throw_damage=1)

class Corpse(entity.Entity):
    def __init__(self):
        super().__init__(typeid=typeid.TID.CORPSE,
                         name='Corpse',
                         glyph='%',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.MEDIUM,
                         fg=color.COLOR.WHITE)
        self.ItemTraits = component.ItemTraits(itemtype=inventory.ItemType.HAND,
                                               melee_damage=1,
                                               throw_damage=1)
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
        self.ItemTraits = component.ItemTraits(itemtype=inventory.ItemType.QUIVER,
                                               melee_damage=1,
                                               throw_damage=1)

class SnailShell(entity.Entity):
    def __init__(self):
        super().__init__(typeid=typeid.TID.SNAIL_SHELL,
                         name='Snail Shell',
                         glyph='æ',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.SMALL,
                         fg=color.COLOR.GREY)
        self.ItemTraits = component.ItemTraits(itemtype=inventory.ItemType.HAND,
                                               melee_damage=1,
                                               throw_damage=1)

class Arrow(entity.Entity):
    spawn = True
    chest_value = 1
    def __init__(self):
        super().__init__(typeid=typeid.TID.ARROW,
                         name='Arrow',
                         glyph=')',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.VERY_SMALL,
                         fg=color.COLOR.CYAN)
        self.ItemTraits = component.ItemTraits(itemtype=inventory.ItemType.QUIVER,
                                               throw_damage=1)
        self.Group = component.Group(
                parent = self,
                unstack_name = 'Arrow',
                unstack_glyph = ')',
                stack_name = 'Arrow Stack',
                stack_glyph = '≡',
            )


class Fruit(entity.Entity):
    def __init__(self):
        super().__init__(typeid=typeid.TID.FRUIT,
                         name='Fruit',
                         glyph='&',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.VERY_SMALL,
                         fg=color.COLOR.GREEN)
        self.Edible = component.Edible(self, nutrition=5)
        self.ItemTraits = component.ItemTraits(itemtype=inventory.ItemType.HAND,
                                               melee_damage=1,
                                               throw_damage=1)

class Wood(entity.Entity):
    def __init__(self):
        super().__init__(typeid=typeid.TID.WOOD,
                         name='Wood',
                         glyph='#',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.SMALL,
                         fg=color.COLOR.YELLOW)
        self.ItemTraits = component.ItemTraits(itemtype=inventory.ItemType.HAND,
                                               melee_damage=1,
                                               throw_damage=1)
        self.Group = component.Group(parent = self,
                                     unstack_name = 'Wood',
                                     unstack_glyph = '#',
                                     stack_name = 'Wood Stack',
                                     stack_glyph = '#')

class ShortSword(entity.Entity):
    chest_value = 2
    def __init__(self):
        super().__init__(typeid=typeid.TID.SHORT_SWORD,
                         name='Short Sword',
                         glyph='/',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.SMALL,
                         fg=color.COLOR.GREY)
        self.ItemTraits = component.ItemTraits(itemtype=inventory.ItemType.HAND,
                                               melee_damage=2,
                                               throw_damage=1,
                                               melee_you_action='slash',
                                               melee_it_action='slashes')

class Dart(entity.Entity):
    spawn = True
    chest_value = 1
    def __init__(self):
        super().__init__(typeid=typeid.TID.DART,
                         name='Dart',
                         glyph=')',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.VERY_SMALL,
                         fg=color.COLOR.RED)
        self.ItemTraits = component.ItemTraits(itemtype=inventory.ItemType.QUIVER,
                                               throw_damage=1)
        self.Group = component.Group(parent=self,
                                     unstack_name=self.name,
                                     unstack_glyph=self.glyph,
                                     stack_name=self.name + ' Stack',
                                     stack_glyph='≡')

class ChainMail(entity.Entity):
    chest_value = 3
    def __init__(self):
        super().__init__(typeid=typeid.TID.CHAINMAIL,
                         name='Chain Mail',
                         glyph='[',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.SMALL,
                         fg=color.COLOR.CYAN)
        self.ItemTraits = component.ItemTraits(itemtype=inventory.ItemType.BODY,
                                               armor=2)
class Brigandine(entity.Entity):
    chest_value = 2
    def __init__(self):
        super().__init__(typeid=typeid.TID.BRIGANDINE,
                         name='Brigandine',
                         glyph='[',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.SMALL,
                         fg=color.COLOR.GREY)
        self.ItemTraits = component.ItemTraits(itemtype=inventory.ItemType.BODY,
                                               armor=1)

class Gambeson(entity.Entity):
    chest_value = 2
    def __init__(self):
        super().__init__(typeid=typeid.TID.GAMBESON,
                         name='Gambeson',
                         glyph='[',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.SMALL,
                         fg=color.COLOR.WHITE)
        self.ItemTraits = component.ItemTraits(itemtype=inventory.ItemType.BODY,
                                               accuracy=20)

class BlowPipe(entity.Entity):
    chest_value = 2
    def __init__(self):
        super().__init__(typeid=typeid.TID.BLOWPIPE,
                         name='BlowPipe',
                         glyph='|',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.SMALL,
                         fg=color.COLOR.RED)
        self.ItemTraits = component.ItemTraits(itemtype=inventory.ItemType.HAND,
                                               melee_damage=1,
                                               fire_accuracy=40,
                                               fire_bonus_items=[typeid.TID.DART],
                                               fire_you_action='blow',
                                               fire_it_action='blows')

class Bow(entity.Entity):
    chest_value = 2
    def __init__(self):
        super().__init__(typeid=typeid.TID.BOW,
                         name='Bow',
                         glyph='(',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.SMALL,
                         fg=color.COLOR.YELLOW)
        self.ItemTraits = component.ItemTraits(itemtype=inventory.ItemType.HAND,
                                               melee_damage=1,
                                               fire_accuracy=40,
                                               fire_bonus_items=[typeid.TID.ARROW],
                                               fire_you_action='fire',
                                               fire_it_action='fires')

