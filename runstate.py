import pygame

from spaceworm import WormBossFight


class RunState():
    def __init__(self):
        # boss progression queue
        self.boss_queue = [WormBossFight]

        # boss story flags
        self.boss_results = {}

        # gameplay mods
        self.can_summon_ally = False
        self.damage_mult = 1.0
        self.worm_swarms_enabled = False

        # stats and trackers
        self.asteroids_destroyed = 0
        self.death_cause = "Unknown"    # default fallback
        self.runtime = 0.0
        self.scrap_collected = 0
        self.salvage_collected = 0

    def update(self, dt):
        self.runtime += dt

    def get_available_encounters(self):
        encounters = []

        if self.has_next_boss():
            encounters.append("BOSS_PORTAL")

            # ToDo: add more encounters

        # if self.worm_swarms_enabled:
            # encounters.append("WORM_SWARM")

        # encounters.append("DERELICT_SHIP")

        return encounters

    def record_asteroid_destroyed(self, count: int = 1):
        self.asteroids_destroyed += count

    def record_death(self, cause: str):
        # guard against overwrite for overlapping objects in single frame
        if self.death_cause == "Unknown":
            self.death_cause = cause

    def has_next_boss(self):
        # used by portal spawner to check if boss queue is empty
        return len(self.boss_queue) > 0

    def pop_next_boss(self):
        # called when player accepts boss choice
        if self.boss_queue:
            return self.boss_queue.pop(0)
        return

    def start_boss_encounter(self, boss_id: str):
        # set default boss encounter for run details if player dies mid fight
        self.boss_results[boss_id] = "failed"

    def record_boss_result(self, boss_id, result):
        # reads outcomes from specific bossfight outcome fuunction
        self.boss_results[boss_id] = result

        if result == "executed":
            self.damage_mult += 0.5

    def to_dict(self):
        return {
            "boss_results": dict(self.boss_results),
            "damage_mult": self.damage_mult,
            "asteroids_destroyed": self.asteroids_destroyed,
            "death_cause": self.death_cause,
            "runtime": round(self.runtime, 1),
            "scrap_collected": self.scrap_collected,
            "salvage_collected": self.salvage_collected,
        }
