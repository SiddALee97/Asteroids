from enum import Enum, auto
from spaceworm import SpaceWorm, BossWorm
from tutorial import STEPS
from constants import INTERACT_RANGE






class BossPhase(Enum):
    INSPECT = auto()
    INITIATE = auto()
    FIGHT = auto()
    RESOLVE = auto()
    OUTRO = auto()

class BossFight():
    def __init__(self, camera, sequence):
        self.camera = camera
        self.sequence = sequence
        self.player = None

        self.ally : SpaceWorm | None = None
        self.boss : BossWorm | None = None


        self.phase = None
        self.phase_timer = 0.0
        self.flags = {}                         # flags saved to use to generate next ship

    @property
    def active(self):
        return self.phase is not None

    def start(self, player, ally, boss):
        self.player = player
        self.ally = ally
        self.boss = boss
        self.flags = {"ally_died": False, "boss_died": False, "boss_first": None}
        self.change_phase(BossPhase.INSPECT)

    def end(self):
        self.boss = None
        self.phase = None
        self.phase_timer = 0.0
        self.camera.fit_world()

    def change_phase(self, new_phase):
        self.phase = new_phase
        self.phase_timer = 0.0
        self.ally.can_interact = (new_phase is BossPhase.INSPECT)
        if new_phase is BossPhase.INITIATE:
            self.sequence.start(STEPS["boss_contact"], self.player)
        elif new_phase is BossPhase.RESOLVE:
            self.sequence.start(STEPS["boss_resolve"], self.player)
        elif new_phase is BossPhase.OUTRO:
            self.sequence.start(STEPS["boss_outro" + self.outcome()], self.player)

    def can_interact(self):
        return (self.phase is BossPhase.INSPECT
                and self.ally is not None
                and self.ally.check_proximity(self.player.position))

    def interact(self):
        if self.can_interact():
            self.change_phase(BossPhase.INITIATE)

    def update(self, dt):
        if not self.active or self.sequence.active:
            return

        if self.phase is BossPhase.INSPECT:
            self.ally.check_proximity(self.player.position)

        if self.phase is BossPhase.INSPECT:
            # wait for dialouge and camera
            if self.sequence.active:
                self.change_phase(BossPhase.INITIATE)
            
        elif self.phase is BossPhase.INITIATE:
            # Boss intro animation and ToDo: boss namecard
            self.boss.intro_anim(dt)
            if self.boss.intro_done:
                self.change_phase(BossPhase.FIGHT)

        elif self.phase is BossPhase.FIGHT:
            self.phase_timer += dt
            self.boss.update(dt, self.phase_timer)

            if self.boss.health <= 0:
                self.change_phase(BossPhase.RESOLVE)

        elif self.phase is BossPhase.RESOLVE:
            # player makes their final choice and still has control before outro dialouge
            self.boss.death_anim(dt)
            if self.boss.done:
                self.change_phase(BossPhase.OUTRO)

        elif self.phase is BossPhase.OUTRO:
            # wait for outro dialouge then clean up
            if not self.sequence.active:
                self.end()


    def draw(self, screen):
        if not self.active or self.boss is None:
            return
        if self.ally is not None and self.ally.health > 0:
            self.ally.draw(screen)
            self.ally.draw_prompt(screen)
        if self.boss is not None:
            self.boss.draw(screen)

    def outcome(self):
        return "bossworm_outro"