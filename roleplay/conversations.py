"""In-memory conversations with explicit character and session isolation."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone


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
    def __init__(self) -> None:
        self._conversations: dict[str, Conversation] = {}
        self._active: dict[tuple[str, str], str] = {}

    def get_or_create(self, user_id: str, character_id: str) -> Conversation:
        key = (user_id, character_id)
        active_id = self._active.get(key)
        conversation = self._conversations.get(active_id or "")
        if conversation:
            return conversation
        conversation = Conversation(id=uuid.uuid4().hex, owner_id=user_id, character_id=character_id)
        self._conversations[conversation.id] = conversation
        self._active[key] = conversation.id
        return conversation

    def new(self, user_id: str, character_id: str) -> Conversation:
        conversation = Conversation(id=uuid.uuid4().hex, owner_id=user_id, character_id=character_id)
        self._conversations[conversation.id] = conversation
        self._active[(user_id, character_id)] = conversation.id
        return conversation

    def clear(self, user_id: str, character_id: str) -> Conversation:
        current = self.get_or_create(user_id, character_id)
        current.messages.clear()
        current.topic = ""
        current.mood = ""
        return current

    def list_for(self, user_id: str, character_id: str) -> list[Conversation]:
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
        conversation = self._conversations.get(conversation_id)
        if not conversation or conversation.owner_id != user_id or conversation.character_id != character_id:
            raise KeyError("Conversation does not belong to the selected character")
        self._active[(user_id, character_id)] = conversation_id
        return conversation

    @staticmethod
    def history(conversation: Conversation) -> list[dict[str, str]]:
        return [{"role": message.role, "content": message.content} for message in conversation.messages]
