import pygame

from spaceworm import WormBossFight


class RunState():
    def __init__(self):
        # boss progression queue
        self.boss_queue = [WormBossFight]
        self.outcomes: list[str] = []

        # boss story flags
        self.ally_saved = False
        self.ally_executed = False
        self.ally_collateral = False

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

    def record_outcome(self, outcome: str):
        # reads outcomes from specific bossfight outcome fuunction
        self.outcomes.append(outcome)

        if outcome == "allyworm_saved":
            self.can_summon_ally = True
        elif outcome == "allyworm_executed":
            self.damage_mult = 1.5
            self.worm_swarms_enabled = True

    def to_dict(self):
        return {
            "outocomes": list(self.outcomes),
            "ally_saved": self.ally_saved,
            "ally_executed": self.ally_executed,
            "ally_collateral": self.ally_collateral,
            "can_summon_ally": self.can_summon_ally,
            "damage_mult": self.damage_mult,
            "worm_swarms_enabled": self.worm_swarms_enabled,
        }
