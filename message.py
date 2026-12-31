import entity
import typeid
import logging
import dataclasses

Logger = logging.getLogger(__name__)

EMPTY_UNSEEN_MSG = '_'

@dataclasses.dataclass
class Notif:
    msg: str = ''
    unseen: str = ''
    pos: tuple[int, int, int, int] = ()

class Messenger:
    '''
    Message queue to hold messages generated in game
    '''

    def __init__(self):
        self.MsgQueue = []
    
    def clear(self):
        '''
        Clears the msg queue
        '''
        self.MsgQueue = []

    def pop_notif(self, blocking=True):
        '''
        If messages are in the queue, get the messages by FIFO
        '''
        if self.MsgQueue:
            msg = self.MsgQueue[0]
            # if blocking, delete only the message popped
            if blocking:
                del self.MsgQueue[0]
            # otherwise dump the remaining queue
            else:
                self.MsgQueue = []
            return msg
        return ''

    def show_notif(self, notif, fovpoints, levelz, status):
        '''
        Decide whether or not to show the message
        Messages without positions get shown automatically
        Messages with positions are subject to transformations
        '''
        if not notif.pos:
            return notif.msg
        if notif.pos[2] == levelz:
            if (notif.pos[0],notif.pos[1]) in fovpoints:
                return notif.msg
            elif notif.unseen:
                if notif.unseen == EMPTY_UNSEEN_MSG:
                    return None
                else:
                    return notif.unseen
            else:
                return notif.msg
        return None
    
    def add_text(self, msg):
        '''Add text to the queue, will be shown no matter what'''
        self.MsgQueue.append(Notif(msg=msg, pos=()))

    def add_notif(self, levelz, msg, pos, unseen=''):
        '''
        Adds a message to the queue, filtering out messages based on position
        '''
        notif = Notif(msg=msg, pos=pos, unseen=unseen)
        # no position means it is alert text, always shown
        # or it's on the current level
        if not notif.pos or notif.pos[2] == levelz:
            self.MsgQueue.append(notif)
        else:
            Logger.info(f'Message filtered: z:{levelz} {notif.pos} {notif.msg}')
    
    def add_damage_message(self, levelz, attacker, victim):
        if attacker.typeid == typeid.TID.PLAYER:
            pos = attacker.pos()
            msg = f'You hit the {victim.name}.'
            unseen = 'You hit it.'
        elif victim.typeid == typeid.TID.PLAYER:
            pos = victim.pos()
            msg = f'The {attacker.name} hits you.'
            unseen = 'It hits you.'
        else:
            pos = attacker.pos()
            msg = f'The {attacker.name} hits the {victim.name}.'
            unseen = 'You hear fighting.'
        self.add_notif(levelz, msg, pos, unseen)

    def add_attack_message(self, levelz, attacker, victim, you_action, it_action, crit=False):
        if crit:
            you_action = you_action.upper()
            it_action = it_action.upper()
        if attacker.typeid == typeid.TID.PLAYER:
            pos = attacker.pos()
            msg = f'You {you_action} the {victim.name}.'
            unseen = f'You {you_action} it.'
        elif victim.typeid== typeid.TID.PLAYER:
            pos = victim.pos()
            msg = f'The {attacker.name} {it_action} you.'
            unseen = f'It {it_action} you.'
        else:
            pos = attacker.pos()
            msg = f'The {attacker.name} {it_action} the {victim.name}.'
            unseen = 'You hear fighting.'
        self.add_notif(levelz, msg, pos, unseen)
    
    def add_kill_message(self, levelz, attackentity, defendentity):
        if attackentity.typeid == typeid.TID.PLAYER:
            msg = f'You kill the {defendentity.name}!'
            unseen = 'You kill it!'
            pos = attackentity.pos()
        elif defendentity.typeid == typeid.TID.PLAYER:
            msg = f'The {attackentity.name} kills you!'
            unseen = 'You get killed!'
            pos = defendentity.pos()
        else:
            msg = f'The {attackentity.name} kills the {defendentity.name}!'
            unseen = 'Something gets killed!'
            pos = attackentity.pos()
        self.add_notif(levelz, msg, pos, unseen)

    def add_charge_message(self, levelz, attackentity, defendentity):
        if attackentity.typeid == typeid.TID.PLAYER:
            msg = f'You charge the {defendentity.name}.'
            unseen = 'You charge it.'
            pos = attackentity.pos()
        elif defendentity.typeid == typeid.TID.PLAYER:
            msg = f'The {attackentity.name} charges you!'
            unseen = 'It charges you!'
            pos = defendentity.pos()
        else:
            msg = f'The {attackentity.name} charges the {defendentity.name}.'
            unseen = 'You hear charging.'
            pos = attackentity.pos()
        self.add_notif(levelz, msg, pos, unseen)

    def add_eat_message(self, levelz, entity_eats, entity_eaten):
        if entity_eats.typeid == typeid.TID.PLAYER:
            msg = f'You eat the {entity_eaten.name}.'
            unseen = 'You eat it.'
            pos = entity_eats.pos()
        elif entity_eaten.typeid == typeid.TID.PLAYER:
            msg = f'The {entity_eats.name} eats you.'
            unseen = 'It eats you.'
            pos = entity_eaten.pos()
        else:
            msg = f'The {entity_eats.name} eats the {entity_eaten.name}.'
            unseen = 'You hear eating.'
            pos = entity_eats.pos()
        self.add_notif(levelz, msg, pos, unseen)

    def add_level_up_message(self, levelz, ent):
        if ent.typeid == typeid.TID.PLAYER:
            msg = f'You level up!'
            unseen = ''
        else:
            msg = f'The {ent.name} levels up!'
            unseen = 'It levels up!'
        self.add_notif(levelz, msg, ent.pos(), unseen)

    def add_status_message(self, levelz, ent, status):
        if status == entity.StatusEffect.FROZEN:
            if ent.typeid == typeid.TID.PLAYER:
                msg = 'You freeze!'
                unseen = 'You freeze!'
            else:
                msg = f'The {ent.name} freezes!'
                unseen = 'It freezes!'
        elif status == entity.StatusEffect.BLIND:
            if ent.typeid == typeid.TID.PLAYER:
                msg = 'You are blinded!'
                unseen = 'You are blinded!'
            else:
                msg = f'The {ent.name} is blinded!'
                unseen = 'It gets blinded!'
        elif status == entity.StatusEffect.POISON:
            if ent.typeid == typeid.TID.PLAYER:
                msg = 'You get poisoned!'
                unseen = 'You get poisoned!'
            else:
                msg = f'The {ent.name} is poisoned!'
                unseen = 'It gets poisoned!'
        self.add_notif(levelz, msg, ent.pos(), unseen)
    
    def add_break_message(self, levelz, entity_attack, entity_defend):
        if entity_attack.typeid == typeid.TID.PLAYER:
            msg = f'You break the {entity_defend.name}.'
            unseen = 'You break it.'
            pos = entity_attack.pos()
        elif entity_defend.typeid == typeid.TID.PLAYER:
            msg = f'The {entity_defend.name} breaks you!'
            unseen = 'It breaks you!'
            pos = entity_defend.pos()
        else:
            msg = f'The {entity_attack.name} breaks the {entity_defend.name}.'
            unseen = 'You hear breaking.'
            pos = entity_defend.pos()
        self.add_notif(levelz, msg, pos, unseen)

    def add_miss_message(self, levelz, entity_attack, entity_defend):
        if entity_attack.typeid == typeid.TID.PLAYER:
            msg = f'You miss the {entity_defend.name}.'
            unseen = 'You miss it.'
            pos = entity_attack.pos()
        elif entity_defend.typeid == typeid.TID.PLAYER:
            msg = f'The {entity_attack.name} misses you.'
            unseen = 'It misses you.'
            pos = entity_defend.pos()
        else:
            msg = f'The {entity_attack.name} misses the {entity_defend.name}.'
            unseen = EMPTY_UNSEEN_MSG
            pos = entity_attack.pos()
        self.add_notif(levelz, msg, pos, unseen)

    def add_stair_message(self, levelz, ent, incrementz):
        if ent.typeid == typeid.TID.PLAYER:
            if incrementz > 0:
                msg = 'You walk up the stairs.'
            else:
                msg = 'You walk down the stairs.'
            self.add_text(msg)

    def add_stair_fail_message(self, levelz, ent, incrementz):
        if ent.typeid == typeid.TID.PLAYER:
            if incrementz > 0:
                msg = "Can't go up here."
            else:
                msg = "Can't go down here."
            self.add_text(msg)

    def add_level_fail_message(self, levelz, ent, newz):
        if ent.typeid == typeid.TID.PLAYER:
            if newz > 0:
                msg = 'There is nothing above you.'
            else:
                msg = 'There is nothing below you.'
            self.add_text(msg)

    def add_burst_message(self, levelz, ent):
        if ent.typeid == typeid.TID.PLAYER:
            msg = 'You explode!'
            unseen = ''
            pos = ent.pos()
        else:
            msg = f'The {ent.name} explodes!'
            unseen = 'You hear a burst!'
            pos = ent.pos()
        self.add_notif(levelz, msg, pos, unseen)

    def add_fire_message(self, levelz, parent, projectile, you_action, it_action):
        pos = parent.pos()
        if parent.typeid == typeid.TID.PLAYER:
            msg = f'You {you_action} the {projectile.name}.'
            unseen = f'You {you_action} the {projectile.name}.'
        else:
            msg = f'The {parent.name} {it_action} the {projectile.name}.'
            unseen = EMPTY_UNSEEN_MSG
        self.add_notif(levelz, msg, pos, unseen)
    
    def add_projectile_message(self, levelz, projectile, victim, crit=False):
        action = 'hits'
        if crit:
            action = action.upper()
        pos = victim.pos()
        if victim.typeid == typeid.TID.PLAYER: 
            msg = f'The {projectile.name} {action} you.'
            unseen = 'Something hits you.'
        else:
            msg = f'The {projectile.name} {action} the {victim.name}.'
            unseen = EMPTY_UNSEEN_MSG
        self.add_notif(levelz, msg, pos, unseen)

    def add_level_clear_message(self, levelz, playerpos):
        msg = '** Level Cleared **'
        pos = playerpos
        unseen = msg
        self.add_notif(levelz, msg, pos, unseen)

    def add_no_door_message(self, ent):
        if ent.typeid == typeid.TID.PLAYER:
            msg = "You don't see a door there."
            self.add_text(msg)

    def add_blocked_door_message(self, ent):
        if ent.typeid == typeid.TID.PLAYER:
            msg = "Doorway is blocked."
            self.add_text(msg)
    
    def add_no_key_message(self, ent):
        if ent.typeid == typeid.TID.PLAYER:
            msg = "No key."
            self.add_text(msg)

    def add_aggressor_message(self, levelz, parent, victim):
        if parent.typeid == typeid.TID.PLAYER:
            msg = f"You get aggressive at the {victim.name}."
            unseen = f"You feel angry."
            pos = parent.pos()
        elif victim.typeid == typeid.TID.PLAYER:
            msg = f"The {parent.name} gets aggressive towards you!"
            unseen = f"You feel anger towards you!"
            pos = victim.pos()
        else:
            msg = f"The {parent.name} gets aggressive towards the {victim.name}"
            unseen = f"You sense anger."
            pos = parent.pos()
        self.add_notif(levelz, msg, pos, unseen)

    def add_object_sunk_message(self, levelz, ent):
        msg = f"The {ent.name} sinks into the fountain"
        unseen = f"You hear splashing."
        pos = ent.pos()
        self.add_notif(levelz, msg, pos, unseen)

    def add_wet_message(self, levelz, ent):
        pos = ent.pos()
        if ent.typeid == typeid.TID.PLAYER:
            msg = f"You get wet."
            unseen = f"You feel wet."
        else:
            msg = f"The {ent.name} gets wet."
            unseen = f"You hear splashing."
        self.add_notif(levelz, msg, pos, unseen)

    def add_evade_message(self, levelz, parent, victim):
        if victim.typeid == typeid.TID.PLAYER:
            msg = f"You dodge the {parent.name}!"
            unseen = f"You miraculously don't get hit!"
            pos = victim.pos()
        elif parent.typeid == typeid.TID.PLAYER:
            msg = f"The {victim.name} dodges you!"
            unseen = f"Your attack doesn't land."
            pos = parent.pos()
        else:
            msg = f"The {victim.name} dodges the {parent.name}"
            unseen = EMPTY_UNSEEN_MSG
            pos = victim.pos()
        self.add_notif(levelz, msg, pos, unseen)


