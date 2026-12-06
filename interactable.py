import pygame
from camera import camera
from tutorial import STEPS


class InteractableMixin:
    _prompt_font = None

    def __init__(self, *args, interact_radius: float = 35, prompt_text: str = "[F] Interact", step_key: str | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        self.interact_radius = interact_radius 
        self.prompt_text = prompt_text
        self.step_key = step_key 

        self.can_interact = True
        self.player_in_range = False

    def get_interact_anchor(self):
        # defaults to self.position but can be overridden in subclasses
        return self.position

    def check_proximity(self, player_pos):
        if not self.can_interact:
            self.player_in_range = False
            return False

        anchor = self.get_interact_anchor()
        self.player_in_range = anchor.distance_to(player_pos) <= self.interact_radius + self.radius 
        return self.player_in_range

    def on_interact(self, player):
        pass                # subclass override

    def interact(self, sequence, player = None):
        if not (self.can_interact and self.player_in_range):
            return False

        result = self.on_interact(player)      # call the overrides from subclasses

        # triggers beats 
        if self.step_key and self.step_key in STEPS:
            sequence.start(STEPS[self.step_key], player = player)

        return result

    def draw_prompt(self, screen):
        if not (self.can_interact and self.player_in_range and self.prompt_text):
            return

        if InteractableMixin._prompt_font is None:
            InteractableMixin._prompt_font = pygame.font.Font("assets/fonts/upheavtt.ttf", 16)

        # convert world pos to screen
        anchor = self.get_interact_anchor()
        screen_pos = camera.world_to_screen(anchor)
        prompt_y = int(screen_pos.y - (self.radius * camera.zoom) - 18)

        text_surf = InteractableMixin._prompt_font.render(self.prompt_text, True, (180, 255, 200))
        pad = 6
        box = pygame.Surface((text_surf.get_width() + pad * 2, text_surf.get_height() + pad * 2), pygame.SRCALPHA)
        box.fill((0, 0, 0, 160))
        box.blit(text_surf, (pad, pad))

        screen.blit(box, box.get_rect(center=(int(screen_pos.x), prompt_y)))