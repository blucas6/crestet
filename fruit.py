import biosphere
import component
import typeid
import color

class Mulberries(biosphere.Plant):
    def __init__(self):
        super().__init__(typeid=typeid.TID.MULBERRIES,
                         plantstages=[
        biosphere.PlantStage('Sprout', '.', 0, 100, color.COLOR.GREEN),
        biosphere.PlantStage('Growth', '"', 20, 100, color.COLOR.GREEN),
        biosphere.PlantStage('Mulberries', '&', 60, 6, color.COLOR.MAGENTA,
                             edible=component.Edible(self, nutrition=2)),
        biosphere.PlantStage('Ripe Mulberries', '&', 80, 100, color.COLOR.GREY,
                             edible=component.Edible(self, nutrition=1))
                        ])

class Pear(biosphere.Plant):
    def __init__(self):
        super().__init__(typeid=typeid.TID.PEAR,
                         plantstages=[
         biosphere.PlantStage('Sprout', '.', 0, 100, color.COLOR.GREEN),
         biosphere.PlantStage('Growth', '"', 20, 100, color.COLOR.GREEN),
         biosphere.PlantStage('Pear', '&', 60, 2, color.COLOR.GREEN,
                              edible=component.Edible(self, nutrition=5)),
         biosphere.PlantStage('Ripe Pear', '&', 80, 100, color.COLOR.GREY,
                              edible=component.Edible(self, nutrition=1))
                             ])

class PotMarigold(biosphere.Plant):
    def __init__(self):
        super().__init__(typeid=typeid.TID.POTMARIGOLD,
                         plantstages=[
         biosphere.PlantStage('Sprout', '.', 0, 100, color.COLOR.GREEN),
         biosphere.PlantStage('Pot Marigold', '*', 40, 50, color.COLOR.BRIGHT_YELLOW),
                             ])
    
class Snowdrop(biosphere.Plant):
    def __init__(self):
        super().__init__(typeid=typeid.TID.SNOWDROP,
                         plantstages=[
         biosphere.PlantStage('Sprout', '.', 0, 100, color.COLOR.GREEN),
         biosphere.PlantStage('Snowdrop', '*', 40, 50, color.COLOR.BRIGHT_WHITE),
                             ])

class Primrose(biosphere.Plant):
    def __init__(self):
        super().__init__(typeid=typeid.TID.PRIMROSE,
                         plantstages=[
         biosphere.PlantStage('Sprout', '.', 0, 100, color.COLOR.GREEN),
         biosphere.PlantStage('Primrose', '*', 40, 50, color.COLOR.PINK),
                             ])
