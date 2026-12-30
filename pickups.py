from camera import camera
from world import world
import pygame
import random
from circleshape import CircleShape
from constants import STANDARD_DROP_TABLE, RARE_DROP_TABLE

class Pickup(CircleShape):

    # adding pickup which will act as currency counter

    KINDS = ["SCRAP", "SALVAGE"]
    scrap_sprites = {}
    salvage_sprites = {}
    def __init__(self, x, y, kind, amount_pool = None):
        super().__init__(x, y, 12)

        self.kind = kind
        if amount_pool is None:
            amount_pool = STANDARD_DROP_TABLE
        self.amount = random.choice(amount_pool)
        self.velocity = pygame.Vector2(0, 1).rotate(random.uniform(0, 360)) * 40

        scrap_sprite_lucky = Pickup.scrap_sprite_lucky
        scrap_sprite_pool_rare = Pickup.scrap_sprites_rare
        scrap_sprite_pool_common = Pickup.scrap_sprites_common  
        self.salvage_sprite_lucky = Pickup.salvage_sprite_lucky
        salvage_sprite_pool_rare = Pickup.salvage_sprites_rare
        salvage_sprite_pool_common = Pickup.salvage_sprites_common

        if self.kind == "SCRAP":
            if self.amount >= 5:
                self.image = scrap_sprite_lucky
            elif self.amount >= 2:
                self.image = random.choice(scrap_sprite_pool_rare)
            else:
                self.image = random.choice(scrap_sprite_pool_common)
        elif self.kind == "SALVAGE":
            if self.amount >= 5:
                self.image = self.salvage_sprite_lucky
            elif self.amount >= 2:
                self.image = random.choice(salvage_sprite_pool_rare)
            else:
                self.image = random.choice(salvage_sprite_pool_common)
        else:
            self.image = None

    def apply_to_player(self, player):

        if self.kind == "SCRAP":
            player.scrap += self.amount
            player.run_state.scrap_collected += self.amount
        elif self.kind == "SALVAGE":
            player.salvage += self.amount
            player.run_state.salvage_collected += self.amount

    def draw(self, screen):

        if self.image is None:
            p = self.position
            r = self.radius
            corners = [
                pygame.Vector2(p.x, p.y - r),
                pygame.Vector2(p.x + r, p.y),
                pygame.Vector2(p.x, p.y + r),
                pygame.Vector2(p.x - r, p.y)
            ]
            points = [camera.world_to_screen(c) for c in corners]  # world -> screen
            pygame.draw.polygon(screen, "green", points, camera.line(2))
            return

        pos = camera.world_to_screen(self.position)
        size_w = int(max(self.image.get_width() * 2.0 * camera.zoom, 1))
        size_h = int(max(self.image.get_height() * 2.0 * camera.zoom, 1))
        scaled = pygame.transform.scale(self.image, (size_w, size_h))
        rect = scaled.get_rect(center=pos)

        screen.blit(scaled, rect)

    def update(self, dt: float):
        self.position += self.velocity * dt

        # cleanup: delete once they drift away
        # margin is generous so they dont dissapear to early
        m = 50
        if not (-m < self.position.x < world.width + m
                and -m < self.position.y < world.height + m):
            self.kill()