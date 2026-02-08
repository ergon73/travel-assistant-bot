# ✈️ Travel Assistant Bot

Telegram-бот для подготовки к путешествиям. Собирает актуальную информацию о визах, таможенных правилах, валюте, погоде и других аспектах поездки с помощью Perplexity AI (OpenRouter).

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white)
![Telegram Bot API](https://img.shields.io/badge/Telegram-Bot%20API-26A5E4?logo=telegram&logoColor=white)
![Perplexity AI](https://img.shields.io/badge/AI-Perplexity%20Sonar-purple)
![License](https://img.shields.io/badge/License-MIT-green)

## Возможности

- 🛂 **Визовые требования** — нужна ли виза, тип, сроки, стоимость
- 🛃 **Таможенные правила** — лимиты на валюту, алкоголь, запрещённые товары
- 💰 **Валюта и деньги** — курс, работа карт РФ, где менять
- 🏥 **Здоровье** — прививки, медстраховка, ввоз лекарств
- 🌡 **Погода** — прогноз на даты поездки
- 🔌 **Связь и розетки** — тип розеток, роуминг, местные SIM
- 🚨 **Законы и безопасность** — важные запреты и правила

Бот автоматически определяет внутреннюю (Россия → Россия) и международную поездку, адаптируя информацию под контекст.

## Демо

```
Пользователь: /newtrip
Бот: 📍 Откуда вы планируете поездку?

Пользователь: Москва
Бот: ✅ Отправление: Москва. 📍 Куда вы едете?

Пользователь: Париж
Бот: ✅ Маршрут: Москва → Париж. 📅 Когда планируете поездку?

Пользователь: 15.03.2026 - 22.03.2026
...
Бот: 📋 Информация для поездки Москва → Париж
     🛂 ВИЗЫ И ДОКУМЕНТЫ: Требуется Шенгенская виза типа C...
```

## Технологии

| Компонент | Технология |
|-----------|-----------|
| Язык | Python 3.10+ (async) |
| Telegram | python-telegram-bot v20 |
| AI | Perplexity Sonar Pro (через OpenRouter) |
| БД | SQLite (aiosqlite) |

## Быстрый старт

### Требования

- Python 3.10+
- Telegram Bot Token ([получить через @BotFather](https://t.me/BotFather))
- OpenRouter API Key ([получить на openrouter.ai](https://openrouter.ai/keys))

### Установка

```bash
# Клонировать репозиторий
git clone https://github.com/YOUR_USERNAME/travel-assistant-bot.git
cd travel-assistant-bot

# Создать виртуальное окружение
python -m venv venv
# Активация: Windows (PowerShell) — .\venv\Scripts\Activate.ps1
#            Linux/macOS — source venv/bin/activate

# Установить зависимости
pip install -r requirements.txt

# Настроить переменные окружения
cp .env.example .env
# Отредактировать .env — вставить свои токены
```

### Настройка Telegram-бота

1. Открой [@BotFather](https://t.me/BotFather) в Telegram
2. Отправь `/newbot` и следуй инструкциям
3. Скопируй полученный токен в `.env` → `TELEGRAM_BOT_TOKEN`

### Настройка OpenRouter

1. Зарегистрируйся на [openrouter.ai](https://openrouter.ai)
2. Перейди в раздел API Keys, создай ключ
3. Пополни баланс (от $5)
4. Скопируй ключ в `.env` → `OPENROUTER_API_KEY`

### Запуск

```bash
python main.py
```

Бот будет доступен в Telegram — найди его по имени, которое задал в BotFather.

### Запуск тестов

```bash
pytest tests/ -v
```

## Структура проекта

```
travel-assistant-bot/
├── config.py              # Конфигурация (загрузка .env)
├── main.py                # Точка входа
├── bot/
│   ├── handlers.py        # Обработчики команд /start, /help, /history
│   ├── conversation.py    # Диалог создания поездки (state machine)
│   └── keyboards.py       # Inline-клавиатуры
├── ai/
│   ├── client.py          # Клиент OpenRouter API
│   └── prompts.py         # Шаблоны промптов для AI
├── db/
│   └── database.py        # SQLite — хранение пользователей и поездок
├── utils/
│   ├── validators.py      # Валидация ввода (даты, города)
│   └── logger.py          # Настройка логирования
└── tests/                 # Тесты (pytest)
```

## Команды бота

| Команда | Описание |
|---------|----------|
| `/start` | Приветствие и инструкция |
| `/newtrip` | Создать новую поездку |
| `/history` | Последние 10 поездок |
| `/cancel` | Отменить текущую операцию |
| `/help` | Справка |

## Конфигурация

Все настройки задаются через переменные окружения (файл `.env`):

| Переменная | Описание | По умолчанию |
|-----------|----------|-------------|
| `TELEGRAM_BOT_TOKEN` | Токен Telegram-бота | — (обязательно) |
| `OPENROUTER_API_KEY` | API-ключ OpenRouter | — (обязательно) |
| `AI_MODEL` | Модель AI | `perplexity/sonar-pro` |
| `AI_TIMEOUT_SECONDS` | Таймаут AI-запроса | `30` |
| `DATABASE_PATH` | Путь к файлу БД | `./travel_bot.db` |
| `LOG_LEVEL` | Уровень логирования | `INFO` |
| `MAX_AI_REQUESTS_PER_MINUTE` | Rate limit на пользователя | `5` |

## Roadmap

- [x] **MVP** — базовый бот с AI-интеграцией
- [ ] Экспорт отчёта в PDF
- [ ] Обработка фото билетов (OCR)
- [ ] Кэширование популярных маршрутов
- [ ] Интеграция с календарём
- [ ] Мониторинг курсов валют
- [ ] Мультиязычность

## Лицензия

MIT — см. [LICENSE](LICENSE).

## Автор

**Георгий Белянин** (Georgy Belyanin) — [georgy.belyanin@gmail.com](mailto:georgy.belyanin@gmail.com)
