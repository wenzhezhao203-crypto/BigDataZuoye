"""Shared chat provider interface."""

from __future__ import annotations

from typing import Protocol


class ProviderError(RuntimeError):
    """A user-safe model provider failure."""


class ChatProvider(Protocol):
    name: str

    def reply(self, system_prompt: str, history: list[dict[str, str]], user_message: str) -> str: ...
