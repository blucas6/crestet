import entity
import inventory
import animation
import config
import ability
import brain
import component
import typeid
import layer
import color
import item

class Fountain(entity.Entity):
    def __init__(self):
        super().__init__(typeid=typeid.TID.ANTLER,
                         name='Fountain',
                         glyph='{',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.MEDIUM,
                         fg=color.COLOR.BLUE)
    def on_top(self, entity):
        if entity.layer < layer.Layer.BARREL_LAYER:
            self.LevelManager.permanently_remove_entity(entity)
            self.Messenger.add_object_sunk_message(self.z, entity)
        else:
            self.Messenger.add_wet_message(self.z, entity)

class Antler(entity.Entity):
    def __init__(self):
        super().__init__(typeid=typeid.TID.ANTLER,
                         name='Antler',
                         glyph='}',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.MEDIUM,
                         fg=color.COLOR.WHITE)
        self.ItemTraits = inventory.ItemTraits(itemtype=inventory.ItemType.HAND,
                                               melee_damage=3,
                                               throw_damage=1)

class Buck(entity.Entity):
    difficulty = 5
    def __init__(self):
        super().__init__(typeid=typeid.TID.BUCK,
                         name='Buck',
                         glyph='D',
                         layer=layer.Layer.MONSTER_LAYER,
                         size=entity.Size.MEDIUM,
                         fg=color.COLOR.YELLOW)
        self.Health = component.Health(health=10)
        self.eyes = 13
        self.xp = 5
        self.Brain = brain.BuckBrain(sightrange=self.eyes,
                                     blockinglayer=layer.Layer.MONSTER_LAYER)
        self.speed = entity.Speed.SLOW
        self.Combat = component.Combat()
        self.Inventory = inventory.Inventory(hands=0)
        self.Body = component.Body(item.Corpse(),
                                   self.fg,
                                   self.name,
                                   Antler(),
                                   50)

    def on_init(self, levelmanager, generator, rng, animator, messenger, menumanager, statemachine):
        args = [levelmanager, generator, rng, animator, messenger, menumanager, statemachine]
        super().on_init(*args)
        headbutt = ability.HeadButt()
        headbutt.on_init(*args)
        self.Inventory.equip(headbutt)
    
    def on_damage(self, aggressor, damage):
        super().on_damage(aggressor, damage)
        self.new_aggressor(aggressor)
    
    def new_aggressor(self, aggressor):
        currlevel = self.LevelManager.Levels[self.z]
        if self.Brain.new_aggressor(aggressor,
                                    currlevel,
                                    [self.row,self.col],
                                    self.status):
            self.Messenger.add_aggressor_message(currlevel.z, self, aggressor)
            frames = []
            frames.append([['!']])
            delays = []
            delays.append(config.ANGER_ANIM_DELAY)
            origin = self.pos()
            anim = animation.Animation(pos=origin,
                                       frames=frames,
                                       delays=delays,
                                       fg=color.COLOR.RED)
            self.Animator.queueUp(self.LevelManager, anim)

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
        self.eyes = 5
        self.xp = 1
        self.Brain = brain.PacifistBrain(sightrange=self.eyes,
                                     blockinglayer=layer.Layer.MONSTER_LAYER)
        self.speed = entity.Speed.MEDIUM
        self.Combat = component.Combat()
        self.Inventory = inventory.Inventory(hands=0)
        self.Body = component.Body(item.Corpse(),
                                   self.fg,
                                   self.name)

    def on_damage(self, aggressor, damage):
        super().on_damage(aggressor, damage)
        for row in self.LevelManager.Levels[self.z].EntityLayer:
            for entitylist in row:
                for ent in entitylist:
                    if ent.typeid == typeid.TID.BUCK:
                        ent.new_aggressor(aggressor)

