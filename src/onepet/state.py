from datetime import datetime, timedelta
from typing import Optional, Tuple

from .models import Pet


PASSIVE_TICK_HOURS = 4


def _clamp(value: int, low: int = 0, high: int = 100) -> int:
    return max(low, min(high, value))


def utc_now() -> datetime:
    return datetime.utcnow().replace(microsecond=0)


def to_iso_z(moment: datetime) -> str:
    return moment.isoformat() + "Z"


def parse_iso_z(value: str) -> Optional[datetime]:
    if not value:
        return None
    if value.endswith("Z"):
        value = value[:-1]
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


from .i18n import _

def pet_mood(pet: Pet) -> str:
    if pet.hunger >= 90:
        return "starving"
    if pet.happiness >= 88 and pet.hunger <= 35:
        return "ecstatic"
    if pet.happiness >= 70 and pet.hunger <= 55:
        return "content"
    if pet.happiness <= 25:
        return "grumpy"
    if pet.hunger >= 75:
        return "restless"
    return "calm"


def apply_passive_state(pet: Pet, now: Optional[datetime] = None) -> Tuple[bool, int]:
    now = now or utc_now()
    last_tick = parse_iso_z(pet.last_state_tick) or parse_iso_z(pet.last_interaction) or now
    tick_window = timedelta(hours=PASSIVE_TICK_HOURS)
    elapsed = now - last_tick
    ticks = int(elapsed.total_seconds() // tick_window.total_seconds())
    if ticks <= 0:
        return False, 0

    pet.hunger = _clamp(pet.hunger + ticks * 4)
    pet.happiness = _clamp(pet.happiness - ticks * 3)
    if pet.hunger >= 80:
        pet.happiness = _clamp(pet.happiness - ticks)
    if ticks >= 6:
        pet.memories = (pet.memories + ["Spent a long quiet stretch idling in the terminal."])[-8:]
    pet.last_state_tick = to_iso_z(now)
    return True, ticks
