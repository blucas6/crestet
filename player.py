import brain
import rune
import inventory
import layer
import ability
import item
import utility
import config
import component
import entity
import logging
import typeid
import color

Logger = logging.getLogger(__name__)

class Player(entity.Entity):
    def __init__(self):
        super().__init__(typeid=typeid.TID.PLAYER,
                         name='Player',
                         glyph='@',
                         layer=layer.Layer.MONSTER_LAYER,
                         size=entity.Size.LARGE,
                         fg=color.COLOR.WHITE)
        self.levelrows = 0
        '''Rows for mental map'''
        self.levelcols = 0
        '''Columns for mental map'''
        self.eyes = config.PLAYERFOV
        '''How far the FOV will check, also enables eye status effects'''
        self.blockinglayer = layer.Layer.MONSTER_LAYER
        '''For FOV, highest level (exclusive) to see through'''
        self.speed = entity.Speed.MEDIUM
        '''Speed component'''
        self.Health = component.Health(health=config.PLAYERHEALTH)
        '''Health component'''
        self.Brain = brain.FOVBrain(self.eyes, self.blockinglayer)
        '''Player brain for game interactions'''
        self.Charge = component.Charge(self.speed)
        '''Player can run'''
        self.Leveling = component.Leveling()
        '''Player can level up'''
        self.Inventory = inventory.Inventory(autopickuplist=['Dart', 'Arrow', 'Rune', 'Key'])
        '''Inventory component'''
        self.Combat = component.Combat()
        self.Body = component.Body(item.Corpse(), self.fg, self.name)

    def on_init(self, levelmanager, generator, rng, animator, messenger, menumanager, statemachine):
        args = [levelmanager, generator, rng, animator, messenger, menumanager, statemachine]
        super().on_init(*args)
        fist = ability.Fist()
        fist.on_init(*args)
        self.Inventory.equip(fist)
        ember = rune.EmberRune()
        ember.on_init(*args)
        self.Inventory.collect(ember)
        for _ in range(7):
            self.Inventory.SpellLibrary.use_rune(rune.EmberRune(), self.RNG)

    def update_mental_map(self, curr_level):
        '''Update the mental map of the player'''
        self.Brain.update_mental_map(curr_level, self.row, self.col, self.status)
        Logger.info(f'update mental map: {self.Inventory}')

    def take_turn(self):
        pass

