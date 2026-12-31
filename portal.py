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
        self.color = (210, 201, 165)  # bg star color for animation
        self.velocity = pygame.Vector2(0, 1).rotate(random.uniform(0, 360)) * 10
        self.position = pygame.Vector2(x, y)

        self.interact_radius = 30

        self.frames = Portal.anim_frames
        self.anim_frame = 0
        self.anim_timer = 0.0
        self.anim_fps = 10

    def update(self, dt):
        self.age += dt
        self.anim_timer += dt
        # int(timer * fps) counts total frames elapsed; % len(frames) wraps it back to 0!
        self.anim_frame = int(self.anim_timer * self.anim_fps) % len(self.frames)

        if self.age >= self.lifetime:
            self.kill()  # remove the portal from the game
            

        if self.cooldown > 0:
            self.cooldown -= dt

        self.position += self.velocity * dt
        world.pull_inside(self, dt, margin=150, strength=3)

    def draw(self, screen):
        screen_pos = camera.world_to_screen(self.position)
        pygame.draw.circle(screen, self.color, (int(screen_pos.x), int(screen_pos.y)), int(self.radius * camera.zoom), 2)

        frame = self.frames[self.anim_frame]

        pos = camera.world_to_screen(self.position)
        portal_w = int(max(frame.get_width() * 2 * camera.zoom, 1))
        portal_h = int(max(frame.get_height() * 2 * camera.zoom, 1))
        portal_scaled = pygame.transform.scale(frame, (portal_w, portal_h))
        portal_rect = portal_scaled.get_rect(center = pos)

        screen.blit(portal_scaled, portal_rect)

    def on_interact(self, player):
        print("confirmed interact")
        return GameState.BOSS_CHOICE