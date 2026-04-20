from typing import Dict, List


SPECIES: List[str] = [
    "duck",
    "goose",
    "cat",
    "rabbit",
    "owl",
    "penguin",
    "turtle",
    "snail",
    "dragon",
    "octopus",
    "axolotl",
    "ghost",
    "robot",
    "blob",
    "cactus",
    "mushroom",
    "chonk",
    "capybara",
]

RARITY_WEIGHTS = [
    ("Common", 50),
    ("Uncommon", 25),
    ("Rare", 14),
    ("Epic", 8),
    ("Legendary", 3),
]

RARITY_COLORS: Dict[str, str] = {
    "Common": "white",
    "Uncommon": "green",
    "Rare": "cyan",
    "Epic": "magenta",
    "Legendary": "yellow",
}

STAT_NAMES: List[str] = [
    "CHAOS",
    "SNARK",
    "DEBUGGING",
    "WISDOM",
    "PATIENCE",
]

ACCESSORIES: List[str] = ["none", "cap", "crown", "leaf", "headphones"]

NAME_PREFIXES: Dict[str, List[str]] = {
    "duck": ["Quack", "Puddle", "Nib", "Sunny"],
    "goose": ["Honk", "Marshal", "Pebble", "Riot"],
    "cat": ["Pixel", "Miso", "Orbit", "Socks"],
    "rabbit": ["Mochi", "Hop", "Biscuit", "Thump"],
    "owl": ["Wink", "Rune", "Moss", "Echo"],
    "penguin": ["Pebble", "Glide", "Frost", "Bloop"],
    "turtle": ["Shell", "Drift", "Moss", "Pogo"],
    "snail": ["Loop", "Dew", "Swirl", "Nib"],
    "dragon": ["Ember", "Spark", "Rune", "Blaze"],
    "octopus": ["Inky", "Ripple", "Bloop", "Wobble"],
    "axolotl": ["Gummy", "Bubbles", "Nova", "Lily"],
    "ghost": ["Whisp", "Murmur", "Velvet", "Spoop"],
    "robot": ["Unit", "Bit", "Servo", "Pixel"],
    "blob": ["Glorp", "Jelly", "Plop", "Squish"],
    "cactus": ["Prickle", "Dusty", "Needle", "Sprout"],
    "mushroom": ["Spore", "Moss", "Button", "Toad"],
    "chonk": ["Chunk", "Puff", "Loaf", "Boulder"],
    "capybara": ["Drift", "Mocha", "Pebble", "Pond"],
}

NAME_SUFFIXES = [
    "bean",
    "byte",
    "bop",
    "whisk",
    "loop",
    "spark",
    "mood",
    "nova",
]
