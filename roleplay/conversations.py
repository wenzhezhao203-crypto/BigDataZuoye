"""JSON-backed conversations with explicit user, character, and session isolation."""

from __future__ import annotations

import json
import os
import tempfile
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock


@dataclass
class Message:
    role: str
    content: str
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class Conversation:
    id: str
    owner_id: str
    character_id: str
    messages: list[Message] = field(default_factory=list)
    topic: str = ""
    mood: str = ""


class ConversationStore:
    def __init__(self, storage_path: Path | str | None = None) -> None:
        self._conversations: dict[str, Conversation] = {}
        self._active: dict[tuple[str, str], str] = {}
        self._storage_path = Path(storage_path) if storage_path else None
        self._lock = RLock()
        self._load()

    def _load(self) -> None:
        if not self._storage_path or not self._storage_path.exists():
            return
        payload = json.loads(self._storage_path.read_text(encoding="utf-8"))
        for raw in payload.get("conversations", []):
            conversation = Conversation(
                id=raw["id"],
                owner_id=raw["owner_id"],
                character_id=raw["character_id"],
                messages=[Message(**message) for message in raw.get("messages", [])],
                topic=raw.get("topic", ""),
                mood=raw.get("mood", ""),
            )
            self._conversations[conversation.id] = conversation
        for raw in payload.get("active", []):
            conversation_id = raw.get("conversation_id", "")
            if conversation_id in self._conversations:
                self._active[(raw["owner_id"], raw["character_id"])] = conversation_id

    def _save(self) -> None:
        if not self._storage_path:
            return
        self._storage_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "version": 1,
            "conversations": [
                {
                    "id": conversation.id,
                    "owner_id": conversation.owner_id,
                    "character_id": conversation.character_id,
                    "messages": [
                        {"role": message.role, "content": message.content, "created_at": message.created_at}
                        for message in conversation.messages
                    ],
                    "topic": conversation.topic,
                    "mood": conversation.mood,
                }
                for conversation in self._conversations.values()
            ],
            "active": [
                {"owner_id": owner_id, "character_id": character_id, "conversation_id": conversation_id}
                for (owner_id, character_id), conversation_id in self._active.items()
            ],
        }
        temporary_path: str | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=self._storage_path.parent, delete=False, suffix=".tmp"
            ) as temporary_file:
                temporary_path = temporary_file.name
                json.dump(payload, temporary_file, ensure_ascii=False, indent=2)
                temporary_file.write("\n")
            os.replace(temporary_path, self._storage_path)
        finally:
            if temporary_path and os.path.exists(temporary_path):
                os.unlink(temporary_path)

    def get_or_create(self, user_id: str, character_id: str) -> Conversation:
        with self._lock:
            key = (user_id, character_id)
            active_id = self._active.get(key)
            conversation = self._conversations.get(active_id or "")
            if conversation:
                return conversation
            conversation = Conversation(id=uuid.uuid4().hex, owner_id=user_id, character_id=character_id)
            self._conversations[conversation.id] = conversation
            self._active[key] = conversation.id
            self._save()
            return conversation

    def new(self, user_id: str, character_id: str) -> Conversation:
        with self._lock:
            conversation = Conversation(id=uuid.uuid4().hex, owner_id=user_id, character_id=character_id)
            self._conversations[conversation.id] = conversation
            self._active[(user_id, character_id)] = conversation.id
            self._save()
            return conversation

    def clear(self, user_id: str, character_id: str) -> Conversation:
        with self._lock:
            current = self.get_or_create(user_id, character_id)
            current.messages.clear()
            current.topic = ""
            current.mood = ""
            self._save()
            return current

    def append_turn(self, conversation: Conversation, user_text: str, assistant_text: str) -> None:
        with self._lock:
            conversation.messages.extend([Message("user", user_text), Message("assistant", assistant_text)])
            conversation.topic = user_text[:80]
            self._save()

    def list_for(self, user_id: str, character_id: str) -> list[Conversation]:
        with self._lock:
            return sorted(
                (
                    conversation
                    for conversation in self._conversations.values()
                    if conversation.owner_id == user_id and conversation.character_id == character_id
                ),
                key=lambda conversation: conversation.messages[-1].created_at if conversation.messages else "",
                reverse=True,
            )

    def select(self, user_id: str, character_id: str, conversation_id: str) -> Conversation:
        with self._lock:
            conversation = self._conversations.get(conversation_id)
            if not conversation or conversation.owner_id != user_id or conversation.character_id != character_id:
                raise KeyError("Conversation does not belong to the selected character")
            self._active[(user_id, character_id)] = conversation_id
            self._save()
            return conversation

    @staticmethod
    def history(conversation: Conversation) -> list[dict[str, str]]:
        return [{"role": message.role, "content": message.content} for message in conversation.messages]
