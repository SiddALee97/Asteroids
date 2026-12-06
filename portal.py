import random
import pygame
from circleshape import CircleShape
from constants import PORTAL_RADIUS, PORTAL_LIFETIME, PORTAL_COOLDOWN
from world import world
from camera import camera
from interactable import InteractableMixin  
from states import GameState




class Portal(InteractableMixin, CircleShape):
    def __init__(self, x, y):
        super().__init__(x, y, PORTAL_RADIUS)
        self.lifetime = PORTAL_LIFETIME
        self.age = 0.0
        self.cooldown = 0.0
        self.color = (255, 0, 255)  # magenta for visibility temporarily and for hit box
        self.velocity = pygame.Vector2(0, 1).rotate(random.uniform(0, 360)) * 10
        self.position = pygame.Vector2(x, y)

        self.interact_radius = 30

    def update(self, dt):
        self.age += dt
        if self.age >= self.lifetime:
            self.kill()  # remove the portal from the game
            

        if self.cooldown > 0:
            self.cooldown -= dt

        self.position += self.velocity * dt
        world.pull_inside(self, dt, margin=150, strength=3)

    def draw(self, screen):
        screen_pos = camera.world_to_screen(self.position)
        pygame.draw.circle(screen, self.color, (int(screen_pos.x), int(screen_pos.y)), int(self.radius * camera.zoom), 2)

    def on_interact(self, game):
        print("confirmed interact")
        return GameState.BOSS_CHOICE