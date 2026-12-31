import pygame
import math
import random
from world import world
from camera import camera
from states import GameState
from circleshape import CircleShape
from interactable import InteractableMixin
from constants import DERELICT_SHIP_RADIUS, DERELICT_LIFETIME


class DerelictShip(InteractableMixin, CircleShape):

    def __init__(self):
        r = DERELICT_SHIP_RADIUS
        x, y = random.choice([
            (-r, random.uniform(0, world.height)),                 # left
            (world.width + r, random.uniform(0, world.height)),    # right
            (random.uniform(0, world.width), -r),                  # top
            (random.uniform(0, world.width), world.height + r),    # bottom
        ])
        super().__init__(x, y, r)


        self.lifetime = DERELICT_LIFETIME
        self.age = 0.0
        self.color = "green"

        self.velocity = pygame.Vector2(0, 0)
        self.target = pygame.Vector2(world.width / 2, world.height / 2)
        self.arrived = False
        self.can_interact = False

        self.interact_radius = 60

        self.frames = DerelictShip.anim_frames
        self.anim_frame = 0
        self.anim_timer = 0.0
        self.anim_fps = 10

    def on_interact(self, player):
        return GameState.DERELICT_CHOICE

    def update(self, dt):
        self.anim_timer += dt
        # int(timer * fps) counts total frames elapsed; % len(frames) wraps it back to 0!
        if self.frames:
            self.anim_frame = int(self.anim_timer * self.anim_fps) % len(self.frames)

        if not self.arrived:
            self.drift_to_target(dt)
        else:
            self.age += dt
            if self.age >= self.lifetime:
                self.kill()

    def drift_to_target(self, dt):
        to_target = self.target - self.position
        distance = to_target.length()

        max_speed = 110         
        min_speed = 40          # stops it crawling too slow at the end
        slow_radius = 200       # starts braking this far away from target

        speed = max(min_speed, max_speed * min(1, distance / slow_radius))

        if distance <= speed * dt:      # would reach or pass it this frame
            self.position = pygame.Vector2(self.target)
            self.velocity = pygame.Vector2(0, 0)
            self.arrived = True
            self.can_interact = True
            return

        self.velocity = to_target / distance * speed
        self.position += self.velocity * dt

    def draw(self, screen):
        screen_pos = camera.world_to_screen(self.position)
        pygame.draw.circle(screen, self.color, (int(screen_pos.x), int(screen_pos.y)), int(self.radius * camera.zoom), 2)