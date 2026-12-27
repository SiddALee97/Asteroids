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


    def has_next_boss(self):
        # used by portal spawner to check if boss queue is empty
        return len(self.boss_queue) > 0

    def pop_next_boss(self):
        # called when player accepts boss choice
        if self.boss_queue:
            return self.boss_queue.pop(0)
        return

    def record_boss_result(self, boss_id, result):
        # reads outcomes from specific bossfight outcome fuunction
        self.boss_results[boss_id] = result

        if result == "executed":
            self.damage_mult += 0.5

    def to_dict(self):
        return {
            "boss_results": dict(self.boss_results),
            "damage_mult": self.damage_mult,
        }
