from dataclasses import asdict, dataclass, field
from typing import Dict, List


@dataclass
class Pet:
    owner: str
    seed: str
    reroll_count: int
    species: str
    rarity: str
    shiny: bool
    name: str
    stats: Dict[str, int]
    hunger: int = 55
    happiness: int = 60
    energy: int = 72
    affection: int = 50
    trust: int = 50
    curiosity: int = 50
    social: int = 60
    level: int = 1
    accessory: str = "none"
    checkin_streak: int = 0
    last_checkin_date: str = ""
    last_commit_hash: str = ""
    last_state_tick: str = ""
    created_at: str = ""
    last_interaction: str = ""
    memories: List[str] = field(default_factory=list)
    recent_chats: List[str] = field(default_factory=list)
    core_memories: List[str] = field(default_factory=list)
    project_memories: List[str] = field(default_factory=list)
    active_project_summary: str = ""
    active_project_path: str = ""
    active_project_fingerprint: str = ""

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)

    @classmethod
    def from_dict(cls, payload: Dict[str, object]) -> "Pet":
        return cls(
            owner=str(payload["owner"]),
            seed=str(payload["seed"]),
            reroll_count=int(payload.get("reroll_count", 0)),
            species=str(payload["species"]),
            rarity=str(payload["rarity"]),
            shiny=bool(payload["shiny"]),
            name=str(payload["name"]),
            stats={str(k): int(v) for k, v in dict(payload["stats"]).items()},
            hunger=int(payload.get("hunger", 55)),
            happiness=int(payload.get("happiness", 60)),
            energy=int(payload.get("energy", 72)),
            affection=int(payload.get("affection", 50)),
            trust=int(payload.get("trust", 50)),
            curiosity=int(payload.get("curiosity", 50)),
            social=int(payload.get("social", 60)),
            level=int(payload.get("level", 1)),
            accessory=str(payload.get("accessory", "none")),
            checkin_streak=int(payload.get("checkin_streak", 0)),
            last_checkin_date=str(payload.get("last_checkin_date", "")),
            last_commit_hash=str(payload.get("last_commit_hash", "")),
            last_state_tick=str(payload.get("last_state_tick", payload.get("last_interaction", ""))),
            created_at=str(payload.get("created_at", "")),
            last_interaction=str(payload.get("last_interaction", "")),
            memories=[str(item) for item in payload.get("memories", [])],
            recent_chats=[str(item) for item in payload.get("recent_chats", [])],
            core_memories=[str(item) for item in payload.get("core_memories", [])],
            project_memories=[str(item) for item in payload.get("project_memories", [])],
            active_project_summary=str(payload.get("active_project_summary", "")),
            active_project_path=str(payload.get("active_project_path", "")),
            active_project_fingerprint=str(payload.get("active_project_fingerprint", "")),
        )
