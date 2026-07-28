"""Telegram-бот с контекстом диалога и OpenAI."""

from __future__ import annotations

import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher, F
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.exceptions import TelegramNetworkError
from aiogram.filters import Command, CommandStart
from aiogram.types import Message
from openai import APIError, APITimeoutError, RateLimitError

import context_manager as ctx
from config import (
    BOT_TOKEN,
    TELEGRAM_CONNECT_RETRIES,
    TELEGRAM_PROXY,
    TELEGRAM_RETRY_DELAY,
    validate_config,
)
from openai_client import get_chat_response

logger = logging.getLogger(__name__)

CLEAR_PHRASES = {"очистить контекст", "/clear", "clear"}


def create_bot() -> Bot:
    """Создаёт Bot; при наличии TELEGRAM_PROXY — через прокси."""
    if TELEGRAM_PROXY:
        # Не логируем URL целиком: там могут быть логин/пароль
        scheme = TELEGRAM_PROXY.split("://", 1)[0] if "://" in TELEGRAM_PROXY else "proxy"
        logger.info("Используется прокси для Telegram (%s://***)", scheme)
        session = AiohttpSession(proxy=TELEGRAM_PROXY)
        return Bot(token=BOT_TOKEN, session=session)
    return Bot(token=BOT_TOKEN)


async def cmd_start(message: Message) -> None:
    await message.answer(
        "Привет! Я бот с памятью диалога.\n\n"
        "Просто пиши сообщения — я буду помнить контекст.\n"
        "Чтобы сбросить историю, напиши: очистить контекст\n"
        "Или используй команду /clear"
    )


async def cmd_clear(message: Message) -> None:
    user_id = message.from_user.id
    existed = ctx.clear_context(user_id)
    if existed:
        await message.answer("Контекст очищен. Начнём с чистого листа.")
    else:
        await message.answer("Контекст уже пуст.")


async def handle_message(message: Message) -> None:
    if not message.text:
        await message.answer("Пока я понимаю только текстовые сообщения.")
        return

    user_id = message.from_user.id
    text = message.text.strip()

    if text.lower() in CLEAR_PHRASES:
        await cmd_clear(message)
        return

    history = ctx.get_context(user_id)
    messages = history + [{"role": "user", "content": text}]

    try:
        await message.bot.send_chat_action(chat_id=message.chat.id, action="typing")
    except TelegramNetworkError as exc:
        logger.error("Сетевая ошибка Telegram (typing) для user_id=%s: %s", user_id, exc)

    try:
        reply = await get_chat_response(messages)
    except RateLimitError:
        logger.warning("Rate limit для user_id=%s", user_id)
        await message.answer(
            "Сейчас слишком много запросов к OpenAI. Попробуй через минуту."
        )
        return
    except APITimeoutError:
        logger.error("Таймаут OpenAI для user_id=%s", user_id)
        await message.answer("Превышено время ожидания ответа. Попробуй ещё раз.")
        return
    except APIError as exc:
        logger.exception("Ошибка OpenAI API для user_id=%s: %s", user_id, exc)
        await message.answer(
            "Не удалось получить ответ от OpenAI. Попробуй позже."
        )
        return
    except Exception as exc:
        logger.exception("Неожиданная ошибка для user_id=%s: %s", user_id, exc)
        await message.answer("Произошла внутренняя ошибка. Попробуй ещё раз.")
        return

    # Обновляем контекст только после успешного ответа
    ctx.add_message(user_id, "user", text)
    ctx.add_message(user_id, "assistant", reply)

    try:
        await message.answer(reply)
    except TelegramNetworkError as exc:
        logger.error("Не удалось отправить ответ user_id=%s: %s", user_id, exc)
        return

    logger.info(
        "Ответ отправлен user_id=%s, контекст=%s сообщений",
        user_id,
        ctx.context_length(user_id),
    )


async def start_polling_with_retries(dp: Dispatcher, bot: Bot) -> None:
    """Запускает polling с повторами при недоступности api.telegram.org."""
    last_error: Exception | None = None

    for attempt in range(1, TELEGRAM_CONNECT_RETRIES + 1):
        try:
            logger.info(
                "Подключение к Telegram API (попытка %s/%s)...",
                attempt,
                TELEGRAM_CONNECT_RETRIES,
            )
            me = await bot.get_me()
            logger.info("Бот авторизован: @%s (%s)", me.username, me.id)
            await dp.start_polling(bot)
            return
        except TelegramNetworkError as exc:
            last_error = exc
            logger.error(
                "Не удалось подключиться к api.telegram.org: %s",
                exc,
            )
            if attempt < TELEGRAM_CONNECT_RETRIES:
                logger.info("Повтор через %.0f сек...", TELEGRAM_RETRY_DELAY)
                await asyncio.sleep(TELEGRAM_RETRY_DELAY)

    logger.error(
        "Telegram API недоступен после %s попыток.\n"
        "Частая причина: блокировка api.telegram.org.\n"
        "Решение: укажи TELEGRAM_PROXY в .env, например:\n"
        "  TELEGRAM_PROXY=socks5://127.0.0.1:1080\n"
        "или включи VPN и перезапусти бота.\n"
        "Последняя ошибка: %s",
        TELEGRAM_CONNECT_RETRIES,
        last_error,
    )
    sys.exit(1)


async def main() -> None:
    validate_config()

    bot = create_bot()
    dp = Dispatcher()

    dp.message.register(cmd_start, CommandStart())
    dp.message.register(cmd_clear, Command("clear"))
    dp.message.register(handle_message, F.text)

    logger.info("Бот запускается...")
    try:
        await start_polling_with_retries(dp, bot)
    except KeyboardInterrupt:
        logger.info("Остановка по Ctrl+C")
    finally:
        await bot.session.close()
        logger.info("Бот остановлен.")


if __name__ == "__main__":
    asyncio.run(main())
