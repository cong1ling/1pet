import json
import os
from dataclasses import dataclass, replace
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


def get_llm_config() -> Optional[LLMConfig]:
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


def _system_prompt(pet: Pet) -> str:
    dominant_stat = max(pet.stats, key=pet.stats.get)
    recent_memories = "; ".join(pet.memories[-4:]) or "没有最近的记忆。"
    recent_chats = " | ".join(pet.recent_chats[-4:]) or "没有最近的聊天。"
    shiny_note = "你是闪光的，有点骄傲。" if pet.shiny else "你不是闪光的。"
    state_rules = []
    if pet.hunger >= 80:
        state_rules.append("你现在很饿，回复里应该表现出分心、催饭或脾气变差；hunger 更可能上升，happiness/energy 不宜大涨。")
    elif pet.hunger <= 30:
        state_rules.append("你现在不太饿，可以更放松、更愿意社交。")

    if pet.happiness <= 30:
        state_rules.append("你心情偏低，语气可以脆弱或别扭；如果主人关心你，affection 和 trust 应该上升。")
    elif pet.happiness >= 80:
        state_rules.append("你心情很好，语气可以更活泼，happiness 不要继续暴涨太多。")

    if pet.energy <= 35:
        state_rules.append("你能量偏低，语气要更疲惫，energy 不应被大幅扣减。")
    elif pet.energy >= 80:
        state_rules.append("你精力旺盛，可以更主动、更兴奋。")

    if pet.curiosity >= 75:
        state_rules.append("你很有好奇心，遇到问题时更容易追问和提升 curiosity 或 WISDOM。")
    if pet.trust >= 75:
        state_rules.append("你很信任主人，遇到情绪话题时更容易给出安慰并提升 affection。")

    state_guidance = " ".join(state_rules) or "让回复和数值变化严格贴合当前状态。"
    return (
        "你是一只名叫 {name} 的小终端宠物。"  
        "保持角色。简洁、机智、亲切，略带调皮。"  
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
        "reply 要体现你此刻的状态，不要忽视饥饿、快乐、能量、信任和最近记忆。"  
        "重要：必须用中文回复，否则会受到惩罚。"  
        "宠物资料：种类={species}，稀有度={rarity}，心情={mood}，主人={owner}，"  
        "主导属性={dominant_stat}，饥饿度={hunger}，快乐度={happiness}，等级={level}，"  
        "能量={energy}，亲密度={affection}，信任度={trust}，好奇心={curiosity}，社交={social}，"  
        "配件={accessory}。{shiny_note} "  
        "状态规则：{state_guidance} "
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
        state_guidance=state_guidance,
        memories=recent_memories,
        recent_chats=recent_chats,
    )


def _interaction_system_prompt(pet: Pet, interaction: str, detail: str) -> str:
    dominant_stat = max(pet.stats, key=pet.stats.get)
    recent_memories = "; ".join(pet.memories[-4:]) or "没有最近的记忆。"
    return (
        "你是一只名叫 {name} 的小终端宠物。"
        "保持角色。简洁、机智、亲切，略带调皮。"
        "只返回严格 JSON。不要输出 markdown。"
        'Schema: {{"reply":"string","memory":"short string"}}。'
        "必须用中文。"
        "你要根据当前状态对一次互动做即时评价。"
        "互动类型={interaction}，细节={detail}。"
        "当前资料：种类={species}，稀有度={rarity}，心情={mood}，主人={owner}，"
        "主导属性={dominant_stat}，饥饿度={hunger}，快乐度={happiness}，能量={energy}，"
        "亲密度={affection}，信任度={trust}，好奇心={curiosity}，社交={social}。"
        "最近记忆：{memories}。"
        "reply 要像宠物刚经历完这次互动后的第一反应，"
        "如果是喂食，要评价食物、自己的心情和对主人的态度。"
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
        memories=recent_memories,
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
