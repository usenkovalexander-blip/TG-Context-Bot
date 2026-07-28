"""Управление контекстом диалога пользователей (в оперативной памяти)."""

from __future__ import annotations

import logging
from typing import Any

from config import MAX_CONTEXT_MESSAGES

logger = logging.getLogger(__name__)

# user_id -> список сообщений [{"role": "...", "content": "..."}, ...]
_contexts: dict[int, list[dict[str, Any]]] = {}


def get_context(user_id: int) -> list[dict[str, Any]]:
    """Возвращает копию текущего контекста пользователя."""
    return list(_contexts.get(user_id, []))


def add_message(user_id: int, role: str, content: str) -> None:
    """Добавляет сообщение в контекст и обрезает до MAX_CONTEXT_MESSAGES."""
    if user_id not in _contexts:
        _contexts[user_id] = []

    _contexts[user_id].append({"role": role, "content": content})

    if len(_contexts[user_id]) > MAX_CONTEXT_MESSAGES:
        _contexts[user_id] = _contexts[user_id][-MAX_CONTEXT_MESSAGES:]
        logger.debug(
            "Контекст user_id=%s обрезан до %s сообщений",
            user_id,
            MAX_CONTEXT_MESSAGES,
        )

    logger.debug(
        "Добавлено сообщение role=%s для user_id=%s (всего: %s)",
        role,
        user_id,
        len(_contexts[user_id]),
    )


def clear_context(user_id: int) -> bool:
    """
    Очищает контекст пользователя.
    Возвращает True, если контекст существовал и был очищен.
    """
    existed = user_id in _contexts and len(_contexts[user_id]) > 0
    _contexts[user_id] = []
    logger.info("Контекст очищен для user_id=%s (был непустым: %s)", user_id, existed)
    return existed


def context_length(user_id: int) -> int:
    """Количество сообщений в контексте пользователя."""
    return len(_contexts.get(user_id, []))
