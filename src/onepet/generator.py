import hashlib
import random
from datetime import datetime
from typing import Dict

from .constants import NAME_PREFIXES, NAME_SUFFIXES, RARITY_WEIGHTS, SPECIES, STAT_NAMES
from .models import Pet


def _seeded_rng(owner: str, seed: str, reroll_count: int) -> random.Random:
    digest = hashlib.sha256(f"{owner}:{seed}:{reroll_count}".encode("utf-8")).hexdigest()
    return random.Random(int(digest[:16], 16))


def _choose_weighted(rng: random.Random) -> str:
    roll = rng.uniform(0, 100)
    cursor = 0.0
    for rarity, weight in RARITY_WEIGHTS:
        cursor += weight
        if roll <= cursor:
            return rarity
    return RARITY_WEIGHTS[-1][0]


def _generate_stats(rng: random.Random, rarity: str) -> Dict[str, int]:
    rarity_bonus = {
        "Common": 0,
        "Uncommon": 4,
        "Rare": 8,
        "Epic": 13,
        "Legendary": 18,
    }[rarity]
    stats = {}
    for stat in STAT_NAMES:
        stats[stat] = min(99, 20 + rarity_bonus + rng.randint(0, 30))
    return stats


def _generate_name(species: str, rng: random.Random) -> str:
    prefix = rng.choice(NAME_PREFIXES[species])
    suffix = rng.choice(NAME_SUFFIXES)
    return f"{prefix}{suffix}"


def generate_pet(owner: str, seed: str, reroll_count: int = 0) -> Pet:
    rng = _seeded_rng(owner, seed, reroll_count)
    species = rng.choice(SPECIES)
    rarity = _choose_weighted(rng)
    shiny = rng.random() < 0.08
    name = _generate_name(species, rng)
    stats = _generate_stats(rng, rarity)
    stamp = datetime.utcnow().replace(microsecond=0).isoformat() + "Z"
    return Pet(
        owner=owner,
        seed=seed,
        reroll_count=reroll_count,
        species=species,
        rarity=rarity,
        shiny=shiny,
        name=name,
        stats=stats,
        last_state_tick=stamp,
        created_at=stamp,
        last_interaction=stamp,
        memories=[f"Hatched as a {rarity} {species}."],
    )
