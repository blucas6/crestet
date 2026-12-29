import config
import typeid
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
    def __init__(self, origin, size):
        super().__init__(origin, size[0], size[1])
    
    def update(self, z):
        super().update()
        self.text[0] = f'Floor: {z+1}'

class HealthMenu(Menu):
    def __init__(self, origin, row, col):
        super().__init__(origin, row, col)

    def update(self, healthcomponent, leveling):
        super().update()
        currenthealth = healthcomponent.currenthealth
        maxhealth = healthcomponent.maxhealth
        amount = round(config.HEALTHMENU_BAR * currenthealth / maxhealth)
        self.text[0] = '[' + amount*'\u2588' + (config.HEALTHMENU_BAR-amount)*' ' + ']'
        self.text[0] += f' {currenthealth}/{maxhealth}'
        self.text[0] += f' (+{leveling.health_gain()})'

class StatusMenu(Menu):
    def __init__(self, origin, size, turn, lvl, currxp, nextlv):
        super().__init__(origin, size[0], size[1])
        self.update(turn, lvl, currxp, nextlv)

    def update(self, turn, lvl, currxp, nextlv):
        super().update()
        self.text[0] = f'Turn:{turn} Lv:{lvl} ({currxp}/{nextlv})'

class MessageMenu(Menu):
    def __init__(self, messenger, blocking, origin, size):
        super().__init__(origin, size[0], size[1])
        self.Messenger = messenger 
        self.msg = ''
        self.blocking = blocking

    def update(self, fovpoints, levelz, status):
        super().update()
        for notif in self.Messenger.MsgQueue:
            Logger.info(f'{notif.msg}')
        if not self.msg:
            msgtext = ''
            # get the length of the next message and try to add it
            while (self.Messenger.MsgQueue and
                len(msgtext) + len(self.Messenger.MsgQueue[0].msg) + 1 < self.cols):
                notif = self.Messenger.pop_notif(self.blocking)
                msg = self.Messenger.show_notif(notif, fovpoints, levelz, status)
                if msg:
                    self.msg = msg
                    msgtext += self.msg + ' '
            if self.Messenger.MsgQueue:
                msgtext += '--more--'
            self.text[0] = msgtext

    def clear(self):
        self.msg = ''
        self.text[0] = ''

class SpellMenu(Menu):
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
    def __init__(self, origin, size):
        super().__init__(origin, size[0], size[1])
        self.count = 96
        self.idx = 0

    def show_item(self, msg, item):
        self.text[self.idx] = msg
        if item is not None:
            if hasattr(item, 'Group'):
                amount = len(item.Group.stack) + 1
                self.text[self.idx] += f' {item.name} ({amount})'
            elif item.typeid == typeid.TID.OCCUPY:
                self.text[self.idx] += f' ----------'
            else:
                self.text[self.idx] += f' {item.name}'
        self.idx += 1
    
    def update(self, inventory):
        super().update()
        self.idx = 0
        self.count = 96
        self.text[self.idx] = '=Inventory='
        self.idx += 2
        if inventory:
            self.show_item(f'(Q)uiver:', inventory.quiver)
            self.idx += 1
            for hand,char in zip(inventory.hands,['M','O','P','I']):
                if self.idx == 4:
                    self.show_item(f'({char})ain Hand:', hand)
                else:
                    self.show_item(f'({char})ff Hand:', hand)
                self.idx += 1
            self.show_item(f'(H)ead:', inventory.head)
            self.idx += 1
            self.show_item(f'(B)ody:', inventory.body)
            self.idx += 1
            self.show_item(f'(F)eet:', inventory.feet)
            self.idx += 1
            self.text[self.idx] = 'Bag:'
            self.idx += 1
            if inventory.contents:
                for entity in inventory.contents:
                    if self.idx < self.rows:
                        self.show_item(f'({self.letter()}):', entity)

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
        idx = 0
        for handidx in range(len(inventory.hands)):
            dmg = inventory.calculate_hand_damage(handidx)
            accuracy = inventory.calculate_hand_accuracy(handidx, combat)
            if handidx == 0:
                self.text[handidx] = f'Main Hand: {dmg} ({accuracy}%)'
            else:
                self.text[handidx] = f'Off Hand:  {dmg} ({accuracy}%)'
        idx += len(inventory.hands)
        accuracy = inventory.calculate_throw_accuracy(combat.base_throw_accuracy,
                                                      inventory.quiver)
        dmg,_ = inventory.calculate_range_damage(inventory.quiver)
        self.text[idx] = f'Range: {dmg} ({accuracy}%)'
        idx += 1
        self.text[idx] = f'Armor: {-1*inventory.calculate_armor()}'
        idx += 1
        self.text[idx] = f'Evade: {inventory.calculate_evade(combat.evade)}%'

class MenuManager:
    '''
    Holds all menus
    '''
    def __init__(self):
        self.showinteract = False
        self.show_tab = 0

    def init(self, messenger, blocking, turn, lvl, currxp, nextlv):
        self.StatusMenu = StatusMenu(config.STATUSMENU_ORIGIN,
                                     config.STATUSMENU_SZ,
                                     turn, lvl, currxp, nextlv)
        self.MessageMenu = MessageMenu(messenger,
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

