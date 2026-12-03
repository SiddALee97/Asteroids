import pygame
from enum import Enum, auto
from dataclasses import dataclass, field
from constants import FORCE_FALLOFF_FLOOR

class HitOutcome(Enum):
    NOTHING = auto()    # hit doesn't register
    BLOCKED = auto()    # hit was blocked by shield or immunity
    CHIPPED = auto()    # main cannon did a little damage
    SHRUNK = auto()     # laser reduced the asteroid
    DESTROYED = auto()  # object removed (with or without fragmentation)

class HitKind(Enum):
    LASER = auto()
    BLAST = auto()
    SHOT = auto()
    CONTACT = auto()  # collided with something
    RAM = auto()  # rammed into something with force

@dataclass(frozen = True)
class HitResult():
    outcome: HitOutcome
    points: int = 0
    spawned: list = field(default_factory = list)  # list of spawned asteroids

@dataclass(frozen = True)
class Hit():
    kind: HitKind
    damage: float
    force: float      # push force
    breakage: int     # how many tiers of breakage
    direction: pygame.Vector2 | None = None
    origin: pygame.Vector2 | None = None
    reach: float | None = None

    def force_at(self, position):
        if self.reach is None or self.origin is None:
            return self.force
        distance = pygame.Vector2.distance_to(self.origin, position)
        fraction = min(distance / self.reach, 1)
        scale = max(1 - fraction, FORCE_FALLOFF_FLOOR)
        return self.force * scale
    