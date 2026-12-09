import random
from collections.abc import Callable
from world import world
import pygame
from asteroid import Asteroid
from constants import *

Edge = tuple[pygame.Vector2, Callable[[float], pygame.Vector2]]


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


    def spawn(
        self, tier: int, position: pygame.Vector2, velocity: pygame.Vector2
    ) -> None:
        asteroid = Asteroid(position.x, position.y, tier)
        asteroid.velocity = velocity

    def update(self, dt: float, player = None) -> None:
        if self.active:    
            self.spawn_timer += dt
            if player and player.levels["ABILITY"] > 0 and player.levels["LASER"] > 0:
                self.spawn_rate_timer += dt
            if self.spawn_timer > self.spawn_rate / world.scale:
                self.spawn_timer = 0

                # spawn a new asteroid at a random edge
                edge = random.choice(self.edges)
                speed = random.randint(40, 100)
                velocity = edge[0] * speed
                velocity = velocity.rotate(random.randint(-30, 30))
                position = edge[1](random.uniform(0, 1))
                tier = random.randint(0, ASTEROID_SPAWN_TIERS - 1)
                self.spawn(tier, position, velocity)
            if self.spawn_rate_timer > ASTEROID_SPAWN_SCALE_TIMER:
                self.spawn_rate_timer = 0
                self.spawn_rate = max(self.spawn_rate * ASTEROID_SPAWN_RATE_SCALE, 1.0)

            
