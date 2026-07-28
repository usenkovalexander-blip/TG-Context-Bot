# TG Context Bot

Telegram-бот на Python (aiogram) с памятью диалога и подключением к OpenAI API.

Бот помнит последние сообщения каждого пользователя (контекст в оперативной памяти) и отвечает через модель `gpt-5-mini-2025-08-07`.

## Возможности

- Отдельный контекст диалога для каждого пользователя
- Обновление контекста после каждого ответа бота
- Очистка контекста фразой `очистить контекст` или командой `/clear`
- Ограничение длины истории (`MAX_CONTEXT_MESSAGES`)
- Логирование и обработка ошибок OpenAI / Telegram
- Опциональный прокси для доступа к `api.telegram.org`

## Структура проекта

```
.
├── bot.py              # основной файл бота
├── config.py           # токены и настройки
├── openai_client.py    # общение с OpenAI
├── context_manager.py  # хранение контекста пользователей
├── requirements.txt    # зависимости
├── .env.example        # образец переменных окружения (без секретов)
└── .gitignore
```

## Требования

- Python 3.10+
- Токен Telegram-бота ([@BotFather](https://t.me/BotFather))
- API-ключ OpenAI

## Установка

```bash
git clone https://github.com/usenkovalexander-blip/TG-Context-Bot
cd TG-Context-Bot
python -m venv .venv

# Windows PowerShell
.\.venv\Scripts\Activate.ps1

# Linux / macOS
# source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env   # Windows: copy .env.example .env
```

Открой `.env` и укажи **свои** ключи (файл `.env` в git не попадает):

```env
BOT_TOKEN=your_telegram_bot_token
OPENAI_API_KEY=your_openai_api_key
OPENAI_MODEL=gpt-5-mini-2025-08-07
MAX_CONTEXT_MESSAGES=20
LOG_LEVEL=INFO
TELEGRAM_PROXY=
```

Если `api.telegram.org` недоступен, укажи прокси:

```env
TELEGRAM_PROXY=socks5://127.0.0.1:1080
```

## Запуск

```bash
python bot.py
```

## Команды бота

| Команда / фраза | Действие |
|---|---|
| `/start` | Приветствие и краткая инструкция |
| `/clear` | Очистить контекст текущего пользователя |
| `очистить контекст` | То же, что `/clear` |

## Как устроен контекст

Контекст хранится в словаре в оперативной памяти:

```python
{user_id: [{"role": "user"|"assistant", "content": "..."}, ...]}
```

Перед запросом к OpenAI:

```python
messages = context[user_id] + [{"role": "user", "content": text}]
```

После успешного ответа бота в историю добавляются сообщение пользователя и ответ ассистента. При перезапуске бота контекст сбрасывается.

## Безопасность

- Секреты (`BOT_TOKEN`, `OPENAI_API_KEY`, прокси с паролем) храните **только** в локальном `.env`
- В репозиторий коммитьте только `.env.example` с плейсхолдерами
- Не публикуйте токены в Issues, README, скриншотах и логах
- Если ключ когда-либо попал в git/чат/скрин — **сразу перевыпустите** его:
  - Telegram: `/revoke` у [@BotFather](https://t.me/BotFather)
  - OpenAI: [API keys](https://platform.openai.com/api-keys) → revoke + новый ключ
- Не коммитьте `.venv/`, логи и базы данных

## Зависимости

- [aiogram](https://docs.aiogram.dev/) — Telegram Bot API
- [openai](https://github.com/openai/openai-python) — официальный клиент OpenAI
- [python-dotenv](https://pypi.org/project/python-dotenv/) — загрузка `.env`
- [aiohttp-socks](https://pypi.org/project/aiohttp-socks/) — SOCKS/HTTP-прокси для Telegram
