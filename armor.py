import entity
import inventory
import layer
import color
import component
import typeid

class WingedSandals(entity.Entity):
    chest_value = 4
    def __init__(self):
        super().__init__(typeid=typeid.TID.WINGEDSANDALS,
                         name='Winged Sandals',
                         glyph=']',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.SMALL,
                         fg=color.COLOR.PINK)
        self.ItemTraits = inventory.ItemTraits(itemtype=inventory.ItemType.FEET,
                                               evade=10)

class ChainMail(entity.Entity):
    chest_value = 3
    def __init__(self):
        super().__init__(typeid=typeid.TID.CHAINMAIL,
                         name='Chain Mail',
                         glyph='[',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.SMALL,
                         fg=color.COLOR.CYAN)
        self.ItemTraits = inventory.ItemTraits(itemtype=inventory.ItemType.BODY,
                                               armor=2,
                                               evade=-8)
class Brigandine(entity.Entity):
    chest_value = 2
    def __init__(self):
        super().__init__(typeid=typeid.TID.BRIGANDINE,
                         name='Brigandine',
                         glyph='[',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.SMALL,
                         fg=color.COLOR.GREY)
        self.ItemTraits = inventory.ItemTraits(itemtype=inventory.ItemType.BODY,
                                               armor=1,
                                               evade=-5)

class Gambeson(entity.Entity):
    chest_value = 2
    def __init__(self):
        super().__init__(typeid=typeid.TID.GAMBESON,
                         name='Gambeson',
                         glyph='[',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.SMALL,
                         fg=color.COLOR.WHITE)
        self.ItemTraits = inventory.ItemTraits(itemtype=inventory.ItemType.BODY,
                                               accuracy=10,
                                               evade=2)

