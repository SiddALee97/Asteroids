from dataclasses import dataclass

@dataclass(frozen=True)
class Slot:
    key: str
    label: str
    kind: str = "upgrade"
    currency: str = "scrap"
    costs: tuple = ()
    requires: str | None = None   # key of a weapon that must be unlocked first

HARRY_SLOTS = (
    Slot("MULTISHOT", "CANNON", currency="salvage", costs=(5, 10, 16, 24)),
    Slot("LASER", "LASER", currency="salvage", costs=(1, 10, 16, 24, 36)),
    Slot("SHOCKWAVE", "WAVE", currency="salvage", costs=(5, 10, 16, 24, 36)),
    Slot("MAINTENANCE", "MAINT", kind="mode", currency="salvage"),
)

BARRY_SLOTS = (
    Slot("SPEED", "SPEED", costs=(5, 8, 13, 20)),
    Slot("MAX_HULL", "HULL", costs=(8, 14, 22)),
    Slot("ABILITY", "ABILITY", costs=(1, 14, 22)),
    Slot("REPAIR", "REPAIR", kind="mode"),
)
