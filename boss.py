from enum import Enum, auto
from tutorial import STEPS
import audio
import pygame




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

        self.ally = None
        self.boss = None
        self.attack_step = None
        self.resolve_started = False


        self.phase = None
        self.phase_timer = 0.0

        self.result = None

    @property
    def active(self):
        return self.phase is not None

    def start(self, player, ally, boss):
        self.player = player
        self.ally = ally
        self.boss = boss
        self.change_phase(BossPhase.INSPECT)
        

    def end(self):
        self.boss = None
        self.phase = None
        self.ally = None
        self.phase_timer = 0.0
        self.camera.fit_world()
        audio.play_music(audio.game_playlist, loop = False, fade_seconds = 1.5)

    def change_phase(self, new_phase):
        self.phase = new_phase
        self.phase_timer = 0.0

        # audio changes for phases
        if new_phase is BossPhase.FIGHT:      
            audio.play_music(audio.boss_playlist, loop = True, fade_seconds = 0.3)             # change music to boss fight
        elif new_phase is BossPhase.RESOLVE:                         # 0.4s drop off as boss dies
            audio.play_music(audio.resolve_playlist, loop = True, fade_seconds = 1.0)

        if new_phase is BossPhase.RESOLVE:
            self.resolve_started = False

            # lock player input for cutscenes and animations
        if self.player is not None:
            self.player.input_locked = (new_phase in (BossPhase.INITIATE, BossPhase.OUTRO))                
        if self.ally is not None:
            self.ally.can_interact = (new_phase in (BossPhase.INSPECT, BossPhase.RESOLVE))

        if new_phase is BossPhase.OUTRO:
            pass


    
    def can_interact(self):
        valid_phase = self.phase in (BossPhase.INSPECT, BossPhase.RESOLVE)
        return (
            valid_phase
            and self.ally is not None
            and self.ally.health > 0
            and self.ally.player_in_range
        )

    def interact(self):
        if not self.can_interact():
            return
        if self.phase is BossPhase.INSPECT:
            self.change_phase(BossPhase.INITIATE)
        elif self.phase is BossPhase.RESOLVE and self.result is None:
            self.result = "saved"
            self.change_phase(BossPhase.OUTRO)


    def update(self, dt):
        if not self.active or self.sequence.active:
            return

        if self.phase is BossPhase.INSPECT:
            if self.ally is not None:
                self.ally.check_proximity(self.player.position)
            self.update_inspect(dt)

            
        elif self.phase is BossPhase.INITIATE:
            # Boss intro animation and ToDo: boss namecard
            self.update_intro(dt)
            if self.boss.intro_done:
                self.change_phase(BossPhase.FIGHT)

        elif self.phase is BossPhase.FIGHT:
            self.phase_timer += dt
            self.update_fight(dt)   # delegates the fight to the subclass
            

            if self.boss.health <= 0:
                self.change_phase(BossPhase.RESOLVE)

        elif self.phase is BossPhase.RESOLVE:
            self.update_resolve(dt)


        elif self.phase is BossPhase.OUTRO:
            # wait for outro dialouge then clean up
            if not self.sequence.active:
                self.end()

    def update_fight(self, dt):
        # subclass overrides
        pass

    def update_intro(self, dt):
        # subclass overrides
        pass

    def update_inspect(self, dt):
        # subclass overrides
        pass

    def position_ally_for_resolve(self):
        pass

    def update_resolve(self, dt):
        # 1. Wait for boss death animation first
        if not self.boss.done:
            self.boss.death_anim(dt)
            return

        # 2. First frame after boss explodes: check if ally died during FIGHT
        if not self.resolve_started:
            self.resolve_started = True
            self.sequence.start(STEPS["boss_resolve"], self.player)

            if self.ally is None or self.ally.health <= 0:
                self.result = "collateral"
            else:
                # Ally survived the fight! Bring them in for the choice
                self.position_ally_for_resolve()
            return

        # 3. Once "boss_resolve" dialogue finishes (BossFight.update pauses above until it's done):
        # If result was already set to "collateral", go straight to OUTRO
        if self.result is not None:
            self.change_phase(BossPhase.OUTRO)
            return

        # 4. Player now has control: wait for either interact() or ally dying
        if self.ally is not None and self.ally.health > 0:
            self.ally.check_proximity(self.player.position)
            self.ally.idle_anim(dt)
        else:
            # Ally was alive when RESOLVE started, and just died now!
            self.result = "executed"
            self.change_phase(BossPhase.OUTRO)      

    def draw(self, screen):
        if not self.active or self.boss is None:
            return
        if self.ally is not None and self.ally.health > 0:
            self.ally.draw(screen)
            self.ally.draw_prompt(screen)
        if self.boss is not None and not getattr(self.boss, "done", False):
            self.boss.draw(screen)

    def outcome(self):
        pass
