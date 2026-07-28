"""Клиент для общения с OpenAI Chat Completions API."""

from __future__ import annotations

import logging
from typing import Any

from openai import AsyncOpenAI, APIError, APITimeoutError, RateLimitError

from config import OPENAI_API_KEY, OPENAI_MODEL

logger = logging.getLogger(__name__)

_client: AsyncOpenAI | None = None


def get_client() -> AsyncOpenAI:
    """Ленивая инициализация AsyncOpenAI-клиента."""
    global _client
    if _client is None:
        _client = AsyncOpenAI(api_key=OPENAI_API_KEY)
    return _client


async def get_chat_response(messages: list[dict[str, Any]]) -> str:
    """
    Отправляет messages в OpenAI и возвращает текст ответа ассистента.

    Raises:
        ValueError: пустой ответ модели
        APIError / RateLimitError / APITimeoutError: ошибки API
    """
    client = get_client()
    logger.info(
        "Запрос к OpenAI: model=%s, messages=%s",
        OPENAI_MODEL,
        len(messages),
    )

    try:
        response = await client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=messages,
        )
    except RateLimitError:
        logger.warning("OpenAI RateLimitError: превышен лимит запросов")
        raise
    except APITimeoutError:
        logger.error("OpenAI APITimeoutError: таймаут запроса")
        raise
    except APIError as exc:
        logger.error("OpenAI APIError: %s", exc)
        raise

    choice = response.choices[0].message if response.choices else None
    content = (choice.content or "").strip() if choice else ""

    if not content:
        logger.error("OpenAI вернул пустой ответ: %s", response)
        raise ValueError("Модель вернула пустой ответ")

    logger.info("Ответ OpenAI получен (%s символов)", len(content))
    return content
