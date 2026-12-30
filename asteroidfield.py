import random
from collections.abc import Callable
from world import world
import pygame
from asteroid import Asteroid
from constants import *
from enum import Enum, auto
from typing import TypeAlias

Edge: TypeAlias = tuple[pygame.Vector2, Callable[[float], pygame.Vector2]]


class SpawnMode(Enum):
    DEFAULT = auto()
    BELT = auto()
    GROUP = auto()
    COMET = auto()
    CALM = auto()
    

class AsteroidField(pygame.sprite.Sprite):

    containers: pygame.sprite.Group

    edges: list[Edge] = [
        (
            pygame.Vector2(1, 0),
            lambda y: pygame.Vector2(-ASTEROID_MAX_RADIUS, y * world.height),  # ASTERoid_MAX_RADIUS works now but will need to be adjusted when we add bigger asteroids
        ),
        (
            pygame.Vector2(-1, 0),
            lambda y: pygame.Vector2(
                world.width + ASTEROID_MAX_RADIUS, y * world.height
            ),
        ),
        (
            pygame.Vector2(0, 1),
            lambda x: pygame.Vector2(x * world.width, -ASTEROID_MAX_RADIUS),
        ),
        (
            pygame.Vector2(0, -1),
            lambda x: pygame.Vector2(
                x * world.width, world.height + ASTEROID_MAX_RADIUS
            ),
        ),
    ]

    def __init__(self) -> None:
        pygame.sprite.Sprite.__init__(self, self.containers)
        self.spawn_timer = 0.0
        self.spawn_rate_timer = 0.0
        self.spawn_rate = ASTEROID_SPAWN_RATE_SECONDS
        self.active = True
        self.intesity = 1.0
        self.speed_mult = 1.0

        # spawn state 
        self.mode = SpawnMode.DEFAULT

        # lane parameters for belt state
        self.belt_edge: Edge = self.edges[0]
        self.belt_lane: float = 0.5
        self.belt_angle: float = 0.0

        # flag for field changing field spawn mode
        self.dynamic_enabled = False
        self.mode_timer = 0.0
        self.encounter_pending = False

        self.calm_wait_timer = None

    def enable_dynamic_modes(self) -> None:
        self.dynamic_enabled = True
        self.roll_next_mode()

    def get_damage_mult(self):
        # 25% damage increase per 0.1 intensity capped at 3x
        return min(1.0 + (self.intesity - 1.0) * 2.5, 3.0)

    def consume_encounter(self) -> bool:
        if self.encounter_pending:
            self.encounter_pending = False
            return True
        return False

    def spawn(
        self, tier: int, position: pygame.Vector2, velocity: pygame.Vector2) -> None:
        asteroid = Asteroid(position.x, position.y, tier, damage_mult = self.get_damage_mult())
        asteroid.velocity = velocity

    def set_mode(self, new_mode: SpawnMode) -> None:
        # reset pending flag
        if self.mode is SpawnMode.CALM:
            self.encounter_pending = False
        self.mode = new_mode
        self.spawn_timer = 0.0

        if new_mode is SpawnMode.BELT:
            self.belt_edge = random.choice(self.edges)
            self.belt_lane = random.uniform(0.2, 0.8)
            self.belt_angle = random.randint(-15, 15)
            self.mode_timer = random.uniform(8.0, 12.0)

        elif new_mode is SpawnMode.GROUP:
            amount = random.randint(2, 4)
            intensity_scale = (self.intesity - 1) // 0.1
            for i in range(amount + int(intensity_scale)):
                self._spawn_group_pocket()
            self.mode_timer = random.uniform(8.0, 11.0)

        elif new_mode is SpawnMode.COMET:
            self.mode_timer = random.uniform(7.0, 10.0)

        elif new_mode is SpawnMode.DEFAULT:
            self.mode_timer = random.uniform(9.0, 13.0)

        elif new_mode is SpawnMode.CALM:
            # Stop cycling Hold CALM and flag main.py to trigger an encounter
            self.intesity += 0.1
            self.encounter_pending = True
            self.mode_timer = random.uniform(4.0, 6.0)
            self.calm_wait_timer = 15.0     # safety to stop soft lock


    def roll_next_mode(self):
        # iclude calm in pool but can adjust probability with others
        pool = [
            SpawnMode.DEFAULT,
            SpawnMode.BELT,
            SpawnMode.BELT,
            SpawnMode.BELT,
            SpawnMode.GROUP,
            SpawnMode.GROUP,
            SpawnMode.COMET,
            SpawnMode.COMET,
            SpawnMode.COMET,
            SpawnMode.CALM,
        ]
        choices = [m for m in pool if m is not self.mode]
        picked = random.choice(choices)
        self.set_mode(picked)
        return picked

    def set_random_mode(self, exclude_current: bool = True) -> SpawnMode:
        choices = [m for m in SpawnMode if m is not SpawnMode.CALM]
        if exclude_current and len(choices) > 1:
            choices = [m for m in choices if m is not self.mode]
        picked = random.choice(choices)
        self.set_mode(picked)
        return picked

    def update(self, dt: float, player = None, asteroids = None) -> None:
        if not self.active:
            return

        
        if player and player.levels["ABILITY"] > 0 and player.levels["LASER"] > 0:
            self.spawn_rate_timer += dt
        if self.spawn_rate_timer > ASTEROID_SPAWN_SCALE_TIMER:
            self.spawn_rate_timer = 0
            self.spawn_rate = max(self.spawn_rate * ASTEROID_SPAWN_RATE_SCALE, 1.0)

            self.intesity += 0.1
            self.speed_mult = min(1.0 + (self.intesity - 1) * 0.25, 2.0)

        # Cycle through modes once enabled
        if self.dynamic_enabled:
            if self.mode is SpawnMode.CALM:
                self.calm_wait_timer -= dt
                # Only tick down the CALM breather timer once the arena is completely clear!
                if asteroids is None or len(asteroids) == 0 or self.calm_wait_timer <= 0:
                    self.mode_timer -= dt
                    if self.mode_timer <= 0:
                        self.roll_next_mode()
            else:
                self.mode_timer -= dt
                if self.mode_timer <= 0:
                    self.roll_next_mode()


        # Dispatch to active pattern
        self.spawn_timer += dt
        if self.mode is SpawnMode.DEFAULT:
            self._update_default()
        elif self.mode is SpawnMode.BELT:
            self._update_belt()
        elif self.mode is SpawnMode.COMET:
            self._update_comet()
        # CALM don't spawn continuously—they let the player clear space

    def _update_default(self) -> None:
        if self.spawn_timer > self.spawn_rate / world.scale:
            self.spawn_timer = 0.0
            edge = random.choice(self.edges)
            speed = int(random.randint(40, 100) * self.speed_mult)
            velocity = edge[0].rotate(random.randint(-30, 30)) * speed
            position = edge[1](random.uniform(0, 1))
            tier = random.randint(0, ASTEROID_SPAWN_TIERS - 1)
            self.spawn(tier, position, velocity)

    def _update_belt(self) -> None:
        # Fast stream of smaller/medium asteroids moving along the same corridor
        interval = max(0.45, (self.spawn_rate * 0.45) / world.scale)
        if self.spawn_timer > interval:
            self.spawn_timer = 0.0
            lane_jitter = random.uniform(-0.08, 0.08)
            t = max(0.05, min(0.95, self.belt_lane + lane_jitter))
            position = self.belt_edge[1](t)
            speed = int(random.randint(150, 250) * self.speed_mult)
            velocity = self.belt_edge[0].rotate(self.belt_angle) * speed
            tier = random.randint(0, max(0, ASTEROID_SPAWN_TIERS - 2))
            self.spawn(tier, position, velocity)

    def _spawn_group_pocket(self) -> None:
        # Spawns 4–10 asteroids tightly grouped around a single entry point
        edge = random.choice(self.edges)
        anchor_pos = edge[1](random.uniform(0.15, 0.85))
        base_vel = edge[0].rotate(random.randint(-25, 25)) * random.randint(55, 85)

        for _ in range(random.randint(4, 10)):
            offset = pygame.Vector2(random.uniform(-70, 70), random.uniform(-70, 70))
            vel_jitter = base_vel.rotate(random.uniform(-8, 8)) * random.uniform(0.9, 1.1)
            tier = random.randint(0, ASTEROID_SPAWN_TIERS - 1)
            self.spawn(tier, anchor_pos + offset, vel_jitter)

    def _update_comet(self) -> None:
        # Fires a single blazing-fast asteroid every 1.4 seconds
        if self.spawn_timer > 1.4:
            self.spawn_timer = 0.0
            edge = random.choice(self.edges)
            position = edge[1](random.uniform(0.1, 0.9))
            speed = int(random.randint(260, 340) * self.speed_mult)
            velocity = edge[0].rotate(random.randint(-12, 12)) * speed
            tier = random.randint(0, ASTEROID_SPAWN_TIERS - 1)
            self.spawn(tier, position, velocity)