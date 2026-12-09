import pygame
from circleshape import CircleShape
from camera import camera
from hit import Hit, HitOutcome, HitResult
from constants import WORMRAGE_MULT
from interactable import InteractableMixin


class WormSegment(CircleShape):
    # a single circle owned by spaceworm (not added to global sprite group)
    def __init__(self, x: float, y: float, radius: float):
        self.position = pygame.Vector2(x, y)
        self.velocity = pygame.Vector2(0, 0)
        self.radius = radius


class SpaceWorm(CircleShape):
    # reusable segmented work class. can be small (baby/horde) or huge (boss)

    def __init__(self, x, y, head_radius = 14, segment_count = 4, spacing = 16, max_health = 10, color = (120, 255, 160)):
        super().__init__(x, y, head_radius)
        self.max_health = max_health
        self.health = max_health
        self.color = color
        self.spacing = spacing
        self.invulnerable = False
        self.points = 30

        self.segments: list[WormSegment] = []
        for i in range(segment_count):
            # taper the tail
            taper = max(0.45, 1.0 - (i / max(1, segment_count)) * 0.5)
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
        dir_norm = direction.normalize()
        self.velocity = dir_norm * speed

        # line up all segments
        for i, seg in enumerate(self.segments):
            seg.position = start_pos - dir_norm * (i * self.spacing)


    def update(self, dt, *args):
        self.move_along(dt)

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

    def draw(self, screen):
        # draw tail to head so the head renders on top
        for i in range(len(self.segments) - 1, -1, -1):
            seg = self.segments[i]
            screen_pos = camera.world_to_screen(seg.position)
            radius = max(2, int(seg.radius * camera.zoom))
            pygame.draw.circle(screen, self.color, (int(screen_pos.x), int(screen_pos.y)), radius, 2)

class AllyWorm(InteractableMixin, SpaceWorm):
    def __init__(self, x, y):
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
        )

class BossWorm(SpaceWorm):
    # massive boss variant
    def __init__(self, x: float, y: float):
        super().__init__(
            x=x,
            y=y,
            head_radius = 34,
            segment_count = 24,   # Long enough to span the screen
            spacing = 36,
            max_health = 100.0,
            color = (255, 80, 110),
        )
        self.points = 2500
        self.enraged = False

        self.intro_done = True
        self.done = True
    
    def intro_anim(self, dt):
        pass

    def death_anim(self, dt):
        pass

    def enrage(self):
        if not self.enraged:
            self.enraged = True
            self.color = (255, 30, 30)
            self.velocity *= WORMRAGE_MULT