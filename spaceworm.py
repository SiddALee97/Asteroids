import pygame
from circleshape import CircleShape
from camera import camera
from hit import Hit, HitOutcome, HitResult, HitKind
from constants import WORMRAGE_MULT, BOSS_WORM_SPEED, ALLY_SPEED, ALLY_TELE_DELAY
from interactable import InteractableMixin
import random
from boss import BossFight, BossPhase
import math
from tutorial import STEPS
import audio
from explosion import Explosion




class WormSegment(CircleShape):
    # a single circle owned by spaceworm (not added to global sprite group)
    def __init__(self, x: float, y: float, radius: float):
        self.position = pygame.Vector2(x, y)
        self.velocity = pygame.Vector2(0, 0)
        self.radius = radius


class SpaceWorm(CircleShape):
    # reusable segmented work class. can be small (baby/horde) or huge (boss)

    def __init__(self, x, y, head_radius = 14, segment_count = 4, spacing = 16, max_health = 10, color = (120, 255, 160), contact_damage = 3, contact_force = 100, world = None, **kwargs):
        super().__init__(x, y, head_radius, **kwargs)
        self.max_health = max_health
        self.health = max_health
        self.color = color
        self.spacing = spacing
        self.invulnerable = False
        self.points = 30

        self.already_hit = set()
        self.contact_damage = contact_damage      # pass into __init__ so allyworm and bossworm hit different
        self.contact_force = contact_force

        self.shiver_amount = 0.0

        self.segments: list[WormSegment] = []
        for i in range(segment_count):
            # taper the tail
            taper = max(0.45, 1.0 - (i / max(1, segment_count)) * 0.75)
            seg = WormSegment(x - i * spacing, y, head_radius * taper)
            self.segments.append(seg)

        

    def move_along(self, dt):
        # moves the head and pulls all segments smoothly behind
        self.position += self.velocity * dt
        self.segments[0].position.update(self.position)

        for i in range(1, len(self.segments)):
            prev = self.segments[i - 1]
            curr = self.segments[i]
            delta = prev.position - curr.position
            dist = delta.length()
            if dist > self.spacing and dist > 0:
                curr.position = prev.position - (delta / dist) * self.spacing

    def launch_charge(self, start_pos: pygame.Vector2, direction: pygame.Vector2, speed: float):
        # place the entire worm off screen along the charge line and launch
        self.position.update(start_pos)

        if direction.length_squared() > 0:
            dir_norm = direction.normalize()
        else:
            dir_norm = pygame.Vector(1, 0)

        self.velocity = dir_norm * speed

        # line up all segments
        for i, seg in enumerate(self.segments):
            seg.position = start_pos - dir_norm * (i * self.spacing)


    def update(self, dt, *args):
        pass

    def collides_with(self, other):
        # checks every segment
        return any(seg.collides_with(other) for seg in self.segments)

    def collides_with_player(self, player):
        # uses players triangle
        return any(player.collides_with(seg) for seg in self.segments)

    def take_hit(self, hit, hit_position: pygame.Vector2 | None = None) -> HitResult:
        if self.health <= 0:
            return HitResult(HitOutcome.NOTHING)
        if self.invulnerable:
            return HitResult(HitOutcome.BLOCKED)

        self.health -= hit.damage

        if self.health <= 0:
            self.health = 0
            self.kill()
            return HitResult(HitOutcome.DESTROYED, points = self.points)

        return HitResult(HitOutcome.CHIPPED)

    def make_hit(self) -> Hit:
        direction = self.velocity.normalize() if self.velocity.length() > 0 else pygame.Vector2(0, 0)
        return Hit(
            kind=HitKind.CONTACT,
            damage=self.contact_damage,
            force=self.contact_force,
            breakage=0,
            direction=direction,
            origin=self.position.copy(),
        )

    def register_hit(self, target, result: HitResult):
        # Worms don't disappear when hitting the player, so this can stay empty
        # trigger sfx or reaction here
        pass


    def draw(self, screen):
        # draw tail to head so the head renders on top
        for i in range(len(self.segments) - 1, -1, -1):
            seg = self.segments[i]
            if self.shiver_amount > 0:
                jitter = pygame.Vector2(
                    random.uniform(-self.shiver_amount, self.shiver_amount),
                    random.uniform(-self.shiver_amount, self.shiver_amount),
                )
            else:
                jitter = pygame.Vector2(0, 0)

            screen_pos = camera.world_to_screen(seg.position + jitter)
            radius = max(2, int(seg.radius * camera.zoom))
            pygame.draw.circle(screen, self.color, (int(screen_pos.x), int(screen_pos.y)), radius, 2)

class AllyWorm(InteractableMixin, SpaceWorm):
    def __init__(self, x, y, world):
        super().__init__(
            x = x,
            y = y,
            head_radius = 30,
            segment_count = 4,
            spacing = 25,
            max_health = 20,
            color = (120, 255, 160),
            interact_radius = 100,
            prompt_text = "[F] Inspect",
            world = world,
        )
        self.home_pos = pygame.Vector2(x, y)
        self.idle_timer = 0.0
        self.invulnerable = False


    def idle_anim(self, dt):
        self.idle_timer += dt
        # cycle every 6 seconds: 4s of figure 8 then 2s of tight coil
        cycle = self.idle_timer % 6   # modulo to cycle

        if cycle < 4.0:
            # gentle figure 8 slither around spawn spot
            offset_x = math.sin(self.idle_timer * 2.0) * 130
            offset_y = math.sin(self.idle_timer * 4.0) * 65
        else:
            # tight little coil in place
            offset_x = math.cos(self.idle_timer * 5.0) * 75
            offset_y = math.sin(self.idle_timer * 5.0) * 75

        target = self.home_pos + pygame.Vector2(offset_x, offset_y)
        self.velocity = (target - self.position) * 4.0
        self.move_along(dt)

class BossWorm(SpaceWorm):
    # massive boss variant
    def __init__(self, x: float, y: float, world):
        super().__init__(
            x=x,
            y=y,
            head_radius = 300,
            segment_count = 25,   # Long enough to span the screen
            spacing = 150,
            max_health = 500,
            color = (255, 206, 27),
            world = world,
            contact_damage = 6,
            contact_force = 500,
        )
        self.points = 2500
        self.enraged = False

        self.intro_done = True
        self.intro_timer = 0.0
        self.invulnerable = True    # don't let player melt boss as he animates
        self.done = False
        self.death_timer = 0.0
        self.explode_timer = 0.0
        self.screech_played = False

    def take_hit(self, hit, hit_position = None):
        # letting spaceworm class handle damage math but keep bossworm alive visually for death anim
        result = super().take_hit(hit, hit_position)
        if self.health <= 0:
            self.invulnerable = True
            self.velocity = pygame.Vector2(0, 0)
        return result

    def start_intro(self, world_width, world_height):
        self.intro_done = False
        self.intro_timer = 0.0
        self.invulnerable = True

        # start off left edge upper third 
        start_pos = pygame.Vector2(-350, world_height * 0.3)
        self.launch_charge(start_pos, pygame.Vector2(1, 0), speed = 950)
    
    def intro_anim(self, dt, world_width, world_height):
        self.intro_timer += dt

        # stop music
        audio.stop_music()

        if self.intro_timer < 2.0:
            # slither across screen in smooth sin wave
            wave_y = math.sin(self.intro_timer * 3.5) * 500         # intro timer times frequency than times the amplitude
            self.velocity = pygame.Vector2(950, wave_y)

        elif self.intro_timer < 3.0:
            # slow down and hover ToDo: add namecard after worm comes to a stop
            self.velocity *= 0.85

        else:
            # dash off the right edge of the screen to hide before fight starts
            self.velocity = pygame.Vector2(1600, -250)

            # once last tail segment clears the right border finish intro
            tail = self.segments[-1]
            if tail.position.x > world_width + 350:
                self.invulnerable = False
                self.intro_done = True

        self.move_along(dt)

    def death_anim(self, dt):
        if self.done:
            return

        self.death_timer += dt

        # 1. play screech sfx once at start of death
        if not self.screech_played:
            self.screech_played = True
            # ToDo: audio.play("assets/audio/sfx/bossworm_screech.wav")

        # 2. violent shiver effect  (ramps up from 6px to 24px)
        self.shiver_amount = min(24.0, 6.0 + self.death_timer * 12.0)

        # 3. after 1s of shaking, pop segments from tail to head every 0.05
        if self.death_timer >= 1.0:
            self.explode_timer += dt
            if self.explode_timer >= 0.05 and len(self.segments) > 1:
                self.explode_timer = 0.0
                popped_seg = self.segments.pop()   # ironic wording lol
                # ToDo: Explosion(popped_seg.position)
                Explosion(popped_seg.position, particles = 20)                

        # 4. once the head is left (or timer passes 2.5) finish with a big boom
        if len(self.segments) <= 1 and self.death_timer >= 2.2:
            # ToDo Explosion(self.position)
            Explosion(self.position, particles = 50)
            self.segments.clear()
            self.shiver_amount = 0.0
            self.kill()
            self.done = True

    def enrage(self):
        if not self.enraged:
            self.enraged = True
            self.color = (255, 30, 30)
            self.velocity *= WORMRAGE_MULT
            self.contact_damage = int(self.contact_damage * WORMRAGE_MULT)


class WormBossFight(BossFight):
    def __init__(self, camera, sequence, world):
        super().__init__(camera, sequence)
        self.world = world
        self.attack_step = "TELEGRAPH"
        self.step_timer = 0.0
        self.charge_start = pygame.Vector2(0, 0)
        self.charge_dir = pygame.Vector2(1, 0)

    def change_phase(self, new_phase):
        super().change_phase(new_phase)

        if new_phase is BossPhase.INITIATE:
            self.sequence.start(STEPS["boss_contact"], self.player)

        if new_phase is BossPhase.INITIATE:
            self.intro_lunge_triggered = False
            self.boss.start_intro(self.world.width, self.world.height)

        if new_phase is BossPhase.FIGHT:
            self.attack_step = "TELEGRAPH"
            self.step_timer = 0.0
            self._start_next_telegraph()

        if new_phase is BossPhase.RESOLVE:
            self.resolve_started = False

        if new_phase is BossPhase.OUTRO:
            pass

    def update_inspect(self, dt):
        if self.ally is not None and self.ally.health > 0:
            self.ally.idle_anim(dt)


    def update_intro(self, dt):
        self.boss.intro_anim(dt, self.world.width, self.world.height)

        if 2.6 <= self.boss.intro_timer < 3.0 and self.ally is not None:
            progress = (self.boss.intro_timer - 2.6) / 0.4
            self.ally.shiver_amount = progress * 8.0            # shivers intensify


        # trigger once at the exact moment the finishes pausing and lunges
        if self.boss.intro_timer >= 3.0 and not self.intro_lunge_triggered:
            self.intro_lunge_triggered = True

            # blink the ally away
            self._teleport_ally_away()      # also resets shiver amount to 0.0

            # aim player downward and force a dash out of boss path
            self.player.rotation = 0
            self.player.dash_cooldown = 0.0
            self.player.try_dash()

    def update_fight(self, dt):
        self.step_timer += dt

        if self.boss.health <= self.boss.max_health * 0.2 and not self.boss.enraged:
            self.boss.enrage()

        if self.attack_step == "TELEGRAPH":
            self.ally.move_along(dt)
            teleport_delay = ALLY_TELE_DELAY / 2 if self.boss.enraged else ALLY_TELE_DELAY
            time_left = teleport_delay - self.step_timer

            # ramp up shiver from 0 - 8 pixels during the final 0.4s before teleporting
            if 0 < time_left <= 0.4:
                self.ally.shiver_amount = (1.0 - (time_left / 0.4)) * 8.0
            else:
                self.ally.shiver_amount = 0.0

            if self.step_timer >= teleport_delay:
                self._teleport_ally_away()
                self._launch_boss_charge()
                self.attack_step = "CHARGE"
                self.step_timer = 0.0

        elif self.attack_step == "CHARGE":
            self.boss.move_along(dt)
            if self._boss_cleared_screen():
                self._start_next_telegraph()
                self.attack_step = "TELEGRAPH"
                self.step_timer = 0.0

    def update_resolve(self, dt):
        # 1. play death anim first
        if not self.boss.done:
            self.boss.death_anim(dt)
            return

        # 2. once boss finishes exploding, trigger crew dialogue and bring ally back
        if not self.resolve_started:
            self.resolve_started = True
            self.sequence.start(STEPS["boss_resolve"], self.player)    

            if self.ally is not None and self.ally.health > 0:
                center = pygame.Vector2(self.world.width * 0.5, self.world.height * 0.4)
                self.ally.home_pos = center.copy()
                self.ally.position.update(center)
                self.ally.invulnerable = False

                for i, seg in enumerate(self.ally.segments):
                    seg.position = center - pygame.Vector2(i * self.ally.spacing, 0)
                self.ally.can_interact = True
                self.ally.prompt_text = "[F] Approach"

            else:
                # ally already died during the fight - go straight to outro after dialouge
                self.flags["ally_died_first"] = True
            return

        # 2a (BossFight.update waits here until steps["boss_resolve"] is finished)
        if self.flags.get("ally_died_first"):
            self.change_phase(BossPhase.OUTRO)
            return

        # 2b (if execution beat just played move to outro now)
        if self.flags.get("ally_killed"):
            self.change_phase(BossPhase.OUTRO)
            return


        # 3. player has agency. ally idle animation while player either interacts or attacks
        if self.ally is not None and self.ally.health > 0:
            self.ally.check_proximity(self.player.position)
            self.ally.idle_anim(dt)
        else:
            # player kills ally during resolve
            self.flags["ally_killed"] = True
            self.change_phase(BossPhase.OUTRO)

    def outcome(self):
        if self.flags.get("ally_died_first"):
            return "allyworm_collateral"                          # killed ally during the fight
        elif self.flags.get("ally_killed"):
            return "allyworm_executed"                          # executed ally during resolve
        else:
            return "allyworm_saved"                          # spared ally and interacted
    
    def _pick_edge_line(self):
        margin = 60
        edge = random.choice(["TOP", "BOTTOM", "LEFT", "RIGHT"])

        if edge == "TOP":
            start = pygame.Vector2(random.uniform(0, self.world.width), -margin)
        elif edge == "BOTTOM":
            start = pygame.Vector2(random.uniform(0, self.world.width), self.world.height + margin)
        elif edge == "LEFT":
            start = pygame.Vector2(-margin, random.uniform(0, self.world.height))
        else:  # RIGHT
            start = pygame.Vector2(self.world.width + margin, random.uniform(0, self.world.height))

        # aim at player
        direction = self.player.position - start
        if direction.length() == 0:
            direction = pygame.Vector2(1, 0)   # fallback

        return start, direction.normalize()

    def _start_next_telegraph(self):
        # Pick a random edge and aim at the player's current position
        self.ally.invulnerable = False
        self.charge_start, self.charge_dir = self._pick_edge_line()

        
        speed = ALLY_SPEED * (WORMRAGE_MULT if self.boss.enraged else 1.0)
        self.ally.launch_charge(self.charge_start, self.charge_dir, speed)

    def _teleport_ally_away(self):
        # 1. Stop it from moving
        self.ally.velocity = pygame.Vector2(0, 0)
        
        # 2. Move its head and all segments far off-screen
        park_pos = pygame.Vector2(-2000, -2000)
        self.ally.position.update(park_pos)
        self.ally.invulnerable = True
        for seg in self.ally.segments:
            seg.position.update(park_pos)
        self.ally.shiver_amount = 0.0

    def _launch_boss_charge(self):
        speed = BOSS_WORM_SPEED * (WORMRAGE_MULT if self.boss.enraged else 1.0)
        
        # Uses the EXACT same start and direction the ally just used!
        self.boss.launch_charge(self.charge_start, self.charge_dir, speed)


    def _boss_cleared_screen(self):
        tail = self.boss.segments[-1]
        margin = 500

        # check if tail is outside arena bounds
        outside = (
            tail.position.x < -margin
            or tail.position.x > self.world.width + margin
            or tail.position.y < -margin
            or tail.position.y > self.world.height + margin
        )

        # also check if tail is moving away from center
        center = pygame.Vector2(self.world.width / 2, self.world.height / 2)
        moving_away = (tail.position - center).dot(self.boss.velocity) > 0 # (a positive dot product means the tail is past the center and heading outward, not still waiting outside the starting gate!)

        return outside and moving_away