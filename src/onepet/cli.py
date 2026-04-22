import getpass
import secrets
import shlex
from datetime import date, datetime, timedelta
from typing import Callable, Dict, List, Optional, Tuple

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from .constants import ACCESSORIES, RARITY_COLORS
from .dialogue import (
    InteractionComment,
    TalkResult,
    choose_commit_reaction,
    choose_repo_reaction,
    generate_rule_based_feed_comment,
    generate_rule_based_play_comment,
    generate_rule_based_talk,
    generate_rule_based_dress_comment,
)
from .generator import generate_pet
from .git_tools import GitInspectionError, inspect_latest_commit, inspect_repo_snapshot
from .i18n import _
from .llm import LLMError, generate_llm_dialogue, generate_llm_interaction_comment, get_llm_config, llm_status_message
from .models import Pet
from .render import animate_pet, animate_interaction, pet_panel, prompt_pet_label, stats_table
from .state import apply_passive_state, pet_mood, to_iso_z, utc_now
from .storage import load_pet, save_pet


app = typer.Typer(
    add_completion=False,
    rich_markup_mode="rich",
    help="Raise a tiny terminal pet.",
)
console = Console()
PLAY_OPTIONS = ("chaos", "puzzle", "nap", "roast", "zen")
SHORT_MEMORY_LIMIT = 8
LONG_MEMORY_LIMIT = 12
BUDDY_COMMANDS = "\n".join(
    [
        "s, status",
        "m, memory",
        "f, feed [food]",
        "p, play [activity]",
        "t, talk [message]",
        "c, checkin",
        "g, react [repo]",
        "j, project [repo]",
        "d, dress [item]",
        "w, watch [cycles] [speed]",
        "l, llm-status",
        "r, reroll",
        "h, help",
        "q, exit",
    ]
)

TALK_EFFECT_FIELDS = (
    ("happiness", "Happiness"),
    ("affection", "Affection"),
    ("trust", "Trust"),
    ("curiosity", "Curiosity"),
    ("energy", "Energy"),
    ("social", "Social"),
    ("hunger", "Hunger"),
)
BuddyShortcut = Tuple[str, str, str]


def _now() -> str:
    return to_iso_z(utc_now())


def _clamp(value: int, low: int = 0, high: int = 100) -> int:
    return max(low, min(high, value))


def _today() -> date:
    return datetime.now().date()


def _parse_date(value: str) -> Optional[date]:
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _require_pet() -> Pet:
    pet = load_pet()
    if pet is None:
        console.print(f"[bold red]{_('no_pet_found')}[/bold red]")
        raise typer.Exit(code=1)
    changed, _tick_count = apply_passive_state(pet)
    if changed:
        save_pet(pet)
    return pet


def _record_memory(pet: Pet, message: str) -> None:
    pet.last_interaction = _now()
    pet.memories = (pet.memories + [message])[-SHORT_MEMORY_LIMIT:]


def _record_recent_chat(pet: Pet, user_message: Optional[str], reply: str, source: str) -> None:
    snippet = reply.replace("\n", " ").strip()
    if len(snippet) > 72:
        snippet = snippet[:69] + "..."
    if user_message and user_message.strip():
        item = f"主人: {user_message.strip()} | {pet.name}: {snippet} [{source}]"
    else:
        item = f"{pet.name}: {snippet} [{source}]"
    pet.recent_chats = (pet.recent_chats + [item])[-SHORT_MEMORY_LIMIT:]


def _remember_unique(items: List[str], value: str, limit: int) -> List[str]:
    normalized = value.strip()
    if not normalized:
        return items[-limit:]

    updated = [item for item in items if item.strip() != normalized]
    updated.append(normalized)
    return updated[-limit:]


def _remember_core_memory(pet: Pet, fact: str) -> None:
    pet.core_memories = _remember_unique(pet.core_memories, fact, LONG_MEMORY_LIMIT)


def _remember_project_memory(pet: Pet, fact: str) -> None:
    pet.project_memories = _remember_unique(pet.project_memories, fact, LONG_MEMORY_LIMIT)


def _clean_fact_text(value: str) -> str:
    cleaned = value.strip().strip("，。！？!?,.:;；：\"'“”‘’")
    if len(cleaned) > 80:
        cleaned = cleaned[:77] + "..."
    return cleaned


def _extract_core_facts(message: Optional[str]) -> List[str]:
    if not message:
        return []

    raw = message.strip()
    lower = raw.lower()
    facts: List[str] = []

    explicit_prefixes = (
        "记住",
        "你记住",
        "帮我记住",
        "请记住",
        "记一下",
        "remember ",
        "please remember ",
    )
    for prefix in explicit_prefixes:
        if lower.startswith(prefix):
            note = _clean_fact_text(raw[len(prefix):])
            if note:
                facts.append(f"主人特别要求记住：{note}")
            break

    direct_patterns = (
        ("我喜欢", "主人喜欢"),
        ("我不喜欢", "主人不喜欢"),
        ("我讨厌", "主人讨厌"),
        ("我偏好", "主人偏好"),
        ("我常用", "主人常用"),
        ("我主要用", "主人主要用"),
        ("叫我", "主人希望被称呼为"),
        ("我是", "主人说自己是"),
    )
    for prefix, label in direct_patterns:
        if raw.startswith(prefix):
            note = _clean_fact_text(raw[len(prefix):])
            if note:
                facts.append(f"{label}{note}")
            break

    english_patterns = (
        ("i like ", "主人喜欢"),
        ("i don't like ", "主人不喜欢"),
        ("i prefer ", "主人偏好"),
        ("i usually use ", "主人常用"),
        ("call me ", "主人希望被称呼为"),
        ("my name is ", "主人希望被称呼为"),
    )
    for prefix, label in english_patterns:
        if lower.startswith(prefix):
            note = _clean_fact_text(raw[len(prefix):])
            if note:
                facts.append(f"{label}{note}")
            break

    return list(dict.fromkeys(facts))


def _project_summary(snapshot) -> str:
    dirty = snapshot.staged_files + snapshot.unstaged_files + snapshot.untracked_files
    latest = "暂无提交"
    if snapshot.latest_commit is not None:
        latest = f"{snapshot.latest_commit.short_hash} {snapshot.latest_commit.subject}"
    return (
        f"项目 {snapshot.repo_name}，分支 {snapshot.branch}，"
        f"已暂存 {snapshot.staged_files}，未暂存 {snapshot.unstaged_files}，"
        f"未跟踪 {snapshot.untracked_files}，脏文件 {dirty} 个，最近提交 {latest}。"
    )


def _project_fingerprint(snapshot) -> str:
    commit_hash = snapshot.latest_commit.commit_hash if snapshot.latest_commit is not None else "-"
    return (
        f"{snapshot.repo_path}|{snapshot.branch}|{snapshot.staged_files}|"
        f"{snapshot.unstaged_files}|{snapshot.untracked_files}|{commit_hash}"
    )


def _sync_project_context(pet: Pet, repo_path: str = ".", *, promote_change: bool = True) -> None:
    try:
        snapshot = inspect_repo_snapshot(repo_path)
    except GitInspectionError:
        pet.active_project_summary = ""
        pet.active_project_path = ""
        pet.active_project_fingerprint = ""
        return

    summary = _project_summary(snapshot)
    fingerprint = _project_fingerprint(snapshot)
    changed = fingerprint != pet.active_project_fingerprint
    pet.active_project_summary = summary
    pet.active_project_path = snapshot.repo_path
    pet.active_project_fingerprint = fingerprint

    if changed and promote_change:
        _remember_project_memory(pet, summary)


def _apply_talk_result(pet: Pet, result: TalkResult) -> list[str]:
    changes = []
    previous_mood = pet_mood(pet)

    if result.source == "llm":
        result.effects["hunger"] = result.effects.get("hunger", 0) + 1
        result.effects["social"] = result.effects.get("social", 0) + 1

    for field_name, label_key in TALK_EFFECT_FIELDS:
        delta = int(result.effects.get(field_name, 0))
        if delta == 0:
            continue
        before = getattr(pet, field_name)
        after = _clamp(before + delta)
        actual_delta = after - before
        setattr(pet, field_name, after)
        if actual_delta != 0:
            changes.append(f"{_(label_key)} {actual_delta:+d}")

    for stat_name, delta in result.stat_effects.items():
        delta = int(delta)
        if delta == 0:
            continue
        before = pet.stats[stat_name]
        after = _clamp(before + delta)
        actual_delta = after - before
        pet.stats[stat_name] = after
        if actual_delta != 0:
            changes.append(f"{_(f'stat_{stat_name.lower()}')} {actual_delta:+d}")

    current_mood = pet_mood(pet)
    if current_mood != previous_mood:
        changes.insert(0, _("talk_mood_shift", before=_("mood_" + previous_mood), after=_("mood_" + current_mood)))

    return changes


def _compact_changes_line(changes: List[str]) -> str:
    if not changes:
        return _("talk_effects_none")
    return _("talk_effects_compact_prefix") + " " + " · ".join(changes)


def _compact_text(value: str, limit: int = 92) -> str:
    compact = " ".join(value.replace("\n", " ").split())
    if len(compact) <= limit:
        return compact
    return compact[: max(0, limit - 3)] + "..."


def _compact_state_line(pet: Pet) -> str:
    dominant_stat = max(pet.stats, key=pet.stats.get)
    return _(
        "talk_state_compact",
        mood=_("mood_" + pet_mood(pet)),
        hunger=pet.hunger,
        happiness=pet.happiness,
        energy=pet.energy,
        trust=pet.trust,
        dominant=_(f"stat_{dominant_stat.lower()}"),
        dominant_value=pet.stats[dominant_stat],
    )


def _print_compact_state(pet: Pet) -> None:
    console.print(f"[dim]{_compact_state_line(pet)}[/dim]")


def _generate_interaction_comment(
    pet: Pet,
    interaction: str,
    detail: str,
    fallback: Callable[[Pet, str], InteractionComment],
) -> tuple[InteractionComment, bool]:
    _sync_project_context(pet, promote_change=False)
    try:
        return generate_llm_interaction_comment(pet, interaction, detail), True
    except LLMError:
        return fallback(pet, detail), False


def _show_interaction_comment(
    pet: Pet,
    comment: InteractionComment,
    *,
    llm_used: bool,
    title_key: str,
) -> None:
    title = _(title_key, name=pet.name)
    source_label = _("reply_source_llm") if llm_used else _("reply_source_rules")
    reply = comment.reply if llm_used else f"{_('rules_fallback_notice')} {comment.reply}"
    console.print(
        f"[{RARITY_COLORS[pet.rarity]}]{title} [{source_label}]：[/{RARITY_COLORS[pet.rarity]}] {_compact_text(reply)}"
    )
    _print_compact_state(pet)


def _show_status(pet: Pet) -> None:
    grid = Table.grid(expand=True)
    grid.add_column(ratio=1)
    grid.add_column(ratio=1)
    grid.add_row(pet_panel(pet), stats_table(pet))
    console.print(grid)
    if pet.memories:
        console.print(Panel("\n".join("- " + memory for memory in pet.memories[-3:]), title=_("recent_memories_title"), border_style="dim"))


def _show_memory(pet: Pet) -> None:
    sections = []
    if pet.core_memories:
        sections.append(_("memory_core_title"))
        sections.extend(f"- {item}" for item in pet.core_memories[-5:])
    if pet.active_project_summary:
        if sections:
            sections.append("")
        sections.append(_("memory_active_project_title"))
        sections.append(pet.active_project_summary)
    if pet.project_memories:
        if sections:
            sections.append("")
        sections.append(_("memory_project_title"))
        sections.extend(f"- {item}" for item in pet.project_memories[-5:])
    if pet.recent_chats:
        if sections:
            sections.append("")
        sections.append(_("memory_recent_chat_title"))
        sections.extend(f"- {item}" for item in pet.recent_chats[-4:])
    if not sections:
        sections.append(_("memory_empty"))
    console.print(Panel("\n".join(sections), title=_("memory_panel_title", name=pet.name), border_style="cyan"))


def _show_buddy_help() -> None:
    console.print(
        Panel(
            Text(BUDDY_COMMANDS),
            title=_("buddy_commands_title"),
            border_style="cyan",
        )
    )


def _buddy_project_snapshot(repo_path: str = "."):
    try:
        return inspect_repo_snapshot(repo_path)
    except GitInspectionError:
        return None


def _shortcut_key_for_command(command: str) -> str:
    if command == "status":
        return "s"
    if command == "memory":
        return "m"
    if command.startswith("feed "):
        return "f"
    if command.startswith("talk"):
        return "t"
    if command == "llm-status":
        return "l"
    if command.startswith("play "):
        return "p"
    if command.startswith("watch "):
        return "w"
    if command.startswith("dress "):
        return "d"
    if command.startswith("project "):
        return "j"
    if command == "help":
        return "h"
    return ""


def _static_buddy_aliases() -> Dict[str, str]:
    return {
        "s": "status",
        "m": "memory",
        "f": "feed snack",
        "p": "play chaos",
        "t": "talk",
        "c": "checkin",
        "g": "react .",
        "j": "project .",
        "d": "dress crown",
        "w": "watch 1 0.12",
        "l": "llm-status",
        "r": "reroll",
        "h": "help",
        "?": "help",
        "q": "exit",
    }


def _buddy_shortcuts(pet: Pet) -> List[BuddyShortcut]:
    shortcuts: List[Tuple[str, str]] = []
    llm_ready = get_llm_config() is not None
    mood = pet_mood(pet)

    if pet.hunger >= 85:
        shortcuts.append((_("buddy_shortcut_feed_now"), "feed fish"))
    elif pet.hunger >= 70:
        shortcuts.append((_("buddy_shortcut_feed"), "feed snack"))
    else:
        shortcuts.append((_("buddy_shortcut_status"), "status"))

    if llm_ready:
        shortcuts.append((_("buddy_shortcut_talk"), "talk 你现在怎么样？"))
    else:
        shortcuts.append((_("buddy_shortcut_llm"), "llm-status"))

    if pet.happiness <= 35:
        shortcuts.append((_("buddy_shortcut_play_soft"), "play zen"))
    else:
        shortcuts.append((_("buddy_shortcut_play"), "play puzzle"))

    if mood in {"restless", "starving"}:
        shortcuts.append((_("buddy_shortcut_watch"), "watch 1 0.12"))
    elif _buddy_project_snapshot() is not None:
        shortcuts.append((_("buddy_shortcut_project"), "project ."))
    elif pet.accessory == "none":
        shortcuts.append((_("buddy_shortcut_dress"), "dress crown"))
    else:
        shortcuts.append((_("buddy_shortcut_help"), "help"))

    result: List[BuddyShortcut] = []
    for label, command in shortcuts[:4]:
        result.append((_shortcut_key_for_command(command), label, command))
    return result


def _buddy_recommendations(pet: Pet) -> list[str]:
    recommendations = []
    mood = pet_mood(pet)

    if pet.hunger >= 85:
        recommendations.append(_("buddy_tip_feed_now"))
    elif pet.hunger >= 70:
        recommendations.append(_("buddy_tip_feed"))

    if pet.happiness <= 35:
        recommendations.append(_("buddy_tip_play_soft"))
    elif pet.happiness <= 55:
        recommendations.append(_("buddy_tip_play"))

    if mood in {"restless", "starving"}:
        recommendations.append(_("buddy_tip_watch"))

    if get_llm_config() is not None:
        recommendations.append(_("buddy_tip_talk_llm"))
    else:
        recommendations.append(_("buddy_tip_llm_status"))

    if pet.core_memories or pet.project_memories:
        recommendations.append(_("buddy_tip_memory"))

    if pet.accessory == "none":
        recommendations.append(_("buddy_tip_dress"))

    return recommendations[:4]


def _show_buddy_overview(pet: Pet) -> None:
    config = get_llm_config()
    lines = [
        _("buddy_summary", mood=_("mood_" + pet_mood(pet)), hunger=pet.hunger, happiness=pet.happiness),
        _("buddy_llm_on", model=config.model) if config is not None else _("buddy_llm_off"),
        _("buddy_memory_summary", core=len(pet.core_memories), project=len(pet.project_memories)),
    ]
    snapshot = _buddy_project_snapshot()
    if snapshot is not None:
        dirty = snapshot.staged_files + snapshot.unstaged_files + snapshot.untracked_files
        lines.append(_("buddy_project_summary", repo=snapshot.repo_name, branch=snapshot.branch, dirty=dirty))
        if snapshot.latest_commit is not None:
            lines.append(
                _("buddy_project_commit", short_hash=snapshot.latest_commit.short_hash, subject=snapshot.latest_commit.subject)
            )
    recommendations = _buddy_recommendations(pet)
    if recommendations:
        lines.append(_("buddy_suggest_label"))
        lines.extend(f"- {item}" for item in recommendations)
    shortcuts = _buddy_shortcuts(pet)
    if shortcuts:
        lines.append(_("buddy_quick_actions_label"))
        lines.extend(
            f"{idx}. [{key}] {label}  ->  {command}" if key else f"{idx}. {label}  ->  {command}"
            for idx, (key, label, command) in enumerate(shortcuts, start=1)
        )
        lines.append(_("buddy_quick_actions_hint"))
    console.print(Panel(Text("\n".join(lines)), title=_("buddy_overview_title"), border_style="cyan"))


def _refresh_buddy_overview() -> Pet:
    pet = _require_pet()
    _sync_project_context(pet, promote_change=False)
    save_pet(pet)
    _show_buddy_overview(pet)
    return pet


def _ensure_buddy_pet() -> Pet:
    pet = load_pet()
    if pet is None:
        console.print(f"[cyan]{_('auto_hatching')}[/cyan]")
        hatch(show_animation=False)
    return _require_pet()


def _run_buddy_shell() -> None:
    pet = _ensure_buddy_pet()
    prompt_frame = 0
    console.print(
        Panel.fit(
            _("buddy_online", name=pet.name),
            title="1pet 伙伴",
            border_style=RARITY_COLORS[pet.rarity],
        )
    )
    _show_status(pet)
    _show_buddy_overview(pet)
    while True:
        try:
            pet = _require_pet()
            raw = console.input(prompt_pet_label(pet, prompt_frame))
            prompt_frame += 1
        except (EOFError, KeyboardInterrupt):
            console.print(f"\n[dim]{_('buddy_shell_closed')}[/dim]")
            return

        raw = raw.strip()
        if not raw:
            continue
        shortcut_entries = _buddy_shortcuts(_require_pet())
        if raw in {"1", "2", "3", "4"}:
            index = int(raw) - 1
            if index < len(shortcut_entries):
                raw = shortcut_entries[index][2]
                console.print(f"[dim]{_('buddy_running_shortcut', index=index + 1, command=raw)}[/dim]")
        else:
            dynamic_aliases = {key: command for key, _label, command in shortcut_entries if key}
            alias_map = _static_buddy_aliases()
            alias_map.update(dynamic_aliases)
            lowered = raw.lower()
            if lowered in alias_map:
                raw = alias_map[lowered]
        try:
            parts = shlex.split(raw)
        except ValueError as exc:
            console.print(f"[red]{_('parse_error', exc=exc)}[/red]")
            continue

        command = parts[0].lower()
        args = parts[1:]
        try:
            if command in ("exit", "quit", "q"):
                console.print(f"[dim]{_('see_you_next_time')}[/dim]")
                return
            if command in ("help", "h", "?"):
                _show_buddy_help()
                continue
            if command in ("status", "s"):
                status()
                pet = _refresh_buddy_overview()
                continue
            if command in ("memory", "mem", "m"):
                memory()
                pet = _refresh_buddy_overview()
                continue
            if command in ("feed", "f"):
                feed(" ".join(args) if args else "snack")
                pet = _refresh_buddy_overview()
                continue
            if command in ("play", "p"):
                play(args[0] if args else "chaos")
                pet = _refresh_buddy_overview()
                continue
            if command in ("talk", "t"):
                talk(" ".join(args) if args else None)
                pet = _refresh_buddy_overview()
                continue
            if command in ("checkin", "c"):
                checkin()
                pet = _refresh_buddy_overview()
                continue
            if command in ("llm-status", "brain", "l"):
                llm_status()
                pet = _refresh_buddy_overview()
                continue
            if command in ("react", "g"):
                react(" ".join(args) if args else ".")
                pet = _refresh_buddy_overview()
                continue
            if command in ("project", "j"):
                project(" ".join(args) if args else ".")
                pet = _refresh_buddy_overview()
                continue
            if command in ("dress", "d"):
                if not args:
                    console.print(f"[yellow]选择一个配件:[/yellow] {', '.join(ACCESSORIES)}.")
                    continue
                dress(" ".join(args))
                pet = _refresh_buddy_overview()
                continue
            if command in ("watch", "w"):
                cycles = 6
                speed = 0.14
                if args:
                    cycles = int(args[0])
                if len(args) > 1:
                    speed = float(args[1])
                watch(cycles=cycles, speed=speed)
                pet = _refresh_buddy_overview()
                continue
            if command in ("reroll", "hatch", "r"):
                reroll = command == "reroll" or "--reroll" in args
                hatch(reroll=reroll, show_animation=False)
                pet = _refresh_buddy_overview()
                continue
            console.print(f"[red]{_('unknown_command', command=command)}[/red]")
            _show_buddy_help()
        except ValueError as exc:
            console.print(f"[red]{_('invalid_value', exc=exc)}[/red]")
        except typer.Exit:
            continue


@app.command()
def hatch(
    reroll: bool = typer.Option(False, "--reroll", help=_("hatch_reroll_help")),
    seed: Optional[str] = typer.Option(None, "--seed", help=_("hatch_seed_help")),
    show_animation: bool = typer.Option(True, "--show-animation/--no-show-animation", help=_("hatch_animation_help")),
) -> None:
    """孵化一只新宠物或重新孵化当前宠物。"""
    existing = load_pet()
    owner = getpass.getuser()

    if existing and not reroll:
        console.print(f"[yellow]{_('pet_exists')}[/yellow]")
        _show_status(existing)
        raise typer.Exit()

    if existing:
        owner = existing.owner
        base_seed = existing.seed
        reroll_count = existing.reroll_count + 1
    else:
        base_seed = seed or secrets.token_hex(4)
        reroll_count = 0

    pet = generate_pet(owner=owner, seed=base_seed, reroll_count=reroll_count)
    if existing:
        pet.accessory = existing.accessory
        pet.memories = existing.memories[-4:] + [f"重新孵化成为 {pet.rarity} {pet.species}。"]
        pet.recent_chats = existing.recent_chats[-4:]
        pet.core_memories = existing.core_memories[-LONG_MEMORY_LIMIT:]
        pet.project_memories = existing.project_memories[-LONG_MEMORY_LIMIT:]
        pet.active_project_summary = existing.active_project_summary
        pet.active_project_path = existing.active_project_path
        pet.active_project_fingerprint = existing.active_project_fingerprint
    save_pet(pet)

    console.print(
        Panel.fit(
            _("hatch_complete", name=pet.name, rarity=pet.rarity, species=pet.species),
            title=_("hatch_title"),
            border_style=RARITY_COLORS[pet.rarity],
        )
    )
    if show_animation:
        animate_pet(console, pet, cycles=3, speed=0.12)


@app.command()
def status() -> None:
    """显示当前宠物及其状态。"""
    _show_status(_require_pet())


@app.command()
def memory() -> None:
    """显示宠物当前的短期与长期记忆。"""
    _show_memory(_require_pet())


@app.command()
def feed(food: str = typer.Argument("snack", help=_('feed_food_help'))) -> None:
    """喂食宠物以减少饥饿并增加快乐。"""
    pet = _require_pet()
    pet.hunger = _clamp(pet.hunger - 18)
    pet.happiness = _clamp(pet.happiness + 10)
    pet.stats["PATIENCE"] = _clamp(pet.stats["PATIENCE"] + 1)
    save_pet(pet)
    console.print(f"[green]{_('feed_message', name=pet.name, food=food, hunger=pet.hunger, happiness=pet.happiness)}[/green]")
    animate_interaction(console, pet, "feed")
    comment, llm_used = _generate_interaction_comment(pet, "feed", food, generate_rule_based_feed_comment)
    memory = comment.memory
    if llm_used:
        memory = "使用 LLM 评价了食物。 " + memory
    _record_memory(pet, memory)
    save_pet(pet)
    _show_interaction_comment(pet, comment, llm_used=llm_used, title_key="feed_reaction_title")


@app.command()
def play(activity: str = typer.Argument("chaos", help=_('play_activity_help'))) -> None:
    """与宠物玩耍以提升属性。"""
    pet = _require_pet()
    gains = {
        "chaos": ("CHAOS", 4),
        "puzzle": ("DEBUGGING", 4),
        "nap": ("PATIENCE", 3),
        "roast": ("SNARK", 4),
        "zen": ("WISDOM", 4),
    }
    chosen = activity.lower()
    if chosen not in gains:
        console.print(f"[red]{_('unknown_activity', activity=activity, options=', '.join(PLAY_OPTIONS))}[/red]")
        raise typer.Exit(code=1)
    key, gain = gains[chosen]
    pet.stats[key] = _clamp(pet.stats[key] + gain)
    pet.happiness = _clamp(pet.happiness + 12)
    pet.hunger = _clamp(pet.hunger + 8)
    if pet.happiness >= 85:
        pet.level += 1
        pet.happiness = 70
    save_pet(pet)
    console.print(f"[cyan]{_('play_message', name=pet.name, activity=activity, stat=key, gain=gain)}[/cyan]")
    animate_interaction(console, pet, "play")
    comment, llm_used = _generate_interaction_comment(pet, "play", chosen, generate_rule_based_play_comment)
    memory = comment.memory
    if llm_used:
        memory = "使用 LLM 点评了玩耍。 " + memory
    _record_memory(pet, memory)
    save_pet(pet)
    _show_interaction_comment(pet, comment, llm_used=llm_used, title_key="play_reaction_title")


@app.command()
def talk(
    message: Optional[str] = typer.Argument(None, help=_('talk_message_help')),
    use_llm: bool = typer.Option(True, "--llm/--no-llm", help=_('talk_llm_help')),
) -> None:
    """让你的宠物回应你。"""
    pet = _require_pet()
    _sync_project_context(pet)
    llm_used = False
    if use_llm:
        try:
            result = generate_llm_dialogue(pet, message)
            llm_used = True
        except LLMError as exc:
            result = generate_rule_based_talk(pet, message)
            console.print(f"[yellow]{_('llm_unavailable', exc=exc)}[/yellow]")
    else:
        result = generate_rule_based_talk(pet, message)

    changes = _apply_talk_result(pet, result)
    memory = result.memory
    if llm_used:
        memory = "使用 LLM 聊天。 " + memory
    _record_memory(pet, memory)
    _record_recent_chat(pet, message, result.reply, "LLM" if llm_used else "rules")
    for fact in _extract_core_facts(message):
        _remember_core_memory(pet, fact)
    save_pet(pet)
    animate_interaction(console, pet, "talk")
    title = f"{pet.name} 说"
    source_label = _("reply_source_llm") if llm_used else _("reply_source_rules")
    title = title + f" [{source_label}]"
    body = result.reply if llm_used else f"{_('rules_fallback_notice')}\n\n{result.reply}"
    console.print(Panel(body, title=title, border_style=RARITY_COLORS[pet.rarity]))
    console.print(f"[cyan]{_compact_changes_line(changes)}[/cyan]")
    _print_compact_state(pet)


@app.command(name="llm-status")
def llm_status() -> None:
    """显示 LLM 模式是否已配置。"""
    console.print(Panel(llm_status_message(), title=_('llm_status_title'), border_style="cyan"))


@app.command()
def checkin() -> None:
    """每日签到以获得连续奖励。"""
    pet = _require_pet()
    today = _today()
    last_day = _parse_date(pet.last_checkin_date)

    if last_day == today:
        console.print(f"[yellow]{_('already_checked_in', name=pet.name, streak=pet.checkin_streak)}[/yellow]")
        raise typer.Exit()

    if last_day == today - timedelta(days=1):
        pet.checkin_streak += 1
    else:
        pet.checkin_streak = 1

    pet.last_checkin_date = today.isoformat()
    pet.happiness = _clamp(pet.happiness + 8 + min(7, pet.checkin_streak))
    pet.hunger = _clamp(pet.hunger + 3)
    bonus_stat = "WISDOM" if pet.checkin_streak % 3 == 0 else "PATIENCE"
    pet.stats[bonus_stat] = _clamp(pet.stats[bonus_stat] + 2)
    _record_memory(pet, f"签到第 {pet.checkin_streak} 天。")
    save_pet(pet)

    console.print(f"[green]{_('checkin_message', name=pet.name, date=today.isoformat(), streak=pet.checkin_streak, stat=bonus_stat)}[/green]")
    animate_interaction(console, pet, "checkin")
    _print_compact_state(pet)


@app.command()
def react(
    repo: str = typer.Argument(".", help=_('react_repo_help')),
) -> None:
    """让你的宠物对最新的 git 提交做出反应。"""
    pet = _require_pet()
    _sync_project_context(pet, repo)
    try:
        commit = inspect_latest_commit(repo)
    except GitInspectionError as exc:
        console.print(f"[red]{_('git_inspect_failed', exc=exc)}[/red]")
        raise typer.Exit(code=1)

    repeated = pet.last_commit_hash == commit.commit_hash
    line = choose_commit_reaction(pet, commit)
    if repeated:
        reward_note = _('repeated_commit')
    else:
        pet.last_commit_hash = commit.commit_hash
        pet.stats["DEBUGGING"] = _clamp(pet.stats["DEBUGGING"] + 2)
        pet.happiness = _clamp(pet.happiness + 5)
        _record_memory(pet, f"对提交 {commit.short_hash} 做出了反应。")
        _remember_project_memory(pet, f"项目最近出现了提交 {commit.short_hash}：{commit.subject}")
        save_pet(pet)
        reward_note = _('commit_reward')

    summary = (
        _("react_commit_summary", short_hash=commit.short_hash, author=commit.author, subject=commit.subject)
        + " | "
        + _("react_commit_stats", files=commit.files_changed, insertions=commit.insertions, deletions=commit.deletions)
    )
    animate_interaction(console, pet, "react")
    console.print(f"[blue]{summary}[/blue]")
    console.print(f"[{RARITY_COLORS[pet.rarity]}]{_('pet_reacts_title', name=pet.name)}：[/{RARITY_COLORS[pet.rarity]}] {_compact_text(line)} {reward_note}")
    _print_compact_state(pet)


@app.command()
def project(
    repo: str = typer.Argument(".", help=_('react_repo_help')),
) -> None:
    """让宠物点评当前代码项目状态。"""
    pet = _require_pet()
    try:
        snapshot = inspect_repo_snapshot(repo)
    except GitInspectionError as exc:
        console.print(f"[red]{_('git_inspect_failed', exc=exc)}[/red]")
        raise typer.Exit(code=1)

    dirty = snapshot.staged_files + snapshot.unstaged_files + snapshot.untracked_files
    _sync_project_context(pet, repo)

    pet.stats["DEBUGGING"] = _clamp(pet.stats["DEBUGGING"] + 1)
    if dirty == 0:
        pet.happiness = _clamp(pet.happiness + 2)
        reward_note = _("project_reward_clean")
    else:
        pet.hunger = _clamp(pet.hunger + 1)
        reward_note = _("project_reward_dirty")
    _record_memory(pet, f"巡视了项目 {snapshot.repo_name}，分支 {snapshot.branch}，脏文件 {dirty} 个。")
    _remember_project_memory(pet, _project_summary(snapshot))
    save_pet(pet)

    line = choose_repo_reaction(pet, snapshot)
    animate_interaction(console, pet, "react", cycles=1, speed=0.08)
    console.print(f"[blue]{_('project_snapshot_compact', repo=snapshot.repo_name, branch=snapshot.branch, staged=snapshot.staged_files, unstaged=snapshot.unstaged_files, untracked=snapshot.untracked_files)}[/blue]")
    if snapshot.latest_commit is not None:
        console.print(f"[blue]{_('project_latest_compact', short_hash=snapshot.latest_commit.short_hash, subject=snapshot.latest_commit.subject)}[/blue]")
    console.print(f"[{RARITY_COLORS[pet.rarity]}]{_('project_review_title', name=pet.name)}：[/{RARITY_COLORS[pet.rarity]}] {_compact_text(line)} {reward_note}")
    _print_compact_state(pet)


@app.command()
def watch(
    cycles: int = typer.Option(10, "--cycles", min=1, help=_('watch_cycles_help')),
    speed: float = typer.Option(0.14, "--speed", min=0.05, help=_('watch_speed_help')),
) -> None:
    """观看宠物的 idle 动画循环。"""
    animate_pet(console, _require_pet(), cycles=cycles, speed=speed)


@app.command()
def dress(
    accessory: str = typer.Argument(..., help=_('dress_accessory_help'))
) -> None:
    """装备一个装饰性配件。"""
    pet = _require_pet()
    chosen = accessory.lower()
    if chosen not in ACCESSORIES:
        console.print(f"[red]{_('unknown_accessory', accessory=accessory, options=', '.join(ACCESSORIES))}[/red]")
        raise typer.Exit(code=1)
    pet.accessory = chosen
    save_pet(pet)
    console.print(f"[bold]{_('dress_message', name=pet.name, accessory=chosen)}[/bold]")
    animate_interaction(console, pet, "dress")
    comment, llm_used = _generate_interaction_comment(pet, "dress", chosen, generate_rule_based_dress_comment)
    memory = comment.memory
    if llm_used:
        memory = "使用 LLM 点评了新装扮。 " + memory
    _record_memory(pet, memory)
    save_pet(pet)
    _show_interaction_comment(pet, comment, llm_used=llm_used, title_key="dress_reaction_title")


@app.command()
def buddy() -> None:
    """启动交互式伙伴 shell。"""
    _run_buddy_shell()


@app.command()
def rename(new_name: str = typer.Argument(..., help=_('rename_name_help'))) -> None:
    """给你的宠物取个新名字。"""
    pet = _require_pet()
    old_name = pet.name
    pet.name = new_name
    _record_memory(pet, f"改名为 {new_name}。")
    save_pet(pet)
    console.print(f"[bold cyan]{_('rename_message', old_name=old_name, new_name=new_name)}[/bold cyan]")


@app.callback(invoke_without_command=True)
def main(ctx: typer.Context) -> None:
    """养育一只小小的终端宠物。"""
    if ctx.invoked_subcommand is None:
        _run_buddy_shell()


def run() -> None:
    app()
