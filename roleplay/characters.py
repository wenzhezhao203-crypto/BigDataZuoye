"""Load and validate character profiles and their knowledge documents."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Character:
    id: str
    name: str
    title: str
    tagline: str
    personality: tuple[str, ...]
    background: str
    knowledge_domains: tuple[str, ...]
    speaking_style: str
    boundaries: tuple[str, ...]
    greeting: str
    accent: str
    knowledge_file: Path
    canonical_name: str = ""
    model_id: str = ""

    @property
    def description(self) -> str:
        return self.background


def load_characters(data_dir: Path | str | None = None) -> dict[str, Character]:
    root = Path(data_dir) if data_dir else Path(__file__).resolve().parent.parent / "data"
    profiles_dir = root / "characters"
    knowledge_dir = root / "knowledge"
    characters: dict[str, Character] = {}
    for profile_path in sorted(profiles_dir.glob("*.json")):
        raw = json.loads(profile_path.read_text(encoding="utf-8"))
        knowledge_file = knowledge_dir / raw["knowledge_file"]
        if not knowledge_file.is_file():
            raise ValueError(f"Knowledge file is missing for character {raw.get('id', profile_path.stem)}")
        required = ("id", "name", "title", "tagline", "background", "speaking_style", "greeting", "accent")
        missing = [field for field in required if not raw.get(field)]
        if missing:
            raise ValueError(f"Character {profile_path.name} is missing fields: {', '.join(missing)}")
        if raw["id"] in characters:
            raise ValueError(f"Duplicate character id: {raw['id']}")
        characters[raw["id"]] = Character(
            id=raw["id"],
            name=raw["name"],
            title=raw["title"],
            tagline=raw["tagline"],
            personality=tuple(raw.get("personality", [])),
            background=raw["background"],
            knowledge_domains=tuple(raw.get("knowledge_domains", [])),
            speaking_style=raw["speaking_style"],
            boundaries=tuple(raw.get("boundaries", [])),
            greeting=raw["greeting"],
            accent=raw["accent"],
            knowledge_file=knowledge_file,
            canonical_name=raw.get("canonical_name", ""),
            model_id=raw.get("model_id", ""),
        )
    if not characters:
        raise ValueError(f"No character profiles found in {profiles_dir}")
    return characters
