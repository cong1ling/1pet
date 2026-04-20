import os
import json
from pathlib import Path
from typing import List, Optional

from .models import Pet


ENV_HOME = "ONEPET_HOME"


def _storage_dirs() -> List[Path]:
    configured = os.environ.get(ENV_HOME)
    if configured:
        return [Path(configured).expanduser()]

    candidates = []
    codex_memories = Path.home() / ".codex" / "memories"
    if codex_memories.exists():
        candidates.append(codex_memories / "1pet")
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        candidates.append(Path(local_app_data) / "1pet")
    candidates.append(Path.home() / ".1pet")
    candidates.append(Path.cwd() / ".1pet")

    unique: List[Path] = []
    seen = set()
    for path in candidates:
        normalized = str(path.resolve(strict=False))
        if normalized in seen:
            continue
        seen.add(normalized)
        unique.append(path)
    return unique


def _pet_file(storage_dir: Path) -> Path:
    return storage_dir / "pet.json"


def load_pet() -> Optional[Pet]:
    for storage_dir in _storage_dirs():
        pet_file = _pet_file(storage_dir)
        if pet_file.exists():
            payload = json.loads(pet_file.read_text(encoding="utf-8"))
            return Pet.from_dict(payload)
    return None


def save_pet(pet: Pet) -> Path:
    last_error: Optional[Exception] = None
    payload = json.dumps(pet.to_dict(), indent=2, ensure_ascii=False)
    for storage_dir in _storage_dirs():
        try:
            storage_dir.mkdir(parents=True, exist_ok=True)
            pet_file = _pet_file(storage_dir)
            pet_file.write_text(payload, encoding="utf-8")
            return pet_file
        except OSError as exc:
            last_error = exc
            continue
    if last_error is not None:
        raise last_error
    raise RuntimeError("No writable storage directory available for pet data.")
