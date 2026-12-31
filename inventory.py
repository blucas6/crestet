import math
import ability
import typeid
import enum
import logging
import layer
import dataclasses
import typing

Logger = logging.getLogger(__name__)

@enum.unique
class DamageType(enum.IntEnum):
    NONE     = 0
    BLUDGEON = 1
    PIERCING = 2
    SLASH    = 3
    FIRE     = 4
    SNOW     = 5
    POISON   = 6
    BLAST    = 7
    ENERGY   = 8

class AttackResult(enum.IntEnum):
    INVALID = -1
    FAIL = 0
    SUCCESS = 1

@dataclasses.dataclass
class AttackTraits:
    item: typing.Any = None
    result: AttackResult = AttackResult.INVALID
    damage: int = 0
    dmgtype: DamageType = DamageType.NONE
    you_action: str = ''
    it_action: str = ''


class ItemType(enum.Enum):
    '''
    Inventory needs to know types of items to slot them correctly
    No equip sends straight to the bag
    '''
    QUIVER = 0
    HEAD = 1
    BODY = 2
    FEET = 3
    HAND = 4
    HAND2 = 5
    ABILITY = 6
    NOEQUIP = 7

class AttackRadius:
    SINGLE = 1
    CONE = 2
    WIDE = 3
    AROUND = 4
    LANCE = 5

@dataclasses.dataclass
class ItemTraits:
    itemtype: ItemType

    radius: AttackRadius = AttackRadius.SINGLE

    melee_damage: int = 0
    melee_damage_type: DamageType = DamageType.NONE 
    melee_you_action: str = 'smack'
    melee_it_action: str = 'smacks'

    throw_damage: int = 0 
    throw_damage_type: DamageType = DamageType.NONE
    throw_you_action: str = 'throw'
    throw_it_action: str = 'throws'

    accuracy: int = 0 

    armor: int = 0 

    apply_damage: int = 0 

    evade: int = 0

    critical: int = 0

    fire_damage: int = 0
    fire_accuracy: int = 0
    fire_bonus_items: list[typeid.TID] = dataclasses.field(default_factory=list)
    fire_you_action: str = 'shoot'
    fire_it_action: str = 'shoots'


'''
b = 5
w = 1
y = 100 / (1 + math.e ** -w(x-b))
x += 1
x *= 0.9
'''

class RuneRetention:
    '''Calculate and store the retention rate of a rune'''
    def __init__(self):
        self.xstep = 0
        self.retention = 0
        self.w = 1
        self.b = 5
        self.calc()

    def calc(self):
        self.retention = round(100 /
                           (1 + math.e ** (-self.w * (self.xstep-self.b))))
        if self.retention >= 100:
            self.retention = 99
        if self.retention <= 0:
            self.retention = 1

    def unlearn(self):
        self.xstep *= 0.9
        self.calc()

    def learn(self):
        self.xstep += 1
        self.calc()

    def __repr__(self):
        return f'Retention: {self.retention}% x:{self.xstep}'
    
class SpellLibrary:
    '''
    Part of the Inventory component
    Holds all spell retention rates
    '''
    def __init__(self):
        self.library = {}
        '''Dictionary of rune names and retention rates'''

    def use_rune(self, rune, rng):
        '''Use a rune and tweak retention rates'''
        success = False
        if rune.name not in self.library:
            self.library[rune.name] = RuneRetention()
        roll = rng.randint(1,100)
        retention = self.library[rune.name].retention
        if roll <= retention:
            success = True
        for rune_name in self.library.keys():
            if rune_name == rune.name:
                self.library[rune_name].learn()
            else:
                self.library[rune_name].unlearn()
        Logger.info(f'use rune: {roll} {retention} {success}')
        return success

class Inventory:
    '''
    Inventory component, for entities that can hold items
    '''
    def __init__(self, autopickuplist=[], hands=2):
        self.quiver = None
        '''Item in quiver'''
        self.hands = [None for _ in range(hands)]
        '''Item in off hand'''
        self.head = None
        '''Item on head'''
        self.body = None
        '''Item on body'''
        self.feet = None
        '''Item on feet'''
        self.ability = None
        '''Not items, but will be used as an attack if weaponless'''
        self.contents = []
        '''Contents of bag'''
        self.maxcontents = 10
        '''Max amount of items in bag'''
        self.cost = 1
        '''Cost of using the inventory'''
        self.autopickuplist = autopickuplist
        '''Items that should be picked up automatically'''
        self.SpellLibrary = SpellLibrary()
        '''Component to save all retention rates'''

    def get_all_items(self, ability=False):
        '''Returns all items, by default does not return the ability'''
        items = [self.quiver, self.head, self.body, self.feet] + self.contents + self.hands
        if ability:
            items.append(self.ability)
        return items

    def get_all_runes(self):
        contents = set()
        library = {}
        for idx,invitem in enumerate(self.contents):
            if 'Rune' in invitem.name:
                contents.add(invitem.name)
                char = chr(idx + 97)
                library[invitem.name] = char
        return contents, library

    def autopickup(self, levelmanager, entitylist):
        '''
        Check entity list for any items to pick up
        '''
        idx = 0
        while idx < len(entitylist):
            ent = entitylist[idx]
            # check if any names match
            for name in self.autopickuplist:
                if name in ent.name:
                    self.collect(ent)
                    # this modifies the entity list size
                    levelmanager.remove_entity(entitylist[idx])
                    idx -= 1
            idx += 1

    def __repr__(self):
        '''Print the inventory to logger'''
        show = '\nInventory start\n'
        show += f' Quiver: {self.quiver}\n'
        for idx,hand in enumerate(self.hands):
            if idx == 0:
                show += f' Main Hand: {hand}\n'
            else:
                show += f' Off Hand: {hand}\n'
        show += f' Head: {self.head}\n'
        show += f' Body: {self.body}\n'
        show += f' Feet: {self.feet}\n'
        show += f' Bag:\n'
        for ent in self.contents:
            show += f'  {ent.name}\n'
        show += f' Ability: {self.ability}\n'
        show += f'Inventory end'
        return show
    
    def get_entity_from_key(self, char):
        '''
        For a certain key, return the item in the inventory
        
        Returns None if the key does not correspond to an inventory item
        '''
        ent = None
        try:
            if char == 'Q':
                ent = self.quiver
            elif char == 'M' and self.hands:
                ent = self.hands[0]
            elif char == 'O' and len(self.hands) > 1:
                ent = self.hands[1]
            elif char == 'P' and len(self.hands) > 2:
                ent = self.hands[2]
            elif char == 'I' and len(self.hands) > 3:
                ent = self.hands[3]
            elif char == 'H':
                ent = self.head
            elif char == 'B':
                ent = self.body
            elif char == 'F':
                ent = self.feet
            else:
                key = ord(char) - 97
                Logger.info(f'Inventory key: {key} {char}')
                if key < len(self.contents):
                    ent = self.contents[key]
                else:
                    raise
        except Exception:
            return None, False
        return ent, True

    def remove_from_bag(self, entobj):
        '''Delete an entity from the bag'''
        for ix,ent in enumerate(self.contents):
            if ent.id == entobj.id:
                del self.contents[ix]
                break

    def equip(self, entobj):
        '''
        Pass in an entity to place it in the correct slot
        '''

        if not hasattr(entobj, 'ItemTraits'):
            return
        
        itemtype = entobj.ItemTraits.itemtype
        if itemtype == ItemType.NOEQUIP:
            return
        
        # delete an entity if it came from the bag, it will be placed
        self.remove_from_bag(entobj)

        # QUIVER
        if itemtype == ItemType.QUIVER and (not self.quiver or self.quiver.id != entobj.id):
            if self.quiver:
                self.add_to_bag(self.quiver)
            self.quiver = entobj
        # WEARABLE
        elif itemtype == ItemType.HEAD and (not self.head or self.head.id != entobj.id):
            if self.head:
                self.add_to_bag(self.head)
            self.head = entobj 
        elif itemtype == ItemType.BODY and (not self.body or self.body.id != entobj.id):
            if self.body:
                self.add_to_bag(self.body)
            self.body = entobj 
        elif itemtype == ItemType.FEET and (not self.feet or self.feet.id != entobj.id):
            if self.feet:
                self.add_to_bag(self.feet)
            self.feet = entobj 
        # MAIN / OFF HAND
        elif itemtype == ItemType.HAND and len(self.hands) > 0:
            if not self.item_in_hands(entobj):
                self.shift_hand_items()
                self.hands[0] = entobj
        elif itemtype == ItemType.HAND2 and len(self.hands) > 1:
            if not self.item_in_hands(entobj):
                self.shift_hand_items()
                self.shift_hand_items()
                self.hands[0] = entobj
                self.hands[1] = ability.OccupyHand()
        # ABILITY
        elif itemtype == ItemType.ABILITY and (not self.ability or self.ability != entobj.id):
            self.ability = entobj 

    def shift_hand_items(self):
        Logger.info(f'Before shift:')
        Logger.info(f'{self}')
        for idx in range(len(self.hands)-1, -1, -1):
            if self.hands[idx] is None:
                continue
            if idx+1 < len(self.hands):
                self.hands[idx+1] = self.hands[idx]
            else:
                self.add_to_bag(self.hands[idx])
                if self.hands[idx].typeid == typeid.TID.OCCUPY and idx-1 >= 0:
                    self.add_to_bag(self.hands[idx-1])
                    self.hands[idx-1] = None
            self.hands[idx] = None
        Logger.info(f'After shift:')
        Logger.info(f'{self}')

    def item_in_hands(self, entobj):
        for hand in self.hands:
            if hand and hand.id == entobj.id:
                return True
        return False
    
    def unequip(self, entobj):
        '''
        Pass in an entity and set the corresponding slot to empty and place
        the entity into the bag
        '''
        self.empty_slot(entobj)
        self.add_to_bag(entobj) 

    def collect(self, ent):
        '''Entrance for items being added into the inventory'''

        if hasattr(ent, 'ItemTraits'):
            itemtype = ent.ItemTraits.itemtype
            # try to add it to the correct slot
            if itemtype == ItemType.QUIVER:
                if self.add_to_quiver(ent):
                    return
            if itemtype == ItemType.HAND:
                for idx in range(len(self.hands)):
                    if self.hands[idx] is None:
                        self.hands[idx] = ent
                        return
            if itemtype == ItemType.HAND2:
                for idx in range(len(self.hands)):
                    if (idx+1 < len(self.hands) and
                        self.hands[0] is None and 
                        self.hands[1] is None):
                        self.hands[0] = ent
                        self.hands[1] = ability.OccupyHand()
                        return
            if itemtype == ItemType.BODY:
                if self.body is None:
                    self.body = ent 
                    return
            if itemtype == ItemType.HEAD:
                if self.head is None:
                    self.head = ent 
                    return
            if itemtype == ItemType.FEET:
                if self.feet is None:
                    self.feet = ent
                    return

        # default to bag
        self.add_to_bag(ent)

    def add_to_bag(self, entobj):
        '''Handles adding objects directly to the bag'''

        if entobj is None or entobj.typeid == typeid.TID.OCCUPY:
            return

        # check for grouping first before adding to bag
        if hasattr(entobj, 'Group'):
            for ent in self.contents:
                if hasattr(ent, 'Group'):
                    if ent.Group.group_up(entobj):
                        Logger.info(f'Inventory grouped: {ent} {entobj}')
                        return

        # default is add to bag
        self.contents.append(entobj)

    def empty_slot(self, entobj):
        if self.quiver and self.quiver.id == entobj.id:
            self.quiver = None
        elif self.head and self.head.id == entobj.id:
            self.head = None
        elif self.body and self.body.id == entobj.id:
            self.body = None
        elif self.feet and self.feet.id == entobj.id:
            self.feet = None
        for idx in range(len(self.hands)):
            if self.hands[idx] is not None and self.hands[idx].id == entobj.id:
                if (self.hands[idx].ItemTraits.itemtype == ItemType.HAND2 and
                    idx+1 < len(self.hands)):
                    self.hands[idx+1] = None
                self.hands[idx] = None

    def drop(self, parent, levelmanager, entobj):
        '''Place an entity to the ground'''
        self.remove_from_bag(entobj)
        self.empty_slot(entobj)
        levelmanager.place_entity(parent.z, entobj, (parent.row,parent.col))
    
    def pickup(self, parent, levelmanager):
        '''Pick up ONE entity from the ground'''
        entitylist = levelmanager.Levels[parent.z].EntityLayer[parent.row][parent.col]
        for ent in entitylist:
            if ent.layer == layer.Layer.OBJECT_LAYER:
                self.collect(ent)
                levelmanager.remove_entity(ent)
                break

    def action(self, parent, levelmanager, messenger, event, row, col, z, rng):
        '''Handle an inventory action'''
        cost = self.cost
        action = event[0]
        if len(event) > 1:
            key = event[1]
            cmd = event[2:]
            ent,valid = self.get_entity_from_key(key)
            if ent is None or not valid:
                messenger.add_text('Invalid inventory key!')
                return 0
            # Equip
            if action == 'e':
                Logger.info(f'Equipping: {ent}')
                self.equip(ent)
            # Unequip
            elif action == 'u':
                Logger.info(f'Unequipping: {ent}')
                self.unequip(ent)
            # Apply
            elif action == 'a':
                Logger.info(f'Applying: {ent}')
                success = self.apply(ent, cmd, parent,
                                     row, col, z, messenger, rng)
                if success:
                    cost = parent.speed
            # Drop
            elif action == 'd':
                Logger.info(f'Drop: {ent}')
                self.drop(parent, levelmanager, ent)
        else:
            # Pick up
            if action == ',':
                Logger.info(f'Pick up')
                self.pickup(parent, levelmanager)
        return cost

    def apply(self, entobj, cmd, parent, row, col, z, messenger, rng):
        '''Trigger the apply on an entity'''
        success = False
        result = entobj.on_apply(cmd, parent, row, col, z)
        if result is None:
            messenger.add_text('Nothing happens')
        if 'Rune' in entobj.name:
            success = True
            keep_rune = self.SpellLibrary.use_rune(entobj, rng)
            if not keep_rune:
                self.contents = [item for item in self.contents if item.id != entobj.id]
        return success

    def get_apply_info(self, char):
        '''Return the ApplyInfo data for an object'''
        entobj,valid = self.get_entity_from_key(char)
        if entobj and valid and hasattr(entobj, 'ApplyInfo'):
            return entobj.ApplyInfo
        return None

    def get_firing_actions(self, projectile):
        '''Returns the firing action string, defaults to throw'''
        for hand in self.hands:
            if (hand is not None and
                hasattr(hand, 'ItemTraits') and
                projectile.typeid in hand.ItemTraits.fire_bonus_items):
                    return (hand.ItemTraits.fire_you_action,
                            hand.ItemTraits.fire_it_action)
        return 'throw', 'throws'

    def get_item_melee_dmg(self, item):
        '''Returns the damage and damage type'''
        if item and hasattr(item, 'ItemTraits'):
            return item.ItemTraits.melee_damage, item.ItemTraits.melee_damage_type
        return 0, None

    def calculate_melee_damage(self):
        '''Get the damage based off of the inventory objects'''
        dmg = 0
        if self.hands:
            for hand in self.hands:
                if hand is not None:
                    hand_dmg,_ = self.get_item_melee_dmg(hand)
                    dmg += hand_dmg
                else:
                    ability_dmg,_ = self.get_item_melee_dmg(self.ability)
                    dmg += ability_dmg
        else:
            ability_dmg,_ = self.get_item_melee_dmg(self.ability)
            dmg += ability_dmg
        return dmg

    def calculate_hand_damage(self, index):
        if index < len(self.hands):
            if self.hands[index] is not None:
                hand_dmg,_ = self.get_item_melee_dmg(self.hands[index])
                return hand_dmg
            elif self.ability is not None:
                hand_dmg,_ = self.get_item_melee_dmg(self.ability)
                return hand_dmg
        return 0

    def calculate_range_damage(self, projectile):
        '''Get the damage based off projectile and support items'''
        dmg = 0
        dmgtype = None
        if projectile and hasattr(projectile, 'ItemTraits'):
            dmg += projectile.ItemTraits.throw_damage
            dmgtype = projectile.ItemTraits.throw_damage_type
        if projectile and dmg == 0:
            dmg += projectile.size
        if dmgtype == DamageType.NONE:
            dmgtype = DamageType.BLUDGEON
        return dmg,dmgtype

    def calculate_critical(self, base_critical):
        if self.hands:
            for hand in self.hands:
                if (hand is not None and
                    hasattr(hand, 'ItemTraits')):
                    base_critical += hand.ItemTraits.critical
        elif self.ability is not None and hasattr(self.ability, 'ItemTraits'):
            base_critical += self.ability.ItemTraits.critical
        if self.body and hasattr(self.body, 'ItemTraits'):
            base_critical += self.body.ItemTraits.critical
        return base_critical

    def calculate_melee_accuracy(self, base_accuracy):
        '''Get the total melee accuracy'''
        if self.hands:
            for hand in self.hands:
                if (hand is not None and
                    hasattr(hand, 'ItemTraits')):
                    base_accuracy += hand.ItemTraits.accuracy
        elif self.ability is not None and hasattr(self.ability, 'ItemTraits'):
            base_accuracy += self.ability.ItemTraits.accuracy
        if self.body and hasattr(self.body, 'ItemTraits'):
            base_accuracy += self.body.ItemTraits.accuracy
        return base_accuracy

    def calculate_hand_accuracy(self, index, combat):
        accuracy = combat.base_melee_accuracy
        accuracy -= index * combat.melee_offhand_penalty
        if index < len(self.hands):
            if self.hands[index] is not None:
                accuracy += self.hands[index].ItemTraits.accuracy
            elif self.ability is not None:
                accuracy += self.ability.ItemTraits.accuracy
        if accuracy <= 0:
            accuracy = 1
        if accuracy >= 100:
            accuracy = 99
        return accuracy

    def calculate_throw_accuracy(self, base_accuracy, projectile):
        '''Get the total range accuracy'''
        fire_accuracy_bonus = 0
        accuracy = base_accuracy
        if projectile:
            if self.hands:
                for hand in self.hands:
                    if (hand is not None and
                        hasattr(hand, 'ItemTraits')):
                        accuracy += hand.ItemTraits.accuracy
                        if (projectile.typeid in hand.ItemTraits.fire_bonus_items
                            and fire_accuracy_bonus == 0):
                            fire_accuracy_bonus += hand.ItemTraits.fire_accuracy
            elif self.ability is not None and hasattr(self.ability, 'ItemTraits'):
                accuracy += self.ability.ItemTraits.accuracy
            if self.body and hasattr(self.body, 'ItemTraits'):
                accuracy += self.body.ItemTraits.accuracy
        accuracy += fire_accuracy_bonus
        if accuracy <= 0:
            accuracy = 1
        if accuracy >= 100:
            accuracy = 99
        return accuracy

    def calculate_armor(self):
        '''Get the total armor reduction'''
        reduction = 0
        if self.head and hasattr(self.head, 'ItemTraits'):
            reduction += self.head.ItemTraits.armor
        if self.body and hasattr(self.body, 'ItemTraits'):
            reduction += self.body.ItemTraits.armor
        if self.feet and hasattr(self.feet, 'ItemTraits'):
            reduction += self.feet.ItemTraits.armor
        for hand in self.hands:
            if hand and hasattr(hand, 'ItemTraits'):
                reduction += hand.ItemTraits.armor
        return reduction

    def calculate_evade(self, base_evade):
        if self.head and hasattr(self.head, 'ItemTraits'):
            base_evade += self.head.ItemTraits.evade
        if self.body and hasattr(self.body, 'ItemTraits'):
            base_evade += self.body.ItemTraits.evade
        if self.feet and hasattr(self.feet, 'ItemTraits'):
            base_evade += self.feet.ItemTraits.evade
        for hand in self.hands:
            if hand and hasattr(hand, 'ItemTraits'):
                base_evade += hand.ItemTraits.evade
        if base_evade <= 0:
            base_evade = 1
        if base_evade >= 100:
            base_evade = 99
        return base_evade

    def roll_melee_attack(self, item, rng, base_accuracy):
        '''Create the attack traits structure based on the roll'''
        attacktraits = AttackTraits()
        if item and hasattr(item, 'ItemTraits'):
            attacktraits.item = item
            attacktraits.result = AttackResult.FAIL
            roll = rng.randint(1,100)
            if roll <= self.calculate_melee_accuracy(base_accuracy):
                attacktraits.result = AttackResult.SUCCESS
                attacktraits.damage, attacktraits.dmgtype = self.get_item_melee_dmg(item)
                attacktraits.you_action = item.ItemTraits.melee_you_action
                attacktraits.it_action = item.ItemTraits.melee_it_action
        Logger.info(f'Roll melee attack: {attacktraits}')
        return attacktraits

    def add_to_quiver(self, entobj):
        '''Tries to add an item to the quiver, returns False if it cannot'''
        # try to slot it
        if self.quiver is None:
            self.quiver = entobj 
            return True
        # try to group on it
        elif hasattr(self.quiver, 'Group'):
            if self.quiver.Group.group_up(entobj):
                return True
        return False
    
    def has_ammo(self):
        '''Simple check if there is ammo for the quiver to shoot'''
        if self.quiver is None:
            return False
        return True
    
    def fire_quiver(self):
        '''
        Returns the entity being fired from the quiver
        Returns None if there is no entity
        '''
        if self.quiver is None:
            return None
        elif hasattr(self.quiver, 'Group'):
            entobj = self.quiver.Group.pop_one()
            if entobj is None:
                entobj = self.quiver
                self.quiver = None
            return entobj 
        else:
            entobj = self.quiver
            self.quiver = None
            return entobj 

    def has_key(self):
        '''Check if inventory has a key'''
        for it in self.contents:
            if it.typeid == typeid.TID.KEY:
                return True
        return False
    
    def get_key(self):
        '''Get a key in the inventory'''
        key = None
        for idx,it in enumerate(self.contents):
            if it.typeid == typeid.TID.KEY:
                key = self.contents.pop(idx)
                break
        return key

