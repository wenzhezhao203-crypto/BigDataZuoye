"""Dependency-free BM25 retrieval over each character's knowledge base."""

from __future__ import annotations

import math
import re
from collections import Counter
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
        text = "\n".join(paragraphs).strip()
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


def _terms(text: str) -> list[str]:
    lowered = text.lower()
    terms = re.findall(r"[a-z0-9_]+", lowered)
    for run in re.findall(r"[\u3400-\u9fff]+", lowered):
        terms.extend(run)
        terms.extend(run[index:index + 2] for index in range(len(run) - 1))
        terms.extend(run[index:index + 3] for index in range(len(run) - 2))
    return terms


class KnowledgeBase:
    def __init__(self, characters: dict[str, Character], k1: float = 1.5, b: float = 0.75):
        if k1 <= 0 or not 0 <= b <= 1:
            raise ValueError("BM25 parameters require k1 > 0 and 0 <= b <= 1")
        self.k1 = k1
        self.b = b
        self._chunks = {
            character_id: _split_sections(character.knowledge_file, character_id)
            for character_id, character in characters.items()
        }
        self._term_frequencies = {}
        self._document_lengths = {}
        self._idf = {}
        self._average_lengths = {}
        for character_id, chunks in self._chunks.items():
            frequencies = [Counter(_terms(f"{chunk.title} {chunk.text}")) for chunk in chunks]
            self._term_frequencies[character_id] = frequencies
            lengths = [sum(frequency.values()) for frequency in frequencies]
            self._document_lengths[character_id] = lengths
            self._average_lengths[character_id] = sum(lengths) / max(1, len(lengths))
            document_frequency = Counter(term for frequency in frequencies for term in frequency)
            document_count = len(frequencies)
            self._idf[character_id] = {
                term: math.log(1 + (document_count - count + 0.5) / (count + 0.5))
                for term, count in document_frequency.items()
            }

    def get_section(self, character_id: str, title: str) -> KnowledgeChunk | None:
        return next(
            (chunk for chunk in self._chunks[character_id] if chunk.title.partition("｜")[0] == title),
            None,
        )

    def search(self, character_id: str, query: str, limit: int = 3) -> list[SearchResult]:
        if character_id not in self._chunks:
            raise KeyError(f"Unknown character: {character_id}")
        query_terms = Counter(_terms(query))
        if not query_terms or limit <= 0:
            return []
        ranked: list[SearchResult] = []
        average_length = self._average_lengths[character_id]
        if not average_length:
            return []
        idf = self._idf[character_id]
        for chunk, frequency, document_length in zip(
            self._chunks[character_id], self._term_frequencies[character_id],
            self._document_lengths[character_id],
        ):
            normalization = self.k1 * (1 - self.b + self.b * document_length / average_length)
            score = 0.0
            for term, query_frequency in query_terms.items():
                term_frequency = frequency.get(term, 0)
                if not term_frequency:
                    continue
                score += idf.get(term, 0.0) * (term_frequency * (self.k1 + 1) / (term_frequency + normalization)) * min(query_frequency, 2)
            if score > 0:
                ranked.append(SearchResult(chunk, score))
        return sorted(ranked, key=lambda result: result.score, reverse=True)[:limit]
