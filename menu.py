import config
import logging

Logger = logging.getLogger(__name__)

class Menu:
    '''
    Basic menu class to display an updating menu
    '''
    def __init__(self, origin, rows, cols):
        self.origin = origin
        '''Top left corner in screen buffer'''
        self.rows = rows
        '''Max rows for the menu'''
        self.cols = cols
        '''Max cols for the menu'''
        self.text = [' '*self.cols for _ in range(self.rows)]
        '''Text array to be displayed'''

    def update(self, *_):
        '''Clears the text array before it gets generated'''
        self.text = [' '*self.cols for _ in range(self.rows)]

class DepthMenu(Menu):
    '''Displays the level depth information'''
    def __init__(self, origin, size):
        super().__init__(origin, size[0], size[1])
    
    def update(self, z):
        '''Updates the level index'''
        super().update()
        self.text[0] = f'Floor: {z+1}'

class HealthMenu(Menu):
    '''Displays the health bar'''
    def __init__(self, origin, row, col):
        super().__init__(origin, row, col)

    def update(self, healthcomponent):
        super().update()
        currenthealth = healthcomponent.currenthealth
        maxhealth = healthcomponent.maxhealth
        amount = round(config.HEALTHMENU_BAR * currenthealth / maxhealth)
        self.text[0] = '[' + amount*'\u2588' + (config.HEALTHMENU_BAR-amount)*' ' + ']'
        self.text[0] += f' {currenthealth}/{maxhealth}'

class StatusMenu(Menu):
    '''
    Display player status
    '''
    def __init__(self, origin, size, turn, lvl, currxp, nextlv):
        super().__init__(origin, size[0], size[1])
        self.update(turn, lvl, currxp, nextlv)

    def update(self, turn, lvl, currxp, nextlv):
        '''Add the new turn'''
        super().update()
        self.text[0] = f'Turn:{turn} Lv:{lvl} ({currxp}/{nextlv})'

class MessageMenu(Menu):
    '''
    Display message queue
    '''
    def __init__(self, messager, blocking, origin, size):
        super().__init__(origin, size[0], size[1])
        self.Messager = messager
        self.msg = ''
        self.blocking = blocking

    def update(self, fovpoints, levelz, status):
        '''Get the latest message'''
        super().update()
        if not self.msg:
            msgtext = ''
            # get the length of the next message and try to add it
            while (self.Messager.MsgQueue and
            len(msgtext) + len(self.Messager.MsgQueue[0].msg) + 1 < self.cols):

                notif = self.Messager.pop_notif(self.blocking)
                msg = self.Messager.show_notif(notif, fovpoints, levelz, status)
                if msg:
                    self.msg = msg
                    msgtext += self.msg + ' '
            if self.Messager.MsgQueue:
                msgtext += '--more--'
            self.text[0] = msgtext

    def clear(self):
        self.msg = ''
        self.text[0] = ''

class SpellMenu(Menu):
    '''Displays rune retention rates'''
    def __init__(self, origin, size):
        super().__init__(origin, size[0], size[1])
        self.bar_size = 10
        self.name_size = 15

    def update(self, spell_library):
        super().update()
        self.text[0] = '=Runes='
        if spell_library:
            idx = 2
            for rune_name, rune_retent in spell_library.library.items():
                if rune_retent.retention == 0:
                    show = ' '*self.bar_size
                else:
                    retain = int(rune_retent.retention/self.bar_size)
                    unretain = self.bar_size-retain
                    show = '.'*(retain-1) + '+' + ' '*unretain
                space = ' ' * (self.name_size-len(rune_name))
                self.text[idx] = f'{rune_name}{space}: {show}  {rune_retent.retention}%'
                idx += 1

class InventoryMenu(Menu):
    '''Displays the player inventory'''
    def __init__(self, origin, size):
        super().__init__(origin, size[0], size[1])
        self.count = 96
    
    def update(self, inventory):
        '''Update the current inventory menu'''
        super().update()
        self.text[0] = '=Inventory='
        if inventory:
            self.text[1] = f'(Q)uiver:'
            if inventory.quiver:
                self.text[2] = self.display_item(' ', inventory.quiver)
            self.text[3] = f'(M)ain Hand: '
            if inventory.mainHand:
                self.text[4] = ' '+inventory.mainHand.name
            self.text[5] = f'(O)ff Hand: '
            if inventory.offHand:
                self.text[6] = ' '+inventory.offHand.name
            self.text[7] = f'(H)ead: '
            if inventory.head:
                self.text[8] = ' '+inventory.head.name
            self.text[9] = f'(B)ody: '
            if inventory.body:
                self.text[10] = ' '+inventory.body.name
            self.text[11] = f'(F)eet: '
            if inventory.feet:
                self.text[12] = ' '+inventory.feet.name
            self.text[13] = 'Bag:'
            if inventory.contents:
                for idx, entity in enumerate(inventory.contents):
                    i = 14+idx
                    if i < self.rows:
                        self.text[i] = self.display_item(f'({self.letter()}): ', entity)
        self.count = 96
    
    def display_item(self, preText, item):
        '''Display an item to the menu, pretext is usually the letter key'''
        if hasattr(item, 'Group'):
            amount = len(item.Group.stack) + 1
            return f'{preText}{item.name} ({amount})'
        else:
            return f'{preText}{item.name}'

    def letter(self):
        '''Return the correct character incremented from the previous'''
        self.count += 1
        return chr(self.count)

class InteractMenu(Menu):
    def __init__(self, origin, size):
        super().__init__(origin, size[0], size[1])

    def update(self, message):
        super().update()
        self.text[0] = '-'*(len(message)+2)
        self.text[1] = '|' + message + '|'
        self.text[2] = '-'*(len(message)+2)

class CombatMenu(Menu):
    def __init__(self, origin, size):
        super().__init__(origin, size[0], size[1])

    def update(self, combat, inventory):
        super().update()
        dmg = inventory.calculate_melee_damage()
        accuracy = inventory.calculate_melee_accuracy(combat.base_melee_accuracy)
        self.text[0] = f'Melee: {dmg} ({accuracy}%)'
        accuracy = inventory.calculate_throw_accuracy(combat.base_throw_accuracy, inventory.quiver)
        dmg,_ = inventory.calculate_range_damage(inventory.quiver)
        self.text[1] = f'Range: {dmg} ({accuracy}%)'
        self.text[2] = f'Armor: {-1*inventory.calculate_armor()}'

class MenuManager:
    '''
    Holds all menus
    '''

    def __init__(self):
        self.showinteract = False
        self.show_tab = 0

    def init(self, messager, blocking, turn, lvl, currxp, nextlv):
        self.StatusMenu = StatusMenu(config.STATUSMENU_ORIGIN,
                                     config.STATUSMENU_SZ,
                                     turn, lvl, currxp, nextlv)
        self.MessageMenu = MessageMenu(messager,
                                       blocking,
                                       config.MESSAGEMENU_ORIGIN,
                                       config.MESSAGEMENU_SZ)
        self.HealthMenu = HealthMenu(config.HEALTHMENU_ORIGIN,
                                     1, config.HEALTHMENU_BAR+2)
        self.DepthMenu = DepthMenu(config.DEPTHMENU_ORIGIN,
                                   config.DEPTHMENU_SZ)
        self.InventoryMenu = InventoryMenu(config.INVENTORYMENU_ORIGIN,
                                           config.INVENTORYMENU_SZ)
        self.InteractMenu = InteractMenu(config.INTERACTMENU_ORIGIN,
                                         config.INTERACTMENU_SZ)
        self.CombatMenu = CombatMenu(config.COMBATMENU_ORIGIN,
                                     config.COMBATMENU_SZ)
        self.SpellMenu = SpellMenu(config.SPELLMENU_ORIGIN,
                                   config.SPELLMENU_SZ)
        self.tablist = [self.InventoryMenu, self.SpellMenu]
        self.menulist = [self.StatusMenu,
                    self.MessageMenu,
                    self.HealthMenu,
                    self.DepthMenu,
                    self.tablist[self.show_tab],
                    self.CombatMenu]

    def get_menus(self):
        self.menulist = [self.StatusMenu,
                    self.MessageMenu,
                    self.HealthMenu,
                    self.DepthMenu,
                    self.tablist[self.show_tab],
                    self.CombatMenu]
        if self.showinteract:
            self.menulist.append(self.InteractMenu)
        return self.menulist
    
    def load_interact(self, message):
        self.InteractMenu.update(message)
        self.showinteract = True

    def next_tab(self):
        if self.show_tab + 1 >= len(self.tablist):
            self.show_tab = 0
        else:
            self.show_tab += 1

