from hit import HitResult, HitOutcome, HitKind, Hit
from camera import camera
from world import world
import pygame
from circleshape import CircleShape
from constants import ASTEROID_SCORES, ASTEROID_HEALTHS, ASTEROID_KINDS, ASTEROID_MASS_EXPONENT, ASTEROID_MAX_RADIUS, ASTEROID_MAX_SPEED, ASTEROID_MIN_RADIUS, ASTEROID_SIZES, ASTEROID_SPAWN_RATE_SCALE, ASTEROID_SPAWN_RATE_SECONDS, ASTEROID_SPAWN_SCALE_TIMER, ASTEROID_SPAWN_TIERS, ASTEROID_SPIN_RANGE, ASTEROID_SPRITE_SCALE, LINE_WIDTH, FORCE_SCALE, SCRAP_DROP_CHANCE, ASTEROID_CONTACT_DAMAGE, RARE_DROP_TABLE, SCRAP_DROP_TABLES
from logger import log_event
import random
from upgrades import Upgrade
from pickups import Pickup
from enum import Enum, auto


class Attribute(Enum):
    METAL = auto()
    GLASS = auto()

class Asteroid(CircleShape):

    # class level container populated in main()
    sprites = {}
    # the death cause that will be displayed in run details
    death_label = "Crushed by an Assroid"
    counts_as_asteroid = True

    def __init__(self, x: float, y: float, tier: int, attribute = None, damage_mult: float = None) -> None:
        super().__init__(x, y, ASTEROID_SIZES[tier])
        self.tier = tier
        self.damage_mult = damage_mult

        self.health = ASTEROID_HEALTHS[tier]
        self.angle = random.uniform(0, 360)
        self.spin = random.uniform(-ASTEROID_SPIN_RANGE, ASTEROID_SPIN_RANGE)

        sprite_pool = Asteroid.sprites.get(self.tier)

        self.already_hit = set()
        self.attribute = attribute


        if sprite_pool:
            self.image = random.choice(sprite_pool)
        else:
            self.image = None


    def draw(self, screen):
        # skip drawing when completely off-screen
        if not camera.visible(self.position, self.radius):
            return
        
        if self.image is None:
            pygame.draw.circle(
                screen, "white",
                camera.world_to_screen(self.position),   # where
                self.radius * camera.zoom,                # how big
                camera.line(LINE_WIDTH),                  # line thickness
            )
            return

        size = int(max(1, self.image.get_width() * ASTEROID_SPRITE_SCALE * camera.zoom))

        
        scaled = pygame.transform.scale(self.image, (size, size))
        rotated = pygame.transform.rotate(scaled, self.angle)
        rect = rotated.get_rect(center = camera.world_to_screen(self.position))
        screen.blit(rotated, rect)



    def update(self, dt):
        self.angle += self.spin * dt
        self.position += self.velocity * dt
        # cleanup: delete asteroids that drift far outside the world.
        # the margin must be bigger than the spawn offset (ASTEROID_MAX_RADIUS),
        # or asteroids would be deleted the moment they spawn.
        m = ASTEROID_MAX_RADIUS * 2
        if not (-m < self.position.x < world.width + m
                and -m < self.position.y < world.height + m):
            self.kill()

    def check_upgrade_drop(self):
        # helper to spawn pickup according to asteroid tier
        if random.random() < SCRAP_DROP_CHANCE[self.tier]:
            Pickup(self.position.x, self.position.y, "SCRAP", SCRAP_DROP_TABLES[self.tier])

    def split(self):
        if not self.alive():
            return
        self.kill()
        old_radius = self.radius
        if self.radius <= ASTEROID_MIN_RADIUS:
            return
        else:
            log_event("asteroid_split")
            x, y = self.position
            random_angle = random.uniform(20, 50)
            new_vector1 = self.velocity.rotate(random_angle)
            new_vector2 = self.velocity.rotate(-random_angle)
            new_radius = old_radius - ASTEROID_MIN_RADIUS
            new_1 = Asteroid(x, y, new_radius)
            new_2 = Asteroid(x, y, new_radius)
            new_1.velocity = new_vector1 * 1.2
            new_2.velocity = new_vector2 * 1.2


    def fragment(self, tiers, hit, strength):
        new_tier = self.tier - tiers
        new_spawns = []
        if tiers <= 0:
            return new_spawns
        if new_tier >= 0:
            x, y = self.position
            log_event("asteroid_fragmented")
            for _ in range(2 ** tiers):
                random_angle = random.uniform(-50, 50)
                fragment = Asteroid(x, y, new_tier, damage_mult = self.damage_mult)
                fragment.velocity = self.velocity.rotate(random_angle) * 1.2
                fragment.apply_force(hit, strength)
                new_spawns.append(fragment)
        return new_spawns

    def take_shot(self, hit):
        self.health -= hit.damage
        if self.health > 0:
            return HitResult(HitOutcome.CHIPPED)

        self.check_upgrade_drop()
        self.kill()


        strength = hit.force_at(self.position)
        fragments = self.fragment(hit.breakage, hit, strength)
        return HitResult(HitOutcome.DESTROYED, points = ASTEROID_SCORES[self.tier], spawned = fragments)

    def take_laser(self, hit):
        new_tier = self.tier - hit.breakage
        if new_tier < 0:
            # inputting upgrade check 
            self.check_upgrade_drop()
            self.kill()
            return HitResult(HitOutcome.DESTROYED, points = ASTEROID_SCORES[self.tier])
        if new_tier >= 0:
            # upgrade check so even chippied big asteroids have a chance to drop
            self.check_upgrade_drop()

            new_points = ASTEROID_SCORES[self.tier] - ASTEROID_SCORES[new_tier]
            strength = hit.force_at(self.position)
            self.tier = new_tier

            # select random sprite for new size
            sprite_pool = Asteroid.sprites.get(self.tier)
            if sprite_pool:
                self.image = random.choice(sprite_pool)
            else:
                self.image = None


            self.radius = ASTEROID_SIZES[new_tier]
            self.apply_force(hit, strength)
            self.health = min(self.health, ASTEROID_HEALTHS[new_tier])
            return HitResult(HitOutcome.SHRUNK, points = new_points)

    def take_blast(self, hit):
        new_tier = max(0, self.tier - hit.breakage)
        tiers = self.tier - new_tier
        # inputting upgrade check
        self.check_upgrade_drop()
        self.kill()
        strength = hit.force_at(self.position)
        fragments = self.fragment(tiers, hit, strength)
        return HitResult(HitOutcome.DESTROYED, points = ASTEROID_SCORES[self.tier], spawned = fragments)


    def take_hit(self, hit):
        if not self.alive():
            return HitResult(HitOutcome.NOTHING)

        if hit.kind is HitKind.SHOT:
            return self.take_shot(hit)

        if hit.kind is HitKind.LASER:
            return self.take_laser(hit)

        if hit.kind is HitKind.BLAST:
            return self.take_blast(hit)

        return HitResult(HitOutcome.NOTHING)


    def apply_force(self, hit, strength):
        # apply force to asteroid's velocity
        if not self.alive():
            return
        if hit.direction is None and hit.origin is None:
            return
        if hit.direction is not None:
            direction = hit.direction
        else:
            direction = self.position - hit.origin
        mass = self.radius ** ASTEROID_MASS_EXPONENT
        if direction.length_squared() == 0:
            return
        self.velocity += direction.normalize() * strength * FORCE_SCALE / mass
        self.velocity = self.velocity.clamp_magnitude(0, ASTEROID_MAX_SPEED)

    # hit logic for asteroids
    def make_hit(self):
        return Hit(
            kind = HitKind.CONTACT,
            damage = ASTEROID_CONTACT_DAMAGE[self.tier] * self.damage_mult,
            force = 0,
            breakage = 0,
        )

    def register_hit(self, target, result):
        pass

