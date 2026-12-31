import entity
import inventory
import layer
import color
import component
import typeid

class Cudgel(entity.Entity):
    chest_value = 3
    def __init__(self):
        super().__init__(typeid=typeid.TID.CUDGEL,
                         name='Long Sword',
                         glyph='/',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.SMALL,
                         fg=color.COLOR.YELLOW)
        self.ItemTraits = inventory.ItemTraits(itemtype=inventory.ItemType.HAND,
                                               melee_damage=2,
                                               melee_you_action='beat',
                                               melee_it_action='beats')

class LongSword(entity.Entity):
    chest_value = 5
    def __init__(self):
        super().__init__(typeid=typeid.TID.LONGSWORD,
                         name='Long Sword',
                         glyph='/',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.SMALL,
                         fg=color.COLOR.WHITE)
        self.ItemTraits = inventory.ItemTraits(itemtype=inventory.ItemType.HAND2,
                                               radius=inventory.AttackRadius.CONE,
                                               melee_damage=2,
                                               melee_you_action='slash',
                                               melee_it_action='slashes')

class ShortSword(entity.Entity):
    chest_value = 3
    def __init__(self):
        super().__init__(typeid=typeid.TID.SHORTSWORD,
                         name='Short Sword',
                         glyph='/',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.SMALL,
                         fg=color.COLOR.GREY)
        self.ItemTraits = inventory.ItemTraits(itemtype=inventory.ItemType.HAND,
                                               melee_damage=3,
                                               melee_you_action='slash',
                                               melee_it_action='slashes')

class Arrow(entity.Entity):
    chest_value = 1
    def __init__(self):
        super().__init__(typeid=typeid.TID.ARROW,
                         name='Arrow',
                         glyph=')',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.VERY_SMALL,
                         fg=color.COLOR.CYAN)
        self.ItemTraits = inventory.ItemTraits(itemtype=inventory.ItemType.QUIVER)
        self.Group = component.Group(
                parent = self,
                unstack_name = 'Arrow',
                unstack_glyph = ')',
                stack_name = 'Arrow Stack',
                stack_glyph = '≡',
            )

class Dart(entity.Entity):
    chest_value = 1
    def __init__(self):
        super().__init__(typeid=typeid.TID.DART,
                         name='Dart',
                         glyph=')',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.VERY_SMALL,
                         fg=color.COLOR.RED)
        self.ItemTraits = inventory.ItemTraits(itemtype=inventory.ItemType.QUIVER)
        self.Group = component.Group(parent=self,
                                     unstack_name=self.name,
                                     unstack_glyph=self.glyph,
                                     stack_name=self.name + ' Stack',
                                     stack_glyph='≡')

class Staff(entity.Entity):
    chest_value = 3
    def __init__(self):
        super().__init__(typeid=typeid.TID.STAFF,
                         name='Staff',
                         glyph='/',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.SMALL,
                         fg=color.COLOR.BLUE)
        self.ItemTraits = inventory.ItemTraits(itemtype=inventory.ItemType.HAND,
                                               melee_damage=2,
                                               melee_you_action='whack',
                                               melee_it_action='whacks')

class BlowPipe(entity.Entity):
    chest_value = 2
    def __init__(self):
        super().__init__(typeid=typeid.TID.BLOWPIPE,
                         name='BlowPipe',
                         glyph='|',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.SMALL,
                         fg=color.COLOR.RED)
        self.ItemTraits = inventory.ItemTraits(itemtype=inventory.ItemType.HAND,
                                               fire_accuracy=20,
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
        self.ItemTraits = inventory.ItemTraits(itemtype=inventory.ItemType.HAND,
                                               fire_accuracy=20,
                                               fire_bonus_items=[typeid.TID.ARROW],
                                               fire_you_action='fire',
                                               fire_it_action='fires')

