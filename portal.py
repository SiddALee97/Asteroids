import pygame
from circleshape import CircleShape
from constants import PORTAL_RADIUS, PORTAL_LIFETIME, PORTAL_MIN_SPAWN_TIME, PORTAL_MIN_UPGRADES







class Portal(CircleShape):
    def __init__(self, x, y):
        super().__init__(x, y, PORTAL_RADIUS)
        self.lifetime = PORTAL_LIFETIME
        self.age = 0.0
        self.color = (255, 0, 255)  # magenta for visibility
        self.velocity = pygame.Vector2(0, 0)  # stationary portal
        self.radius = PORTAL_RADIUS

    def update(self, dt):
        self.age += dt
        if self.age >= self.lifetime:
            self.kill()  # remove the portal from the game

    def draw(self, screen):
        pygame.draw.circle(screen, self.color, (int(self.position.x), int(self.position.y)), self.radius, 2)