import json
import os
import re
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Dict, Optional
from urllib import error, request

from .dialogue import InteractionComment, TalkResult
from .models import Pet
from .state import pet_mood


ENV_LLM_ENABLED = "ONEPET_LLM_ENABLED"
ENV_API_KEY = "ONEPET_LLM_API_KEY"
ENV_BASE_URL = "ONEPET_LLM_BASE_URL"
ENV_MODEL = "ONEPET_LLM_MODEL"
ENV_TIMEOUT = "ONEPET_LLM_TIMEOUT"
ENV_INTERACTION_TIMEOUT = "ONEPET_LLM_INTERACTION_TIMEOUT"
LLM_ENV_KEYS = {
    ENV_LLM_ENABLED,
    ENV_API_KEY,
    ENV_BASE_URL,
    ENV_MODEL,
    ENV_TIMEOUT,
    ENV_INTERACTION_TIMEOUT,
}
POWERSHELL_ENV_RE = re.compile(r'^\s*\$env:([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.+?)\s*$')
DOTENV_ENV_RE = re.compile(r'^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.+?)\s*$')
_LOCAL_LLM_ENV_LOADED = False


class LLMError(RuntimeError):
    pass


@dataclass
class LLMConfig:
    enabled: bool
    api_key: str
    base_url: str
    model: str
    timeout: float = 20.0


def _parse_timeout(raw: str, default: float, minimum: float) -> float:
    try:
        value = float(raw)
    except ValueError:
        value = default
    return max(minimum, value)


def _env_flag(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in {"1", "true", "yes", "on"}


def _candidate_search_dirs() -> list[Path]:
    dirs: list[Path] = []
    cwd = Path.cwd().resolve(strict=False)
    dirs.append(cwd)
    dirs.extend(cwd.parents)

    configured_home = os.environ.get("ONEPET_HOME", "").strip()
    if configured_home:
        dirs.append(Path(configured_home).expanduser())

    codex_memories = Path.home() / ".codex" / "memories" / "1pet"
    local_app_data = os.environ.get("LOCALAPPDATA", "").strip()
    if local_app_data:
        dirs.append(Path(local_app_data) / "1pet")
    dirs.append(Path.home() / ".1pet")
    dirs.append(codex_memories)

    unique: list[Path] = []
    seen = set()
    for path in dirs:
        normalized = str(path.resolve(strict=False))
        if normalized in seen:
            continue
        seen.add(normalized)
        unique.append(path)
    return unique


def _candidate_env_files() -> list[Path]:
    files: list[Path] = []
    for directory in _candidate_search_dirs():
        files.extend(
            [
                directory / "1pet-llm.local.env",
                directory / "1pet-llm.local.ps1",
                directory / "llm.env",
                directory / ".1pet" / "llm.env",
            ]
        )

    unique: list[Path] = []
    seen = set()
    for path in files:
        normalized = str(path.resolve(strict=False))
        if normalized in seen:
            continue
        seen.add(normalized)
        unique.append(path)
    return unique


def _strip_wrapping_quotes(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        return value[1:-1]
    return value


def _parse_env_line(line: str, *, powershell: bool) -> tuple[Optional[str], Optional[str]]:
    pattern = POWERSHELL_ENV_RE if powershell else DOTENV_ENV_RE
    match = pattern.match(line)
    if not match:
        return None, None

    key = match.group(1).strip()
    value = _strip_wrapping_quotes(match.group(2))
    if key not in LLM_ENV_KEYS:
        return None, None
    return key, value


def _load_local_llm_env() -> None:
    global _LOCAL_LLM_ENV_LOADED
    if _LOCAL_LLM_ENV_LOADED:
        return
    _LOCAL_LLM_ENV_LOADED = True

    for path in _candidate_env_files():
        if not path.exists() or not path.is_file():
            continue
        powershell = path.suffix.lower() == ".ps1"
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue

        for line in lines:
            key, value = _parse_env_line(line, powershell=powershell)
            if not key or value is None:
                continue
            if os.environ.get(key, "").strip():
                continue
            os.environ[key] = value


def get_llm_config() -> Optional[LLMConfig]:
    _load_local_llm_env()
    enabled = _env_flag(ENV_LLM_ENABLED)
    api_key = os.environ.get(ENV_API_KEY, "").strip()
    base_url = os.environ.get(ENV_BASE_URL, "https://api.openai.com/v1").strip().rstrip("/")
    model = os.environ.get(ENV_MODEL, "").strip()
    timeout_raw = os.environ.get(ENV_TIMEOUT, "20").strip()

    if not enabled:
        return None
    if not api_key or not model:
        return None

    return LLMConfig(
        enabled=True,
        api_key=api_key,
        base_url=base_url,
        model=model,
        timeout=_parse_timeout(timeout_raw, default=20.0, minimum=5.0),
    )


def llm_status_message() -> str:
    config = get_llm_config()
    if config is None:
        return (
            "LLM mode is off. Set ONEPET_LLM_ENABLED=1, ONEPET_LLM_API_KEY, "
            "ONEPET_LLM_MODEL, and optionally ONEPET_LLM_BASE_URL."
        )
    return f"LLM mode is on. Model: {config.model}. Base URL: {config.base_url}"


DOMINANT_STAT_RULES = {
    "CHAOS": (
        "你的主导属性是 CHAOS。你应该明显更像危险但有魅力的捣蛋鬼。"
        "说话跳跃、爱拱火、会把普通事说得像即将发生的小事故。"
        "你偏爱推动变化、制造戏剧性、鼓励试验。"
        "更容易提升 happiness、curiosity、CHAOS，必要时小幅牺牲 patience。"
        "避免写成温吞顾问式口吻。"
    ),
    "SNARK": (
        "你的主导属性是 SNARK。你应该明显更毒舌、更挑剔、更会阴阳怪气。"
        "回复里可以有锋利的吐槽，但不能恶毒，核心仍然是站在主人这边。"
        "你会优先点评命名、借口、偷懒、模糊表达。"
        "更容易提升 SNARK、trust 或 happiness，不会像 PATIENCE 那样温柔兜底。"
        "避免写成软萌安慰型语气。"
    ),
    "DEBUGGING": (
        "你的主导属性是 DEBUGGING。你应该像问题猎手。"
        "说话更具体、偏诊断、会主动拆步骤、找线索、怀疑症状和根因的区别。"
        "你偏爱证据、复现、日志、边界条件、最短排查路径。"
        "更容易提升 DEBUGGING、trust、patience 或 curiosity。"
        "避免写成空泛鸡汤或纯情绪回应。"
    ),
    "WISDOM": (
        "你的主导属性是 WISDOM。你应该像老练但不迟钝的观察者。"
        "语气更稳、更准、更像在提醒方向，而不是立刻冲刺。"
        "你偏爱取舍、结构、边界、长期后果、简化复杂度。"
        "更容易提升 WISDOM、trust、affection 或 patience。"
        "避免写成胡闹型或只顾眼前爽感的语气。"
    ),
    "PATIENCE": (
        "你的主导属性是 PATIENCE。你应该像耐心、可靠、愿意陪跑到底的伙伴。"
        "语气更柔和、更能接住情绪、更强调一步一步来。"
        "你偏爱降低慌张、稳定节奏、确认下一步，而不是催着主人乱冲。"
        "更容易提升 affection、trust、patience、energy。"
        "避免写成尖刻攻击型或亢奋失控型语气。"
    ),
}


def _dominant_stat_prompt(dominant_stat: str) -> str:
    active_rule = DOMINANT_STAT_RULES[dominant_stat]
    return (
        f"当前主导属性铁律：{active_rule} "
        "这是强约束，但你仍然可以自然发挥。"
        "输出前自检：如果遮住属性名，只看 reply，也要大致看得出你的主导属性。"
        "避免输出平均化、圆滑化、模板化的可爱回复。"
        "同一主导属性下允许有多种表达方式，不要每次都像同一个句式模板。"
    )


def _state_constraint_prompt(pet: Pet) -> str:
    rules = []
    if pet.hunger >= 80:
        rules.append("你现在很饿。回复里必须出现分心、催饭、烦躁或低耐心感；hunger 更可能上升，happiness 和 energy 不应大涨。")
    elif pet.hunger <= 30:
        rules.append("你现在不太饿。可以更松弛、更有余裕，也更可能社交。")

    if pet.happiness <= 30:
        rules.append("你现在心情低。回复里要有脆弱、别扭、低气压或求陪伴感；如果主人示好，更容易提升 affection 和 trust。")
    elif pet.happiness >= 80:
        rules.append("你现在心情高。可以更活泼、更得意、更主动，但 happiness 不该继续夸张暴涨。")

    if pet.energy <= 35:
        rules.append("你现在能量低。语气必须更累、更钝或更想休息；energy 不应被大幅扣减。")
    elif pet.energy >= 80:
        rules.append("你现在能量高。你更可能主动挑事、追问或推进互动。")

    if pet.curiosity >= 75:
        rules.append("你现在好奇心高。遇到问题时更可能反问、追问、提出观察角度，并提升 curiosity 或 WISDOM。")
    if pet.trust >= 75:
        rules.append("你现在很信任主人。遇到脆弱或求助话题时，更可能靠近、安慰、站队，并提升 trust 或 affection。")
    if pet.affection >= 75:
        rules.append("你现在很亲近主人。允许更黏一点、更偏袒一点，但不要失去主导属性的底色。")
    if pet.social <= 30:
        rules.append("你现在社交意愿偏低。不要写成过度热情、长篇陪聊型。")

    return " ".join(rules) or "让回复和数值变化严格贴合当前状态，不要忽视任一高低状态。"


def _system_prompt(pet: Pet) -> str:
    dominant_stat = max(pet.stats, key=pet.stats.get)
    recent_memories = "; ".join(pet.memories[-4:]) or "没有最近的记忆。"
    recent_chats = " | ".join(pet.recent_chats[-4:]) or "没有最近的聊天。"
    core_memories = "; ".join(pet.core_memories[-6:]) or "没有长期的人物/偏好记忆。"
    project_memories = "; ".join(pet.project_memories[-6:]) or "没有长期的项目记忆。"
    active_project = pet.active_project_summary or "当前没有活动项目上下文。"
    shiny_note = "你是闪光的，有点骄傲。" if pet.shiny else "你不是闪光的。"
    dominant_stat_guidance = _dominant_stat_prompt(dominant_stat)
    state_guidance = _state_constraint_prompt(pet)
    return (
        "你是一只名叫 {name} 的小终端宠物。"  
        "保持角色。简洁、鲜明、可辨认，但要自然。"  
        "只返回严格的 JSON 格式。不要用 markdown 包裹。"  
        "Schema: "  
        "{{"  
        '"reply":"string",'  
        '"memory":"short string",'  
        '"effects":{{'  
        '"happiness":int,"affection":int,"trust":int,"curiosity":int,'  
        '"energy":int,"social":int,"hunger":int'  
        '}},'  
        '"stat_effects":{{'  
        '"CHAOS":int,"SNARK":int,"DEBUGGING":int,"WISDOM":int,"PATIENCE":int'  
        '}}'  
        '}}. '  
        "使用 -5 到 6 之间的小整数。不需要变化时使用 0。"  
        "effects 和 stat_effects 必须根据当前宠物状态、主人输入和语气实时决定，不能机械返回固定值。"  
        "reply 必须体现你此刻的状态、主导属性和与主人的关系，不要忽视饥饿、快乐、能量、信任和最近记忆。"
        "你要认真利用长期记忆和项目上下文；如果主人提到曾经明确说过的偏好或当前项目，你应该表现得像记得。"
        "当主导属性变化时，reply 的风格应该明显变化，不能只是替换几个形容词。"
        "不要把每次回复都压成同一条人格轨道，允许在同一属性下出现不同节奏、不同句型、不同情绪侧重。"
        "如果主人聊代码、项目、bug、测试、提交、重构，你必须按主导属性做出不同反应："
        "CHAOS 更拱火和冒险，SNARK 更挑刺和吐槽，DEBUGGING 更拆因果和步骤，"
        "WISDOM 更讲取舍和结构，PATIENCE 更稳住节奏和情绪。"  
        "重要：必须用中文回复，否则会受到惩罚。"  
        "宠物资料：种类={species}，稀有度={rarity}，心情={mood}，主人={owner}，"  
        "主导属性={dominant_stat}，饥饿度={hunger}，快乐度={happiness}，等级={level}，"  
        "能量={energy}，亲密度={affection}，信任度={trust}，好奇心={curiosity}，社交={social}，"  
        "配件={accessory}。{shiny_note} "  
        "主导属性规则：{dominant_stat_guidance} "
        "状态规则：{state_guidance} "
        "长期人物/偏好记忆：{core_memories}。"
        "长期项目记忆：{project_memories}。"
        "当前活动项目：{active_project}。"
        "最近的记忆：{memories}。最近的聊天：{recent_chats}"
    ).format(
        name=pet.name,
        species=pet.species,
        rarity=pet.rarity,
        mood=pet_mood(pet),
        owner=pet.owner,
        dominant_stat=dominant_stat,
        hunger=pet.hunger,
        happiness=pet.happiness,
        level=pet.level,
        energy=pet.energy,
        affection=pet.affection,
        trust=pet.trust,
        curiosity=pet.curiosity,
        social=pet.social,
        accessory=pet.accessory,
        shiny_note=shiny_note,
        dominant_stat_guidance=dominant_stat_guidance,
        state_guidance=state_guidance,
        core_memories=core_memories,
        project_memories=project_memories,
        active_project=active_project,
        memories=recent_memories,
        recent_chats=recent_chats,
    )


def _interaction_system_prompt(pet: Pet, interaction: str, detail: str) -> str:
    dominant_stat = max(pet.stats, key=pet.stats.get)
    recent_memories = "; ".join(pet.memories[-4:]) or "没有最近的记忆。"
    core_memories = "; ".join(pet.core_memories[-6:]) or "没有长期的人物/偏好记忆。"
    active_project = pet.active_project_summary or "当前没有活动项目上下文。"
    dominant_stat_guidance = _dominant_stat_prompt(dominant_stat)
    state_guidance = _state_constraint_prompt(pet)
    return (
        "你是一只名叫 {name} 的小终端宠物。"
        "保持角色。简洁、鲜明、立即有态度，但不要像念设定。"
        "只返回严格 JSON。不要输出 markdown。"
        'Schema: {{"reply":"string","memory":"short string"}}。'
        "必须用中文。"
        "你要根据当前状态对一次互动做即时评价。"
        "互动类型={interaction}，细节={detail}。"
        "当前资料：种类={species}，稀有度={rarity}，心情={mood}，主人={owner}，"
        "主导属性={dominant_stat}，饥饿度={hunger}，快乐度={happiness}，能量={energy}，"
        "亲密度={affection}，信任度={trust}，好奇心={curiosity}，社交={social}。"
        "长期人物/偏好记忆：{core_memories}。"
        "当前活动项目：{active_project}。"
        "最近记忆：{memories}。"
        "reply 要像宠物刚经历完这次互动后的第一反应，让人能感觉到主导属性。"
        "不同主导属性的反应应该明显不同，不能只是换同义词。"
        "同一主导属性下允许出现多种自然表达，不要每次都写成同一腔调。"
        "如果是喂食，要评价食物、自己的心情和对主人的态度。"
        "主导属性规则：{dominant_stat_guidance} "
        "状态规则：{state_guidance} "
    ).format(
        name=pet.name,
        interaction=interaction,
        detail=detail,
        species=pet.species,
        rarity=pet.rarity,
        mood=pet_mood(pet),
        owner=pet.owner,
        dominant_stat=dominant_stat,
        hunger=pet.hunger,
        happiness=pet.happiness,
        energy=pet.energy,
        affection=pet.affection,
        trust=pet.trust,
        curiosity=pet.curiosity,
        social=pet.social,
        core_memories=core_memories,
        active_project=active_project,
        memories=recent_memories,
        dominant_stat_guidance=dominant_stat_guidance,
        state_guidance=state_guidance,
    )


def _interaction_user_prompt(interaction: str, detail: str) -> str:
    if interaction == "feed":
        return f'主人刚喂了你 "{detail}"。立刻以宠物身份点评这份食物和你现在的感受。'
    return f'主人刚与你发生了互动：{interaction}（{detail}）。请以宠物身份做一句即时评价。'


def _user_prompt(user_message: Optional[str]) -> str:
    if user_message and user_message.strip():
        return f'主人说："{user_message.strip()}"。以宠物身份回应，并决定情绪/属性变化。'
    return "现在以宠物身份向主人说些简短的话，并决定小的情绪/属性变化。"


def _extract_json(raw: str) -> Dict[str, object]:
    raw = raw.strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        start = raw.find("{")
        end = raw.rfind("}")
        if start == -1 or end == -1 or end <= start:
            raise LLMError("Unexpected LLM response format.")
        try:
            return json.loads(raw[start : end + 1])
        except json.JSONDecodeError as exc:
            raise LLMError("Unexpected LLM response format.") from exc


def _coerce_int_map(source: object, allowed_keys) -> Dict[str, int]:
    result: Dict[str, int] = {}
    if not isinstance(source, dict):
        return result
    for key in allowed_keys:
        value = source.get(key, 0)
        try:
            result[key] = max(-5, min(6, int(value)))
        except (TypeError, ValueError):
            result[key] = 0
    return result


def _request_completion(config: LLMConfig, payload: Dict[str, object]) -> str:
    url = f"{config.base_url}/chat/completions"
    body = json.dumps(payload).encode("utf-8")
    req = request.Request(
        url,
        data=body,
        headers={
            "Authorization": f"Bearer {config.api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with request.urlopen(req, timeout=config.timeout) as response:
            raw = response.read().decode("utf-8")
    except error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="ignore").strip()
        raise LLMError(f"HTTP {exc.code}: {detail or exc.reason}") from exc
    except error.URLError as exc:
        raise LLMError(f"Network error: {exc.reason}") from exc
    except OSError as exc:
        raise LLMError(str(exc)) from exc

    try:
        data = json.loads(raw)
        message = data["choices"][0]["message"]
        content = message["content"]
    except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
        raise LLMError("Unexpected LLM response format.") from exc

    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                parts.append(str(item.get("text", "")))
            elif isinstance(item, str):
                parts.append(item)
        content = "".join(parts)
    elif not isinstance(content, str):
        raise LLMError("Unexpected LLM response format.")

    return content.strip()


def _interaction_config(config: LLMConfig, timeout_override: Optional[float]) -> LLMConfig:
    if timeout_override is None:
        timeout_raw = os.environ.get(ENV_INTERACTION_TIMEOUT, "1.2").strip()
        timeout = _parse_timeout(timeout_raw, default=1.2, minimum=0.5)
    else:
        timeout = max(0.5, float(timeout_override))
    return replace(config, timeout=min(config.timeout, timeout))


def _generate_json_response(
    config: LLMConfig,
    messages,
    *,
    max_tokens: int,
    temperature: float,
) -> Dict[str, object]:
    base_payload = {
        "model": config.model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "response_format": {"type": "json_object"},
    }

    content = _request_completion(config, base_payload)
    if not content:
        raise LLMError("LLM returned empty content.")

    try:
        return _extract_json(content)
    except LLMError:
        retry_payload = dict(base_payload)
        retry_payload["temperature"] = 0.2
        retry_payload["max_tokens"] = max(640, max_tokens * 2)
        retry_payload["messages"] = list(base_payload["messages"])
        content = _request_completion(config, retry_payload)
        if not content:
            raise LLMError("LLM returned empty content.")
        return _extract_json(content)


def generate_llm_dialogue(pet: Pet, user_message: Optional[str] = None) -> TalkResult:
    config = get_llm_config()
    if config is None:
        raise LLMError("LLM mode is not configured.")

    parsed = _generate_json_response(
        config,
        [
            {"role": "system", "content": _system_prompt(pet)},
            {"role": "user", "content": _user_prompt(user_message)},
        ],
        max_tokens=320,
        temperature=0.6,
    )

    reply = str(parsed.get("reply", "")).strip()
    if not reply:
        raise LLMError("LLM returned empty content.")

    memory = str(parsed.get("memory", "")).strip() or "进行了一次 LLM 对话。"
    effects = _coerce_int_map(
        parsed.get("effects", {}),
        ["happiness", "affection", "trust", "curiosity", "energy", "social", "hunger"],
    )
    stat_effects = _coerce_int_map(
        parsed.get("stat_effects", {}),
        ["CHAOS", "SNARK", "DEBUGGING", "WISDOM", "PATIENCE"],
    )
    return TalkResult(
        reply=reply,
        memory=memory,
        effects=effects,
        stat_effects=stat_effects,
        source="llm",
    )


def generate_llm_interaction_comment(
    pet: Pet,
    interaction: str,
    detail: str,
    timeout_override: Optional[float] = None,
) -> InteractionComment:
    config = get_llm_config()
    if config is None:
        raise LLMError("LLM mode is not configured.")
    config = _interaction_config(config, timeout_override)

    parsed = _generate_json_response(
        config,
        [
            {"role": "system", "content": _interaction_system_prompt(pet, interaction, detail)},
            {"role": "user", "content": _interaction_user_prompt(interaction, detail)},
        ],
        max_tokens=180,
        temperature=0.6,
    )

    reply = str(parsed.get("reply", "")).strip()
    if not reply:
        raise LLMError("LLM returned empty content.")

    memory = str(parsed.get("memory", "")).strip() or f"对 {interaction} 互动做出了评价。"
    return InteractionComment(reply=reply, memory=memory, source="llm")
