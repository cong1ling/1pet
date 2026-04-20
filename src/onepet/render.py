import time
from typing import List, Optional

from rich.align import Align
from rich.console import Group, RenderableType
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from .constants import RARITY_COLORS, STAT_NAMES
from .i18n import _
from .models import Pet
from .state import pet_mood


FRAME_COUNT = 6
PANEL_STAGE_STYLE = "on black"
DEFAULT_IDLE_SPEED = 0.14
DEFAULT_INTERACTION_SPEED = 0.09
DEFAULT_INTERACTION_CYCLES = 2

MOOD_COLORS = {
    "starving": "bright_red",
    "grumpy": "red",
    "restless": "yellow",
    "calm": "green",
    "content": "cyan",
    "ecstatic": "bright_green",
}

SPECIES_COLORS = {
    "duck": "yellow",
    "goose": "white",
    "cat": "magenta",
    "rabbit": "bright_magenta",
    "owl": "bright_yellow",
    "penguin": "bright_white",
    "turtle": "green",
    "snail": "bright_cyan",
    "dragon": "bright_red",
    "octopus": "blue",
    "axolotl": "bright_magenta",
    "ghost": "bright_white",
    "robot": "bright_white",
    "blob": "bright_green",
    "cactus": "bright_green",
    "mushroom": "red",
    "chonk": "bright_yellow",
    "capybara": "yellow",
}

PROMPT_SPRITES = {
    "duck": "<(o )",
    "goose": "<(o )",
    "cat": "(o.o)",
    "rabbit": "(o.o)",
    "owl": "(o,o)",
    "penguin": "(o o)",
    "turtle": "_/o\\_",
    "snail": "@__",
    "dragon": "/o\\",
    "octopus": "(o o)",
    "axolotl": "<(o o)>",
    "ghost": "(o o)",
    "robot": "[o o]",
    "blob": "(o_.)",
    "cactus": "|o|",
    "mushroom": "/o o\\",
    "chonk": "(o o)",
    "capybara": "(o )",
}

ACCESSORY_PROMPT = {
    "none": "",
    "cap": "^",
    "crown": "*",
    "leaf": "~",
    "headphones": "#",
}

BODY_MAP = {
    "duck": (" __", "<(o )___", " ( ._> /", "  `---'"),
    "goose": (" __", "<(o )___", " (___  /", "   / /"),
    "cat": (" /\\_/\\\\", "( o.o )", " > ^ <"),
    "rabbit": (" (\\_/)", " (o.o)", " /|_|\\\\"),
    "owl": ("  ,_,", " (o,o)", " /)  )", '  " "'),
    "penguin": ("  _~_", " (o o)", " / V \\\\", "/(   )\\\\"),
    "turtle": ("   ____", " _/o  \\_", "/_    __\\", "  /_/"),
    "snail": ("   ____", "  / __ )", " @/ / /", "  \\/_/"),
    "dragon": ("   / \\  __", "  / o \\/ _\\", " /_   _/ /", "   |_| |_|"),
    "octopus": ("  .---.", " (o o )", " /|_|_|\\\\", "  /   \\\\"),
    "axolotl": ("  \\~~~/", "<(o o)>", " /  ^  \\\\", "  |_|_|"),
    "ghost": ("  .-.  ", " (o o) ", " | O \\\\", "  \\   \\\\", "   `~~~'"),
    "robot": ("  [:::]", " | o o|", " |  ^ |", " |____|"),
    "blob": ("  ____", " / o  \\\\", "|  __ |", " \\____/"),
    "cactus": ("   _ _", " _|o|_", "|_   _|", "  |_|"),
    "mushroom": ("  _____", " / o o\\\\", " \\_^-_/", "   | |"),
    "chonk": ("  _____", " / o o\\\\", "(  === )", " \\_____/"),
    "capybara": ("  __", " (o )____", " /|  ___/", "  /_/"),
}

ACCESSORY_TOP = {
    "none": "",
    "cap": "  ____",
    "crown": " _/^^\\_",
    "leaf": "   __",
    "headphones": " _/##\\_",
}

PAIR_EYES = {
    "open": ("o", "o"),
    "blink": ("-", "-"),
    "wink": ("o", "-"),
    "happy": ("^", "^"),
    "sad": ("T", "T"),
    "excited": ("@", "@"),
    "sleepy": ("z", "z"),
    "surprised": ("O", "O"),
}

SINGLE_EYES = {
    "open": "o",
    "blink": "-",
    "wink": ";",
    "happy": "^",
    "sad": "T",
    "excited": "@",
    "sleepy": "z",
    "surprised": "O",
}

MOOD_EYE_SEQUENCES = {
    "ecstatic": ("happy", "excited", "happy", "wink", "happy", "excited"),
    "content": ("open", "happy", "wink", "open", "happy", "wink"),
    "calm": ("open", "blink", "open", "open", "blink", "open"),
    "restless": ("open", "surprised", "open", "wink", "surprised", "open"),
    "grumpy": ("sad", "open", "sad", "blink", "sad", "open"),
    "starving": ("sad", "sleepy", "sad", "blink", "sleepy", "sad"),
}

INTERACTION_EYE_SEQUENCES = {
    "feed": ("excited", "happy", "happy", "wink", "happy", "excited"),
    "play": ("excited", "excited", "happy", "open", "excited", "happy"),
    "talk": ("open", "wink", "open", "blink", "open", "surprised"),
    "checkin": ("happy", "wink", "happy", "excited", "happy", "wink"),
    "react": ("surprised", "open", "surprised", "wink", "surprised", "open"),
    "dress": ("wink", "happy", "wink", "open", "wink", "happy"),
}

MOOD_AURAS = {
    "ecstatic": (" \\|/   ", " <*>   ", " /|\\   ", " <*>   ", " \\|/   ", " <*>   "),
    "content": ("  * *  ", "   *   ", "  * *  ", "   *   ", "  * *  ", "   *   "),
    "calm": ("  . .  ", "   .   ", "  . .  ", "   .   ", "  . .  ", "   .   "),
    "restless": ("  ! !  ", " !!    ", "   !!  ", "  ! !  ", " !!    ", "   !!  "),
    "grumpy": ("  >:<  ", "  ...  ", "  >:<  ", "  ...  ", "  >:<  ", "  ...  "),
    "starving": ("  z z  ", "   z   ", "  z z  ", "   z   ", "  z z  ", "   z   "),
}

INTERACTION_AURAS = {
    "feed": (" snack ", " *nom* ", " snack ", " *nom* ", " snack ", " *nom* "),
    "play": (" *zip* ", " *hop* ", " *zip* ", " *dash*", " *zip* ", " *hop* "),
    "talk": (' "..." ', ' "..?" ', ' "..." ', ' ". ." ', ' "..." ', ' "..!" '),
    "checkin": ("  +1!  ", " *ding*", "  +1!  ", " *ding*", "  +1!  ", " *ding*"),
    "react": ("  !?   ", " *git* ", "  !?   ", " *hm?* ", "  !?   ", " *git* "),
    "dress": (" *swsh*", " *shine*", " *swsh*", " *shine*", " *swsh*", " *shine*"),
}

PROMPT_AURAS = {
    "ecstatic": ("*", "+", "*", "+", "*", "+"),
    "content": (".", "*", ".", "*", ".", "*"),
    "calm": (".", ".", "·", ".", ".", "·"),
    "restless": ("!", "?", "!", "?", "!", "?"),
    "grumpy": ("~", ">", "~", ">", "~", ">"),
    "starving": ("z", ".", "z", ".", "z", "."),
}

SHIFT_PATTERNS = {
    "float": (1, 2, 1, 0, 1, 2),
    "wobble": (0, 1, 1, 0, 1, 0),
    "march": (0, 1, 2, 1, 0, 1),
    "bounce": (0, 2, 3, 1, 0, 2),
    "dash": (0, 2, 4, 2, 1, 3),
    "shimmy": (1, 0, 2, 1, 3, 1),
}


def _styled_name(pet: Pet) -> Text:
    name = pet.name + (" *SHINY*" if pet.shiny else "")
    if pet.shiny:
        return Text(name, style="bold yellow")
    return Text(name, style=f"bold {RARITY_COLORS[pet.rarity]}")


def _cycle(values, frame_index: int):
    return values[frame_index % len(values)]


def _pick_eye_state(mood: str, frame_index: int, interaction: Optional[str]) -> str:
    if interaction and interaction in INTERACTION_EYE_SEQUENCES:
        return _cycle(INTERACTION_EYE_SEQUENCES[interaction], frame_index)
    return _cycle(MOOD_EYE_SEQUENCES.get(mood, MOOD_EYE_SEQUENCES["calm"]), frame_index)


def _pick_aura(mood: str, frame_index: int, interaction: Optional[str]) -> str:
    if interaction and interaction in INTERACTION_AURAS:
        return _cycle(INTERACTION_AURAS[interaction], frame_index)
    return _cycle(MOOD_AURAS.get(mood, MOOD_AURAS["calm"]), frame_index)


def _body_shift(species: str, frame_index: int, interaction: Optional[str]) -> int:
    if interaction == "play":
        pattern = SHIFT_PATTERNS["dash"]
    elif interaction in {"feed", "checkin", "dress"}:
        pattern = SHIFT_PATTERNS["bounce"]
    elif interaction in {"talk", "react"}:
        pattern = SHIFT_PATTERNS["shimmy"]
    elif species in {"ghost", "dragon", "axolotl", "octopus"}:
        pattern = SHIFT_PATTERNS["float"]
    elif species in {"snail", "turtle", "blob", "cactus", "chonk"}:
        pattern = SHIFT_PATTERNS["wobble"]
    else:
        pattern = SHIFT_PATTERNS["march"]
    return _cycle(pattern, frame_index)


def _apply_expression(line: str, state: str) -> str:
    left_eye, right_eye = PAIR_EYES[state]
    single_eye = SINGLE_EYES[state]

    pair_patterns = {
        "(o o)": f"({left_eye} {right_eye})",
        "(o,o)": f"({left_eye},{right_eye})",
        "(o.o)": f"({left_eye}.{right_eye})",
        "( o.o )": f"( {left_eye}.{right_eye} )",
        "(o o )": f"({left_eye} {right_eye} )",
        "<(o o)>": f"<({left_eye} {right_eye})>",
        "| o o|": f"| {left_eye} {right_eye}|",
        " / o o\\": f" / {left_eye} {right_eye}\\",
    }
    for source, replacement in pair_patterns.items():
        if source in line:
            return line.replace(source, replacement)

    single_patterns = {
        "<(o )___": f"<({single_eye} )___",
        " (o )____": f" ({single_eye} )____",
        " _/o  \\_": f" _/{single_eye}  \\_",
        " / o  \\": f" / {single_eye}  \\",
        " _|o|_": f" _|{single_eye}|_",
        "  / o \\/ _\\": f"  / {single_eye} \\/ _\\",
    }
    for source, replacement in single_patterns.items():
        if source in line:
            return line.replace(source, replacement)

    return line


def _apply_species_motion(species: str, lines: List[str], frame_index: int) -> List[str]:
    frame = frame_index % FRAME_COUNT
    animated = list(lines)

    if species == "duck":
        animated[2] = _cycle((" ( ._> /", " ( ._> /~", " ( ._> /", " ( ._> /~", " ( ._> /", " ( ._> /~"), frame)
    elif species == "goose":
        animated[3] = _cycle(("   / /", "  // /", "   / /", "  / //", "   / /", "  // /"), frame)
    elif species == "cat":
        animated[2] = _cycle((" > ^ <", " > ^ <~", "~> ^ <", " > ^ <~", " > ^ <", "~> ^ <"), frame)
    elif species == "rabbit":
        animated[0] = _cycle((" (\\_/)", " (\\/ )", " (\\_/)", " (/\\/)", " (\\_/)", " (\\/ )"), frame)
    elif species == "owl":
        animated[2] = _cycle((" /)  )", " /(  )", " /)  )", " /(  )", " /)  )", " /(  )"), frame)
    elif species == "penguin":
        animated[2] = _cycle((" / V \\\\", " / ^ \\\\", " / V \\\\", " / ^ \\\\", " / V \\\\", " / ^ \\\\"), frame)
    elif species == "turtle":
        animated[3] = _cycle(("  /_/", " _/_ ", "  /_/", " _/_ ", "  /_/", " _/_ "), frame)
    elif species == "snail":
        animated[3] = _cycle(("  \\/_/", " ~\\/_/", "  \\/_/", " ~\\/_/", "  \\/_/", " ~\\/_/"), frame)
    elif species == "dragon":
        animated[0] = _cycle(("   / \\  __", "  /   \\ __", "   / \\  __", "  /   \\ __", "   / \\  __", "  /   \\ __"), frame)
        animated[3] = _cycle(("   |_| |_|", "  _|_|_| ", "   |_| |_|", "  _|_|_| ", "   |_| |_|", "  _|_|_| "), frame)
    elif species == "octopus":
        animated[2] = _cycle((" /|_|_|\\\\", " /|~|~|\\\\", " \\\\|_|_|/", " /|~|~|\\\\", " /|_|_|\\\\", " \\\\|_|_|/"), frame)
    elif species == "axolotl":
        animated[0] = _cycle(("  \\~~~/", "  \\~^~/", "  \\~~~/", "  /^~~\\", "  \\~~~/", "  \\~^~/"), frame)
    elif species == "ghost":
        animated[4] = _cycle(("   `~~~'", "  .~~~. ", "   `~~~'", "  .~~~. ", "   `~~~'", "  .~~~. "), frame)
    elif species == "robot":
        animated[0] = _cycle(("  [:::]", "  [:-:]", "  [:::]", "  [=-=]", "  [:::]", "  [:-:]"), frame)
    elif species == "blob":
        animated[3] = _cycle((" \\____/", "  \\___/", " \\____/", " /____\\", " \\____/", "  \\___/"), frame)
    elif species == "cactus":
        animated[0] = _cycle(("   _ _", "  _ _ ", "   _ _", "  _ _ ", "   _ _", "  _ _ "), frame)
    elif species == "mushroom":
        animated[0] = _cycle(("  _____", "  .---.", "  _____", "  .---.", "  _____", "  .---."), frame)
    elif species == "chonk":
        animated[2] = _cycle(("(  === )", "( == ==)", "(  === )", "( == ==)", "(  === )", "( == ==)"), frame)
    elif species == "capybara":
        animated[2] = _cycle((" /|  ___/", " /|  __~/", " /|  ___/", " /|  __~/", " /|  ___/", " /|  __~/"), frame)

    return animated


def _normalize_width(species: str, lines: List[str]) -> List[str]:
    base_width = max(len(line) for line in BODY_MAP[species]) + 4
    width = max(base_width, *(len(line) for line in lines))
    return [line.ljust(width) for line in lines]


def prompt_pet_label(pet: Pet, frame_index: int = 0) -> Text:
    mood = pet_mood(pet)
    state = _pick_eye_state(mood, frame_index, interaction=None)
    sprite = _apply_expression(PROMPT_SPRITES.get(pet.species, "(o.o)"), state)
    accessory = ACCESSORY_PROMPT.get(pet.accessory, "")
    aura = _cycle(PROMPT_AURAS.get(mood, PROMPT_AURAS["calm"]), frame_index)
    species_color = SPECIES_COLORS.get(pet.species, "white")

    label = Text()
    if aura.strip():
        label.append(aura + " ", style=f"bold {MOOD_COLORS[mood]}")
    if accessory:
        label.append(accessory, style="bold yellow")
        label.append(" ", style="default")
    label.append(sprite, style=f"bold {species_color}")
    label.append(f" {pet.name}", style=f"dim {RARITY_COLORS[pet.rarity]}")
    label.append(" 1pet> ", style="bold cyan")
    return label


def pet_lines(pet: Pet, frame_index: int, interaction: Optional[str] = None) -> List[str]:
    mood = pet_mood(pet)
    state = _pick_eye_state(mood, frame_index, interaction)
    shift = _body_shift(pet.species, frame_index, interaction)

    body_lines = [_apply_expression(line, state) for line in BODY_MAP[pet.species]]
    body_lines = _apply_species_motion(pet.species, body_lines, frame_index)
    body_lines = [(" " * shift) + line for line in body_lines]

    rendered = []
    aura = _pick_aura(mood, frame_index, interaction)
    if aura.strip():
        rendered.append((" " * shift) + aura)

    topper = ACCESSORY_TOP.get(pet.accessory, "")
    if topper:
        rendered.append((" " * shift) + topper)

    rendered.extend(body_lines)
    return _normalize_width(pet.species, rendered)


def pet_panel(pet: Pet, frame_index: int = 0, interaction: Optional[str] = None) -> Panel:
    lines = pet_lines(pet, frame_index, interaction=interaction)
    mood = pet_mood(pet)
    translated_mood = _("mood_" + mood)
    species_color = SPECIES_COLORS.get(pet.species, "white")
    decoration = "✨" if pet.shiny else "☆"

    if pet.shiny:
        content = Group(
            Align.center(_styled_name(pet)),
            Align.center(Text("\n".join(lines), style="bold yellow")),
            Align.center(Text(f"{_('rarity_' + pet.rarity.lower())} {_('species_' + pet.species.lower())}", style="dim yellow")),
            Align.center(Text(f"{_('mood_label')}: {translated_mood}", style=f"bold {MOOD_COLORS[mood]}")),
            Align.center(Text(f"{decoration}{_('shiny_pet_title')}{decoration}", style="bold black on yellow")),
        )
        return Panel(content, title="1pet", border_style="yellow", padding=(1, 2), style=PANEL_STAGE_STYLE)

    content = Group(
        Align.center(_styled_name(pet)),
        Align.center(Text("\n".join(lines), style=species_color)),
        Align.center(Text(f"{_('rarity_' + pet.rarity.lower())} {_('species_' + pet.species.lower())}", style=f"dim {species_color}")),
        Align.center(Text(f"{_('mood_label')}: {translated_mood}", style=f"bold {MOOD_COLORS[mood]}")),
        Align.center(Text(f"{decoration} {pet.name}{_('status_suffix')} {decoration}", style=f"dim {species_color}")),
    )
    return Panel(content, title="1pet", border_style=MOOD_COLORS[mood], padding=(1, 2), style=PANEL_STAGE_STYLE)


def stats_table(pet: Pet) -> Table:
    table = Table(show_header=False, box=None, pad_edge=False)
    table.add_column("field", style="bold")
    table.add_column("value")
    table.add_row(_("Owner"), pet.owner)
    table.add_row(_("Species"), pet.species)
    table.add_row(_("Rarity"), _("rarity_" + pet.rarity.lower()))
    table.add_row(_("Shiny"), _("yes") if pet.shiny else _("no"))
    table.add_row(_("Accessory"), pet.accessory)
    table.add_row(_("Mood"), _("mood_" + pet_mood(pet)))
    table.add_row(_("Check-in Streak"), str(pet.checkin_streak))
    table.add_row(_("Hunger"), str(pet.hunger))
    table.add_row(_("Happiness"), str(pet.happiness))
    table.add_row(_("Level"), str(pet.level))
    for stat in STAT_NAMES:
        table.add_row(_(f"stat_{stat.lower()}"), str(pet.stats[stat]))
    return table


def status_renderable(pet: Pet) -> RenderableType:
    grid = Table.grid(expand=True)
    grid.add_column(ratio=1)
    grid.add_column(ratio=1)
    grid.add_row(pet_panel(pet), stats_table(pet))
    return grid


def animate_pet(console, pet: Pet, cycles: int = 6, speed: float = DEFAULT_IDLE_SPEED) -> None:
    total_frames = max(1, cycles) * FRAME_COUNT
    refresh_rate = max(4, int(1 / max(speed, 0.05)))
    with Live(pet_panel(pet, 0), console=console, refresh_per_second=refresh_rate, transient=False) as live:
        for idx in range(total_frames):
            live.update(pet_panel(pet, idx))
            time.sleep(speed)


def animate_interaction(
    console,
    pet: Pet,
    interaction: str,
    cycles: int = DEFAULT_INTERACTION_CYCLES,
    speed: float = DEFAULT_INTERACTION_SPEED,
) -> None:
    total_frames = max(1, cycles) * FRAME_COUNT
    refresh_rate = max(4, int(1 / max(speed, 0.05)))
    with Live(pet_panel(pet, 0, interaction=interaction), console=console, refresh_per_second=refresh_rate, transient=False) as live:
        for idx in range(total_frames):
            live.update(pet_panel(pet, idx, interaction=interaction))
            time.sleep(speed)
