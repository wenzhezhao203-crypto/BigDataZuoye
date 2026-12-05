"""Small dependency-free Chinese and English knowledge retrieval."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from roleplay.characters import Character


@dataclass(frozen=True)
class KnowledgeChunk:
    character_id: str
    source: str
    title: str
    text: str


@dataclass(frozen=True)
class SearchResult:
    chunk: KnowledgeChunk
    score: float


def _split_sections(path: Path, character_id: str) -> list[KnowledgeChunk]:
    content = path.read_text(encoding="utf-8")
    sections: list[KnowledgeChunk] = []
    current_title = path.stem
    paragraphs: list[str] = []

    def flush() -> None:
        text = "\n".join(part.strip() for part in paragraphs if part.strip()).strip()
        if text:
            sections.append(KnowledgeChunk(character_id, path.name, current_title, text))

    for line in content.splitlines():
        if line.startswith("## "):
            flush()
            current_title = line[3:].strip()
            paragraphs.clear()
        elif line.startswith("# "):
            continue
        else:
            paragraphs.append(line)
    flush()
    return sections


def _terms(text: str) -> set[str]:
    lowered = text.lower()
    terms = set(re.findall(r"[a-z0-9_]+", lowered))
    for run in re.findall(r"[\u3400-\u9fff]+", lowered):
        terms.update(run)
        terms.update(run[index:index + 2] for index in range(len(run) - 1))
        terms.update(run[index:index + 3] for index in range(len(run) - 2))
    return terms


class KnowledgeBase:
    def __init__(self, characters: dict[str, Character]):
        self._chunks = {
            character_id: _split_sections(character.knowledge_file, character_id)
            for character_id, character in characters.items()
        }

    def search(self, character_id: str, query: str, limit: int = 3) -> list[SearchResult]:
        if character_id not in self._chunks:
            raise KeyError(f"Unknown character: {character_id}")
        query_terms = _terms(query)
        if not query_terms or limit <= 0:
            return []
        ranked: list[SearchResult] = []
        for chunk in self._chunks[character_id]:
            chunk_terms = _terms(f"{chunk.title} {chunk.text}")
            overlap = query_terms & chunk_terms
            if overlap:
                coverage = len(overlap) / len(query_terms)
                density = len(overlap) / max(1, len(chunk_terms) ** 0.5)
                ranked.append(SearchResult(chunk, coverage + density))
        return sorted(ranked, key=lambda result: result.score, reverse=True)[:limit]
