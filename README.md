# 🤖 AI Context Master — Telegram Inline Bot

**Инлайн-бот для перефразирования текста** с помощью ИИ. Просто вызови бота в любом чате, напиши текст и выбери стиль — получишь мгновенный результат.

---

## ✨ Возможности

- **4 встроенных стиля**: 💼 Официальный, 👊 Бро, 🇬🇧 English, 😈 Саркастичный
- **Кастомные стили**: создавай до 3 своих стилей с собственными промптами
- **Управление стилями**: редактирование имени, промпта, удаление
- **Инлайн-режим**: бот работает прямо в поле ввода любого чата
- **Проверка подписки**: поддержка нескольких обязательных каналов
- **Лимиты**: 5 запросов/день (без подписки) → 100 запросов/день (с подпиской)
- **Кэширование**: одинаковые запросы не тратят лимит
- **Hot-reload конфига**: изменения `.env` подхватываются без перезапуска
- **Toast Emoji**: анимированные кастомные иконки на кнопках (Bot API 9.4)

## 📁 Структура проекта

```
botInlineKorrektor/
├── bot.py                  # Точка входа, инициализация бота
├── config.py               # Конфигурация с hot-reload .env
├── .env.example            # Шаблон переменных окружения
├── requirements.txt        # Зависимости Python
├── handlers/
│   ├── __init__.py
│   ├── inline.py           # Обработка инлайн-запросов
│   └── private.py          # Приватные команды и FSM
├── services/
│   ├── __init__.py
│   ├── ai_service.py       # Взаимодействие с Pollinations AI API
│   ├── db_service.py       # SQLite: пользователи, стили, кэш, лимиты
│   └── sub_service.py      # Проверка подписки на каналы
└── utils/
    ├── __init__.py
    └── prompts.py          # Системные промпты и метаданные стилей
```

## 🚀 Быстрый старт

### 1. Клонируй репозиторий

```bash
git clone https://github.com/your-username/botInlineKorrektor.git
cd botInlineKorrektor
```

### 2. Создай виртуальное окружение

```bash
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate
```

### 3. Установи зависимости

```bash
pip install -r requirements.txt
```

### 4. Настрой переменные окружения

```bash
cp .env.example .env
```

Заполни `.env` своими данными:

| Переменная | Описание |
|---|---|
| `BOT_TOKEN` | Токен из [@BotFather](https://t.me/BotFather) |
| `POLLINATIONS_API_KEY` | API-ключ [Pollinations AI](https://pollinations.ai) |
| `POLLINATIONS_MODEL` | Модель: `openai`, `openai-fast`, `mistral` |
| `REQUIRED_CHANNELS` | Chat ID каналов для подписки (через запятую) |
| `DEV_CHANNEL_USERNAME` | Юзернейм канала разработчика |
| `DATABASE_PATH` | Путь к файлу БД (по умолчанию: `database.db`) |

### 5. Запусти бота

```bash
python bot.py
```

## 🎮 Как пользоваться

1. Открой любой чат в Telegram
2. Введи `@имя_бота твой текст`
3. Выбери стиль из списка
4. Перефразированный текст будет отправлен в чат

### Команды в личке бота

| Команда | Описание |
|---|---|
| `/start` | Главное меню |
| 📋 Встроенные стили | Просмотр 4 системных стилей |
| ✨ Кастом стили | Создание, редактирование, удаление своих стилей |
| 📊 Мои лимиты | Проверка оставшихся запросов |

## ⚙️ Hot-reload конфига

Бот автоматически подхватывает изменения `.env` **без перезапуска**:

- ✅ `REQUIRED_CHANNELS` — каналы подписки
- ✅ `POLLINATIONS_MODEL` — модель ИИ 
- ✅ `POLLINATIONS_API_KEY` — API-ключ
- ✅ `DEV_CHANNEL_USERNAME` — канал разработчика
- ❌ `BOT_TOKEN` — требует перезапуск
- ❌ `DATABASE_PATH` — требует перезапуск

## 🛠 Технологии

- **Python 3.10+**
- **[aiogram 3.x](https://docs.aiogram.dev/)** — асинхронный фреймворк для Telegram Bot API
- **[aiohttp](https://docs.aiohttp.org/)** — HTTP-клиент для API запросов
- **[aiosqlite](https://aiosqlite.omnilib.dev/)** — асинхронная работа с SQLite
- **[Pollinations AI](https://pollinations.ai)** — OpenAI-совместимый API для генерации текста
- **Telegram Bot API 9.4** — поддержка custom emoji на кнопках

## 📄 Лицензия

[MIT](LICENSE)
