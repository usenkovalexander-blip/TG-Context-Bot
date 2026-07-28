import os
import logging
from pathlib import Path

from dotenv import load_dotenv

_ENV_PATH = Path(__file__).resolve().parent / ".env"


def _load_env() -> None:
    """Загружает .env в UTF-8 (с запасным вариантом для Windows-кодировок)."""
    if not _ENV_PATH.exists():
        load_dotenv()
        return

    for encoding in ("utf-8", "utf-8-sig", "cp1251"):
        try:
            load_dotenv(dotenv_path=_ENV_PATH, encoding=encoding)
            return
        except UnicodeDecodeError:
            continue

    load_dotenv(dotenv_path=_ENV_PATH, encoding="utf-8", errors="ignore")


_load_env()

BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")
OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-5-mini-2025-08-07")

# Максимум сообщений в контексте на пользователя (user + assistant пары)
MAX_CONTEXT_MESSAGES: int = int(os.getenv("MAX_CONTEXT_MESSAGES", "20"))

# Прокси для Telegram API (если api.telegram.org недоступен напрямую)
# Примеры: socks5://127.0.0.1:1080  или  http://127.0.0.1:8080
TELEGRAM_PROXY: str = os.getenv("TELEGRAM_PROXY", "").strip()

# Повторные попытки при сетевых ошибках Telegram
TELEGRAM_CONNECT_RETRIES: int = int(os.getenv("TELEGRAM_CONNECT_RETRIES", "5"))
TELEGRAM_RETRY_DELAY: float = float(os.getenv("TELEGRAM_RETRY_DELAY", "3"))

LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

_PLACEHOLDER_VALUES = {
    "твой_тг_токен",
    "твой_openai_ключ",
    "your_telegram_bot_token",
    "your_openai_api_key",
    "your_telegram_token",
    "your_openai_key",
}


def validate_config() -> None:
    """Проверяет наличие обязательных переменных окружения."""
    missing = []
    if not BOT_TOKEN or BOT_TOKEN in _PLACEHOLDER_VALUES:
        missing.append("BOT_TOKEN")
    if not OPENAI_API_KEY or OPENAI_API_KEY in _PLACEHOLDER_VALUES:
        missing.append("OPENAI_API_KEY")
    if missing:
        raise ValueError(
            f"Отсутствуют обязательные переменные окружения: {', '.join(missing)}. "
            "Создайте файл .env по образцу .env.example"
        )


logging.basicConfig(
    level=getattr(logging, LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
