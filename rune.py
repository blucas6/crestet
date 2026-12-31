import entity
import inventory
import layer
import item
import config
import color
import animation
import component
import utility
import algo
import logging
import typeid

Logger = logging.getLogger(__name__)

class SnowRune(entity.Entity):
    chest_value = 3
    def __init__(self):
        super().__init__(typeid=typeid.TID.SNOW,
                         name='Snow Rune',
                         glyph='?',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.VERY_SMALL,
                         fg=color.COLOR.BLUE)
        self.ItemTraits = inventory.ItemTraits(itemtype=inventory.ItemType.NOEQUIP,
                                               apply_damage=1)
        self.ApplyInfo = component.ApplyInfo.DIRECTION

    def on_apply(self, cmd, parent, row, col, z):
        self.Messenger.add_notif(self.LevelManager.currentz,
                           'Ice freezes the air!', parent.pos())

        entitylayer = self.LevelManager.Levels[z].EntityLayer
        objr,objc = utility.find_last_position(cmd[0],
                                               row,
                                               col,
                                               entitylayer)

        grid,pts = utility.get_path_pts(entitylayer, row, col, objr, objc)

        # create the animation
        pts = pts[1:]
        frames = []
        delays = []
        for idx,pt in enumerate(pts):
            frame = [['' for _ in row] for row in grid]
            for jdx,pt in enumerate(pts[:idx+1]):
                frame[pt[0]][pt[1]] = '*'
            frames.append(frame)
            delays.append(config.THROW_ANIM_DELAY)
        origin = [0, 0, parent.z, parent.idx]
        anim = animation.Animation(pos=origin,
                                   frames=frames,
                                   delays=delays,
                                   fg=color.COLOR.BLUE)
        self.Animator.queueUp(self.LevelManager, anim)

        # deal damage
        for victim in entitylayer[objr][objc]:
            if hasattr(parent, 'Combat'):
                parent.Combat.deal_damage(parent,
                                          self.LevelManager,
                                          self.Messenger, victim,
                                          self.ItemTraits.apply_damage,
                                          inventory.DamageType.SNOW)
            victim.apply_status(entity.StatusEffect.FROZEN)
        return False

class EmberRune(entity.Entity):
    chest_value = 3
    def __init__(self):
        super().__init__(typeid=typeid.TID.EMBER,
                         name='Ember Rune',
                         glyph='?',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.VERY_SMALL,
                         fg=color.COLOR.RED)
        self.ItemTraits = inventory.ItemTraits(
                itemtype=inventory.ItemType.NOEQUIP,
                apply_damage=5)
        self.ApplyInfo = component.ApplyInfo.DIRECTION

    def on_apply(self, cmd, parent, row, col, z):
        self.Messenger.add_notif(self.LevelManager.currentz, 'Flames shoot out!', parent.pos())

        entitylayer = self.LevelManager.Levels[z].EntityLayer
        
        pts = utility.get_cone_from_key(int(cmd[0]), utility.ONE_LAYER_CONE)
        pts += utility.get_cone_from_key(int(cmd[0]), utility.TWO_LAYER_CONE)
        pts += utility.get_cone_from_key(int(cmd[0]), utility.THREE_LAYER)
        realpts = []
        for pt in pts:
            r = row+pt[0]
            c = col+pt[1]
            if utility.inbounds(entitylayer, r, c):
                realpts.append((r,c))

        # create the animation
        frames = []
        delays = []
        for x in range(4):
            if x % 2 == 0:
                glyph = ':'
            else:
                glyph = '*'
            frame = [['' for _ in row] for row in entitylayer]
            for jdx,pt in enumerate(realpts):
                frame[pt[0]][pt[1]] = glyph
            frames.append(frame)
            delays.append(config.FIRE_ANIM_DELAY)
        origin = [0, 0, parent.z, parent.idx]
        anim = animation.Animation(pos=origin,
                                   frames=frames,
                                   delays=delays,
                                   fg=color.COLOR.RED)
        self.Animator.queueUp(self.LevelManager, anim)

        # deal damage
        for pt in realpts:
            for victim in entitylayer[pt[0]][pt[1]]:
                if hasattr(parent, 'Combat'):
                    parent.Combat.deal_damage(parent,
                                              self.LevelManager,
                                              self.Messenger,
                                              victim,
                                              self.ItemTraits.apply_damage,
                                              inventory.DamageType.FIRE)
        return False

class DashRune(entity.Entity):
    chest_value = 1
    def __init__(self):
        super().__init__(typeid=typeid.TID.DASH,
                         name='Dash Rune',
                         glyph='?',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.VERY_SMALL,
                         fg=color.COLOR.GREEN)
        self.ItemTraits = inventory.ItemTraits(
                itemtype=inventory.ItemType.NOEQUIP,
                apply_damage=1)
        self.ApplyInfo = component.ApplyInfo.DIRECTION

    def on_apply(self, cmd, parent, row, col, z):
        token = '|'
        if cmd[0] == '4' or cmd[0] == '6':
            token = '-'
        elif cmd[0] == '7' or cmd[0] == '3':
            token = '\\'
        elif cmd[0] == '1' or cmd[0] == '9':
            token = '/'
        entitylayer = self.LevelManager.Levels[z].EntityLayer
        objr,objc = utility.find_last_position(cmd[0],
                                               row,
                                               col,
                                               entitylayer,
                                               stop_at=[],
                                               stop_before=[
                                                   layer.Layer.MONSTER_LAYER,
                                                   layer.Layer.BARREL_LAYER,
                                                   layer.Layer.WALL_LAYER])
        grid,pts = utility.get_path_pts(entitylayer, row, col, objr, objc)
        frames = []
        delays = []
        frame = [['' for _ in row] for row in grid]
        for _,pt in enumerate(pts):
            frame[pt[0]][pt[1]] = token
        frames.append(frame)
        delays.append(config.DASH_ANIM_DELAY)
        origin = [0, 0, parent.z, parent.idx]
        anim = animation.Animation(pos=origin,
                                   frames=frames,
                                   delays=delays,
                                   fg=color.COLOR.GREEN)
        self.Animator.queueUp(self.LevelManager, anim)
        if self.LevelManager.move_entity(parent, (objr,objc)):
            pass
        else:
            Logger.error(f'Failed to dash: {parent}')

        return False

class MagicRune(entity.Entity):
    chest_value = 5
    def __init__(self):
        super().__init__(typeid=typeid.TID.MAGIC,
                         name='Magic Rune',
                         glyph='?',
                         layer=layer.Layer.OBJECT_LAYER,
                         size=entity.Size.VERY_SMALL,
                         fg=color.COLOR.MAGENTA)
        self.ItemTraits = inventory.ItemTraits(
                itemtype=inventory.ItemType.NOEQUIP,
                apply_damage=1)
        self.ApplyInfo = component.ApplyInfo.DIRECTION

    def on_apply(self, cmd, parent, row, col, z):
        self.Messenger.add_notif(self.LevelManager.currentz,
                           'Energy shoots out!', parent.pos())

        entitylayer = self.LevelManager.Levels[z].EntityLayer
        objr,objc = utility.find_last_position(cmd[0],
                                               row,
                                               col,
                                               entitylayer)
        self.Animator.queue_up_line_anim(self.LevelManager,
                                row, col,
                                objr, objc, parent.z,
                                color.COLOR.MAGENTA)

        # deal damage
        for victim in entitylayer[objr][objc]:
            if hasattr(parent, 'Combat'):
                damage = self.ItemTraits.apply_damage
                if (hasattr(parent, 'Inventory') and
                    self.name in parent.Inventory.SpellLibrary.library):
                    runeretent = parent.Inventory.SpellLibrary.library[self.name]
                    damage += int(runeretent.retention/10)
                parent.Combat.deal_damage(parent,
                                          self.LevelManager,
                                          self.Messenger,
                                          victim,
                                          damage,
                                          inventory.DamageType.ENERGY)
        return False

