"""Orchestrate character retrieval, prompt construction, memory, and reply."""

from __future__ import annotations

from pathlib import Path

from roleplay.characters import Character
from roleplay.conversations import Conversation, ConversationStore
from roleplay.prompts import build_system_prompt
from roleplay.providers.base import ChatProvider
from roleplay.providers.local_qwen import LocalQwenProvider
from roleplay.retrieval import KnowledgeBase, SearchResult


class RoleplayService:
    def __init__(
        self,
        characters: dict[str, Character],
        knowledge: KnowledgeBase,
        provider: ChatProvider,
        conversation_path: Path | str | None = None,
    ):
        self.characters = characters
        self.knowledge = knowledge
        self.provider = provider
        self.conversations = ConversationStore(conversation_path)

    def respond(self, user_id: str, character_id: str, user_message: str) -> tuple[Conversation, str, list[SearchResult]]:
        text = user_message.strip()
        if not text:
            raise ValueError("请输入内容后再发送。")
        if character_id not in self.characters:
            raise KeyError(f"Unknown character: {character_id}")
        conversation = self.conversations.get_or_create(user_id, character_id)
        memories = self.knowledge.search(character_id, text, limit=3)
        prompt = build_system_prompt(self.characters[character_id], memories)
        history = self.conversations.history(conversation)
        if isinstance(self.provider, LocalQwenProvider) and self.characters[character_id].model_id:
            answer = self.provider.reply(prompt, history, text, model=self.characters[character_id].model_id)
        else:
            answer = self.provider.reply(prompt, history, text)
        self.conversations.append_turn(conversation, text, answer)
        return conversation, answer, memories
