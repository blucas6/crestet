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
    '''Plant stages'''
    def __init__(self, name, glyph, nutrient_level, chance, fg, edible=None):
        self.name = name
        '''Name of the stage'''
        self.glyph = glyph
        '''Glyph of the stage'''
        self.nutrient_level = nutrient_level
        '''Nutrient level to get to this stage'''
        self.chance = chance
        '''[1,100] chance of moving to this stage'''
        self.fg = fg
        '''Color for this stage'''
        self.Edible = edible
        '''Edible component or None'''

    def __repr__(self):
        return f"PlantStage - stage:{self.name} N:{self.nutrient_level}"

class Plant(entity.Entity):
    '''Plant base class'''
    def __init__(self, typeid, plantstages):
        super().__init__(typeid=typeid,
                         name='Plant',
                         glyph='.',
                         layer=layer.Layer.PLANT_LAYER,
                         size=entity.Size.SMALL,
                         fg=color.COLOR.GREEN)
        self.PlantStages = plantstages 
        '''List of plant stages'''
        self.CurrentPlant = 0
        '''Current plant stage index'''
        self.nutrients = 0
        '''Current nutrients'''

    def on_init(self, levelmanager, generator, rng, animator, messenger, menumanager, statemachine):
        super().on_init(levelmanager, generator, rng, animator, messenger, menumanager, statemachine)

        # change it to the first stage
        self.change_to(0)
        # add random amount of nutrients
        start_nutrients = self.RNG.randint(1,100)
        for _ in range(start_nutrients):
            self.advance()

    def on_top(self, *_):
        Logger.info(f'Plant ON TOP HOOK {self} {self.PlantStages[self.CurrentPlant]}')
        # change back to base stage
        if self.CurrentPlant > 0:
            self.nutrients = 0
            self.change_to(0)
            self.CurrentPlant = 0

    def update_state(self):
        self.advance()

    def change_to(self, current_plant):
        '''Change plant to a different stage'''
        plantstage = self.PlantStages[current_plant]
        self.name = plantstage.name
        self.glyph = plantstage.glyph
        self.fg = plantstage.fg
        self.Edible = plantstage.Edible

    def advance(self):
        '''Add nutrients to the plant'''
        self.nutrients += 1

        # change back to base stage
        if self.nutrients > 100:
            self.nutrients = 0
            self.change_to(0)
            self.CurrentPlant = 0
        else:
            new_stage = 0
            # get the new stage
            for idx,pstage in enumerate(self.PlantStages):
                if self.nutrients >= pstage.nutrient_level:
                    new_stage = idx
            chance = self.PlantStages[new_stage].chance
            if new_stage != self.CurrentPlant:
                # roll for advancing to next stage
                if chance == 100 or self.RNG.randint(1,100) <= chance:
                    self.change_to(new_stage)
                    self.CurrentPlant = new_stage
                # didn't advance
                else:
                    self.nutrients -= 1

