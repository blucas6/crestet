import entity
import weapon
import armor
import inventory
import rune
import layer
import color
import typeid
import animation
import config
import component
import utility
import item
import logging
import ability
import brain

Logger = logging.getLogger(__name__)

class HillOrc(entity.Entity):
    difficulty = 1
    pack = 2
    packtype = ['HillOrc']
    def __init__(self):
        super().__init__(typeid=typeid.TID.HILLORC,
                         name='Hill Orc',
                         glyph='o',
                         layer=layer.Layer.MONSTER_LAYER,
                         size=entity.Size.MEDIUM,
                         fg=color.COLOR.BRIGHT_CYAN)
        self.Health = component.Health(health=12)
        self.eyes = 8
        self.xp = 4
        self.Brain = brain.OrcBrain(sightrange=self.eyes,
                                     blockinglayer=layer.Layer.MONSTER_LAYER)
        self.speed = entity.Speed.SLOW
        self.Combat = component.Combat()
        self.Inventory = inventory.Inventory(autopickuplist=['Short Sword'])

    def on_init(self, levelmanager, generator, rng, animator, messenger, menumanager, statemachine):
        args = [levelmanager, generator, rng, animator, messenger, menumanager, statemachine]
        super().on_init(*args)
        fist = ability.Fist()
        fist.on_init(*args)
        self.Inventory.equip(fist)

        if rng.randint(0,10) < 3:
            arm = armor.ChainMail()
            arm.on_init(*args)
            self.Inventory.equip(arm)

        if rng.randint(0,10) < 8:
            sword = weapon.ShortSword()
            sword.on_init(*args)
            self.Inventory.equip(sword)


class ForestOrc(entity.Entity):
    difficulty = 1
    pack = 2
    packtype = ['ForestOrc']
    def __init__(self):
        super().__init__(typeid=typeid.TID.FORESTORC,
                         name='Forest Orc',
                         glyph='o',
                         layer=layer.Layer.MONSTER_LAYER,
                         size=entity.Size.MEDIUM,
                         fg=color.COLOR.BRIGHT_GREEN)
        self.Health = component.Health(health=10)
        self.eyes = 8
        self.xp = 4
        self.Brain = brain.OrcBrain(sightrange=self.eyes,
                                     blockinglayer=layer.Layer.MONSTER_LAYER)
        self.speed = entity.Speed.SLOW
        self.Combat = component.Combat()
        self.Inventory = inventory.Inventory(autopickuplist=['Arrow', 'Short Sword'])


    def on_init(self, levelmanager, generator, rng, animator, messenger, menumanager, statemachine):
        args = [levelmanager, generator, rng, animator, messenger, menumanager, statemachine]
        super().on_init(*args)
        fist = ability.Fist()
        fist.on_init(*args)
        self.Inventory.equip(fist)

        arrows = rng.randint(3, 7)
        for _ in range(arrows):
            arrow = weapon.Arrow()
            arrow.on_init(*args)
            self.Inventory.collect(arrow)
        
        if rng.randint(0,10) < 3:
            arm = armor.Brigandine()
            arm.on_init(*args)
            self.Inventory.equip(arm)

        if rng.randint(0,10) < 7:
            bow = weapon.Bow()
            bow.on_init(*args)
            self.Inventory.equip(bow)

        if rng.randint(0,10) < 8:
            cudgel = weapon.Cudgel()
            cudgel.on_init(*args)
            self.Inventory.equip(cudgel)

class Wizard(entity.Entity):
    difficulty = 10
    def __init__(self):
        super().__init__(typeid=typeid.TID.WIZARD,
                         name='Wizard',
                         glyph='@',
                         layer=layer.Layer.MONSTER_LAYER,
                         size=entity.Size.MEDIUM,
                         fg=color.COLOR.PINK)
        self.Health = component.Health(health=config.WIZARD_HEALTH)
        self.eyes = config.WIZARD_SIGHTRANGE
        self.xp = config.WIZARD_XP
        self.Brain = brain.SpellCaster(sightrange=self.eyes,
                                     blockinglayer=layer.Layer.MONSTER_LAYER)
        self.speed = entity.Speed.SLOW
        self.Combat = component.Combat()
        self.Inventory = inventory.Inventory(autopickuplist=['Rune'])

    def on_init(self, levelmanager, generator, rng, animator, messenger, menumanager, statemachine):
        args = [levelmanager, generator, rng, animator, messenger, menumanager, statemachine]
        super().on_init(*args)

        for _ in range(self.RNG.randint(5,8)):
            self.Inventory.SpellLibrary.use_rune(rune.MagicRune(), self.RNG)
        for _ in range(self.RNG.randint(4,8)):
            mrune = rune.MagicRune()
            mrune.on_init(*args)
            self.Inventory.collect(mrune)

        fist = ability.Fist()
        fist.on_init(*args)
        self.Inventory.equip(fist)
        staff = weapon.Staff()
        staff.on_init(*args)
        self.Inventory.equip(staff)

class Elf(entity.Entity):
    difficulty = 3
    pack = 2
    packtype = ['Elf']
    def __init__(self):
        super().__init__(typeid=typeid.TID.ELF,
                         name='Elf',
                         glyph='e',
                         layer=layer.Layer.MONSTER_LAYER,
                         size=entity.Size.MEDIUM,
                         fg=color.COLOR.CYAN)
        self.Health = component.Health(health=config.ELF_HEALTH)
        self.eyes = config.ELF_SIGHTRANGE
        self.xp = config.ELF_XP
        self.Brain = brain.TroopBrain(sightrange=self.eyes,
                                     blockinglayer=layer.Layer.MONSTER_LAYER,
                                     ally=typeid.TID.ELF)
        self.speed = entity.Speed.SLOW
        self.Combat = component.Combat()
        self.Inventory = inventory.Inventory()

    def on_init(self, levelmanager, generator, rng, animator, messenger, menumanager, statemachine):
        args = [levelmanager, generator, rng, animator, messenger, menumanager, statemachine]
        super().on_init(*args)
        fist = ability.Fist()
        fist.on_init(*args)
        self.Inventory.equip(fist)
        for _ in range(rng.randint(10,18)):
            arrow = weapon.Arrow()
            arrow.on_init(*args)
            self.Inventory.collect(arrow)
        if rng.randint(1,10) <= 9:
            bow = weapon.Bow()
            bow.on_init(*args)
            self.Inventory.equip(bow)

class GoblinLeader(entity.Entity):
    difficulty = 4
    pack = 2
    packtype = ['Goblin']
    def __init__(self):
        super().__init__(typeid=typeid.TID.GOBLINLEADER,
                         name='Goblin Leader',
                         glyph='G',
                         layer=layer.Layer.MONSTER_LAYER,
                         size=entity.Size.MEDIUM,
                         fg=color.COLOR.GREEN)
        self.Health = component.Health(health=config.GOBLINLEADER_HEALTH)
        self.eyes = config.GOBLINLEADER_SIGHTRANGE
        self.xp = config.GOBLINLEADER_XP
        self.Brain = brain.SimpleBrain(sightrange=self.eyes,
                                     blockinglayer=layer.Layer.MONSTER_LAYER)
        self.speed = entity.Speed.SLOW
        self.Combat = component.Combat()
        self.Inventory = inventory.Inventory()

    def on_init(self, levelmanager, generator, rng, animator, messenger, menumanager, statemachine):
        args = [levelmanager, generator, rng, animator, messenger, menumanager, statemachine]
        super().on_init(*args)
        claw = ability.Claw()
        claw.on_init(*args)
        self.Inventory.equip(claw)
        if self.RNG.randint(0,1):
            ssword = weapon.ShortSword()
            ssword.on_init(*args)
            self.Inventory.equip(ssword)

class Snail(entity.Entity):
    difficulty = 4
    def __init__(self):
        super().__init__(typeid=typeid.TID.SNAIL,
                         name='Snail',
                         glyph='s',
                         layer=layer.Layer.MONSTER_LAYER,
                         size=entity.Size.MEDIUM,
                         fg=color.COLOR.GREY)
        self.Health = component.Health(health=config.SNAIL_HEALTH)
        self.eyes = config.SNAIL_SIGHTRANGE
        self.xp = config.SNAIL_XP
        self.Brain = brain.SimpleBrain(sightrange=self.eyes,
                                     blockinglayer=layer.Layer.MONSTER_LAYER)
        self.speed = entity.Speed.CRAWLING
        self.Combat = component.Combat()
        self.Inventory = inventory.Inventory(hands=0)
        self.Body = component.Body(item.Corpse(),
                                   self.fg,
                                   self.name,
                                   item.SnailShell(),
                                   50)

    def on_init(self, levelmanager, generator, rng, animator, messenger, menumanager, statemachine):
        args = [levelmanager, generator, rng, animator, messenger, menumanager, statemachine]
        super().on_init(*args)
        lick = ability.Lick()
        lick.on_init(*args)
        self.Inventory.equip(lick)

class Lynx(entity.Entity):
    difficulty = 4
    def __init__(self):
        super().__init__(typeid=typeid.TID.LYNX,
                         name='Lynx',
                         glyph='f',
                         layer=layer.Layer.MONSTER_LAYER,
                         size=entity.Size.MEDIUM,
                         fg=color.COLOR.RED)
        self.Health = component.Health(health=config.LYNX_HEALTH)
        self.eyes = config.LYNX_SIGHTRANGE
        self.xp = config.LYNX_XP
        self.Brain = brain.SimpleBrain(sightrange=self.eyes,
                                     blockinglayer=layer.Layer.MONSTER_LAYER)
        self.speed = entity.Speed.AVERAGE
        self.Combat = component.Combat()
        self.Combat.evade = 20
        self.Inventory = inventory.Inventory(hands=0)
        self.Body = component.Body(item.Corpse(), self.fg, self.name)

    def on_init(self, levelmanager, generator, rng, animator, messenger, menumanager, statemachine):
        args = [levelmanager, generator, rng, animator, messenger, menumanager, statemachine]
        super().on_init(*args)
        pounce = ability.Pounce()
        pounce.on_init(*args)
        self.Inventory.equip(pounce)

class Raven(entity.Entity):
    difficulty = 3
    def __init__(self):
        super().__init__(typeid=typeid.TID.RAVEN,
                         name='Raven',
                         glyph='r',
                         layer=layer.Layer.MONSTER_LAYER,
                         size=entity.Size.SMALL,
                         fg=color.COLOR.BLUE)
        self.eyes = config.RAVEN_SIGHTRANGE
        self.Health = component.Health(health=config.RAVEN_HEALTH)
        self.Brain = brain.SimpleBrain(sightrange=self.eyes,
                                     blockinglayer=layer.Layer.MONSTER_LAYER)
        self.Combat = component.Combat()
        self.Inventory = inventory.Inventory(autopickuplist=['Seed'],
                                             hands=0)
        self.speed = entity.Speed.MEDIUM
        self.xp = config.RAVEN_XP

        self.Body = component.Body(item.Corpse(), self.fg, self.name)

    def on_init(self, levelmanager, generator, rng, animator, messenger, menumanager, statemachine):
        args = [levelmanager, generator, rng, animator, messenger, menumanager, statemachine]
        super().on_init(*args)
        peck = ability.Peck()
        peck.on_init(*args)
        self.Inventory.equip(peck)

class Goblin(entity.Entity):
    '''
    Goblin creature
    '''
    difficulty = 2
    def __init__(self):
        super().__init__(typeid=typeid.TID.GOBLIN,
                         name='Goblin',
                         glyph='g',
                         layer=layer.Layer.MONSTER_LAYER,
                         size=entity.Size.MEDIUM,
                         fg=color.COLOR.GREEN)
        self.eyes = config.GOBLIN_SIGHTRANGE
        self.Health = component.Health(health=config.GOBLIN_HEALTH)
        self.Brain = brain.PackBrain(sightrange=self.eyes,
                                     blockinglayer=layer.Layer.MONSTER_LAYER,
                                     pack_leader=typeid.TID.GOBLINLEADER)
        self.Combat = component.Combat()
        self.Inventory = inventory.Inventory(autopickuplist=['Dart'])
        self.speed = entity.Speed.SLOW
        self.xp = config.GOBLIN_XP
        self.Body = component.Body(item.Corpse(), self.fg, self.name)

    def on_init(self, levelmanager, generator, rng, animator, messenger, menumanager, statemachine):
        args = [levelmanager, generator, rng, animator, messenger, menumanager, statemachine]
        super().on_init(*args)
        claw = ability.Claw()
        claw.on_init(*args)
        self.Inventory.equip(claw)
        darts = rng.randint(3, 7)
        for _ in range(darts):
            dart = weapon.Dart()
            dart.on_init(*args)
            self.Inventory.collect(dart)
        
        if rng.randint(0,10) < 3:
            gambeson = armor.Gambeson()
            gambeson.on_init(*args)
            self.Inventory.equip(gambeson)

        if rng.randint(0,10) < 7:
            blowpipe = weapon.BlowPipe()
            blowpipe.on_init(*args)
            self.Inventory.equip(blowpipe)

class Human(entity.Entity):
    '''
    Human
    '''
    def __init__(self):
        super().__init__(typeid=typeid.TID.HUMAN,
                         name='Human',
                         glyph='@',
                         layer=layer.Layer.MONSTER_LAYER,
                         size=entity.Size.MEDIUM,
                         fg=color.COLOR.WHITE)
        self.Interact = component.Interact()

class Newt(entity.Entity):
    '''
    Newt creature
    '''
    difficulty = 1
    def __init__(self):
        super().__init__(typeid=typeid.TID.NEWT,
                         name='Newt',
                         glyph='n',
                         layer=layer.Layer.MONSTER_LAYER,
                         size=entity.Size.MEDIUM,
                         fg=color.COLOR.YELLOW)
        self.eyes = config.NEWT_SIGHTRANGE
        self.Health = component.Health(health=config.NEWT_HEALTH)
        self.Brain = brain.SimpleBrain(sightrange=self.eyes,
                                     blockinglayer=layer.Layer.MONSTER_LAYER)
        self.Inventory = inventory.Inventory(hands=0)
        self.speed = entity.Speed.VERY_SLOW
        self.xp = config.NEWT_XP
        self.Combat = component.Combat()
        self.Body = component.Body(item.Corpse(), self.fg, self.name)

    def on_init(self, levelmanager, generator, rng, animator, messenger, menumanager, statemachine):
        args = [levelmanager, generator, rng, animator, messenger, menumanager, statemachine]
        super().on_init(*args)
        bite = ability.Bite()
        bite.on_init(*args)
        self.Inventory.equip(bite)

class Jelly(entity.Entity):
    '''
    Floating jelly creature
    '''
    difficulty = 0
    def __init__(self):
        super().__init__(typeid=typeid.TID.JELLY,
                         name='Jelly',
                         glyph='j',
                         layer=layer.Layer.MONSTER_LAYER,
                         size=entity.Size.MEDIUM,
                         fg=color.COLOR.BLUE)
        self.Health = component.Health(health=config.JELLY_HEALTH)
        self.splashdamage = config.JELLY_SPLASHDMG
        self.xp = 2
        self.Combat = component.Combat()
        self.Combat.evade = 0

    def death(self):
        '''
        Generate the explosion on death
        '''
        super().death()
        self.Messenger.add_burst_message(self.LevelManager.currentz, self)
        # queue animation
        frames = []
        frames.append([
            ['','' ,''],
            ['','*',''],
            ['','' ,'']
        ])
        frames.append([
            ['/' ,'-', '\\'],
            ['|',' ' ,'|'],
            ['\\' ,'-', '/']
        ])
        delays = [config.EXPLOSION_ANIM_DELAY, config.EXPLOSION_ANIM_DELAY]
        origin = [self.row-1, self.col-1, self.z, self.idx]
        anim = animation.Animation(
            pos=origin,
            frames=frames, 
            delays=delays,
            fg=color.COLOR.BLUE)
        self.Animator.queueUp(self.LevelManager, anim)
        # spread damage
        points = utility.get_one_layer_pts((self.row,self.col),
                                           self.LevelManager.levelrows,
                                           self.LevelManager.levelcols)
        for point in points:
            ptrow = point[0]
            ptcol = point[1]
            # don't damage yourself
            if (ptrow,ptcol) == (self.row,self.col):
                continue
            for victim in self.LevelManager.Levels[self.z].EntityLayer[ptrow][ptcol]:
                self.Combat.deal_damage(self,
                                        self.LevelManager,
                                        self.Messenger,
                                        victim,
                                        self.splashdamage,
                                        inventory.DamageType.BLAST)
