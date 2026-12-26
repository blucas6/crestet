import biosphere
import typeid
import color

class Mulberries(biosphere.Plant):
    def __init__(self):
        super().__init__(fruit_name='Mulberries',
                         typeid=typeid.TID.MULBERRIES,
                         fruit_color=color.COLOR.MAGENTA,
                         fruit_nutrition=3)

class Pear(biosphere.Plant):
    def __init__(self):
        super().__init__(fruit_name='Pear',
                         typeid=typeid.TID.PEAR,
                         fruit_color=color.COLOR.GREEN,
                         fruit_nutrition=5)

