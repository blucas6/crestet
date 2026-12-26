import entity
import ability
import brain
import component
import typeid
import layer
import color
import item

class Deer(entity.Entity):
    difficulty = 2
    def __init__(self):
        super().__init__(typeid=typeid.TID.DEER,
                         name='Deer',
                         glyph='d',
                         layer=layer.Layer.MONSTER_LAYER,
                         size=entity.Size.MEDIUM,
                         fg=color.COLOR.YELLOW)
        self.Health = component.Health(health=3)
        self.eyes = 7
        self.xp = 1
        self.Brain = brain.PascifistBrain(sightrange=self.eyes,
                                     blockinglayer=layer.Layer.MONSTER_LAYER)
        self.speed = entity.Speed.MEDIUM
        self.Combat = component.Combat()
        self.Inventory = component.Inventory()
        self.Body = component.Body(item.Corpse(),
                                   self.fg,
                                   self.name)

    def on_init(self, levelmanager, generator, rng, animator, messenger, menumanager, statemachine):
        args = [levelmanager, generator, rng, animator, messenger, menumanager, statemachine]
        super().on_init(*args)
        bite = ability.Bite()
        bite.on_init(*args)
        self.Inventory.equip(bite)
