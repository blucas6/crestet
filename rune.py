import entity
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
    def __init__(self):
        super().__init__(typeid=typeid.TID.SNOW,
                         name='Snow Rune',
                         glyph='?',
                         layer=entity.Layer.OBJECT_LAYER,
                         size=entity.Size.VERY_SMALL,
                         fg=color.COLOR.BLUE)
        self.ItemTraits = component.ItemTraits(itemtype=component.ItemType.NOEQUIP,
                                               apply_damage=1)
        self.ApplyInfo = component.ApplyInfo.DIRECTION

    def on_apply(self,
                 cmd,
                 parent,
                 messager,
                 animator,
                 row, col, z,
                 generator):
        messager.add_notif(self.LevelManager.currentz,
                           'Ice freezes the air!', parent.pos())

        entitylayer = self.LevelManager.Levels[z].EntityLayer
        objr,objc = utility.find_last_position(cmd[0], row, col, entitylayer)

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
        animator.queueUp(self.LevelManager, anim)

        # deal damage
        for victim in entitylayer[objr][objc]:
            if hasattr(parent, 'Combat'):
                parent.Combat.deal_damage(parent,
                                          self.LevelManager,
                                          animator,
                                          messager,
                                          victim,
                                          self.ItemTraits.apply_damage,
                                          component.DamageType.SNOW,
                                          self.RNG)
            victim.apply_status(messager, entity.StatusEffect.FROZEN)
        return True

class EmberRune(entity.Entity):
    def __init__(self):
        super().__init__(typeid=typeid.TID.EMBER,
                         name='Ember Rune',
                         glyph='?',
                         layer=entity.Layer.OBJECT_LAYER,
                         size=entity.Size.VERY_SMALL,
                         fg=color.COLOR.RED)
        self.ItemTraits = component.ItemTraits(itemtype=component.ItemType.NOEQUIP,
                                               apply_damage=2)
        self.ApplyInfo = component.ApplyInfo.DIRECTION

    def on_apply(self,
                 cmd,
                 parent,
                 messager,
                 animator,
                 row, col, z,
                 generator):
        messager.add_notif(self.LevelManager.currentz, 'Flames shoot out!', parent.pos())

        entitylayer = self.LevelManager.Levels[z].EntityLayer
        objr,objc = utility.find_last_position(cmd[0], row, col, entitylayer)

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
                                   fg=color.COLOR.RED)
        animator.queueUp(self.LevelManager, anim)

        # deal damage
        for victim in entitylayer[objr][objc]:
            if hasattr(parent, 'Combat'):
                parent.Combat.deal_damage(parent,
                                          self.LevelManager,
                                          animator,
                                          messager,
                                          victim,
                                          self.ItemTraits.apply_damage,
                                          component.DamageType.FIRE,
                                          self.RNG)
        return True


