import item
import layer
import color
import typeid
import component
import utility
import entity
import logging
import enum

Logger = logging.getLogger(__name__)

class PlantStage:
    def __init__(self, name, glyph, nutrient_level, chance, fg, edible=None):
        self.name = name
        self.glyph = glyph
        self.nutrient_level = nutrient_level
        self.chance = chance
        self.fg = fg
        self.Edible = edible

    def __repr__(self):
        return f"PlantStage - stage:{self.name} N:{self.nutrient_level}"

class Plant(entity.Entity):
    def __init__(self, typeid, plantstages):
        super().__init__(typeid=typeid,
                         name='Plant',
                         glyph='.',
                         layer=layer.Layer.PLANT_LAYER,
                         size=entity.Size.SMALL,
                         fg=color.COLOR.GREEN)
        self.PlantStages = plantstages 
        self.CurrentPlant = 0
        self.nutrients = 0

    def on_init(self, levelmanager, generator, rng, animator, messenger, menumanager, statemachine):
        super().on_init(levelmanager, generator, rng, animator, messenger, menumanager, statemachine)
        '''When a plant is placed on the level'''
        self.change_to(0)
        start_nutrients = self.RNG.randint(1,100)
        for _ in range(start_nutrients):
            self.advance()

    def on_top(self, *_):
        Logger.info(f'Plant ON TOP HOOK {self} {self.PlantStages[self.CurrentPlant]}')
        if self.CurrentPlant > 0:
            self.nutrients = 0
            self.change_to(0)
            self.CurrentPlant = 0

    def update_state(self):
        self.advance()

    def change_to(self, current_plant):
        plantstage = self.PlantStages[current_plant]
        self.name = plantstage.name
        self.glyph = plantstage.glyph
        self.fg = plantstage.fg
        self.Edible = plantstage.Edible

    def advance(self):
        self.nutrients += 1

        if self.nutrients > 100:
            self.nutrients = 0
            self.change_to(0)
            self.CurrentPlant = 0
        else:
            new_stage = 0
            for idx,pstage in enumerate(self.PlantStages):
                if self.nutrients >= pstage.nutrient_level:
                    new_stage = idx
            chance = self.PlantStages[new_stage].chance
            if new_stage != self.CurrentPlant:
                if chance == 100 or self.RNG.randint(1,100) <= chance:
                    self.change_to(new_stage)
                    self.CurrentPlant = new_stage
                else:
                    self.nutrients -= 1

