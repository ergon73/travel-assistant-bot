"""Обработчики команд бота (вне ConversationHandler)."""

from __future__ import annotations

import logging

from telegram import Update
from telegram.ext import ContextTypes

from utils.logger import setup_logger

logger = setup_logger(__name__)

MSG_START = """👋 Привет! Я Travel Assistant Bot.

Помогу подготовиться к поездке: проверю визовые требования, таможенные правила и другую важную информацию.

📍 Что умею:
• Проверять визовые требования для вашего маршрута
• Узнавать таможенные ограничения
• Информировать о требованиях к здоровью
• Подсказывать про валюту, розетки и связь

🚀 Чтобы начать — нажмите /newtrip
💡 Помощь — /help"""

MSG_HELP = """📖 СПРАВКА

🚀 Команды:
/start — Начать работу с ботом
/newtrip — Создать новую поездку
/history — История запросов
/cancel — Отменить текущую операцию
/help — Эта справка

📝 Как пользоваться:
1. Нажмите /newtrip
2. Укажите город отправления
3. Укажите город назначения
4. Укажите даты (формат: ДД.ММ.ГГГГ)
5. При необходимости укажите особые обстоятельства
6. Подтвердите и получите информацию

💡 Города можно вводить на русском или английском."""

MSG_CANCEL_NO_OP = "ℹ️ Нет активной операции для отмены. Используйте /newtrip для создания поездки."
MSG_UNKNOWN = "❓ Не понимаю команду. Используйте /help для справки."
MSG_ERROR = "⚠️ Произошла ошибка. Попробуйте /start"
MSG_HISTORY_EMPTY = "📭 У вас пока нет сохранённых поездок. Создайте первую — /newtrip"


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик команды /start."""
    await update.message.reply_text(MSG_START)


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик команды /help."""
    await update.message.reply_text(MSG_HELP)


async def history(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик команды /history — показывает последние поездки."""
    try:
        db = context.bot_data.get("db")
        settings = context.bot_data.get("settings")
        if not db or not settings:
            await update.message.reply_text(MSG_ERROR)
            return

        user_id = update.effective_user.id if update.effective_user else 0
        limit = settings.HISTORY_LIMIT
        trips = await db.get_user_trips(user_id, limit=limit)

        if not trips:
            await update.message.reply_text(MSG_HISTORY_EMPTY)
            return

        lines = []
        for t in trips:
            origin = t.get("origin", "")
            destination = t.get("destination", "")
            start_date = t.get("start_date", "")
            created_at = t.get("created_at", "")
            lines.append(f"📍 {origin} → {destination}")
            lines.append(f"📅 {start_date}")
            lines.append(f"🕐 Запрос: {created_at}")
            lines.append("")

        await update.message.reply_text("\n".join(lines).strip())
    except Exception as e:
        logger.exception("Ошибка в history: %s", e)
        await update.message.reply_text(MSG_ERROR)


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик команды /cancel вне диалога."""
    await update.message.reply_text(MSG_CANCEL_NO_OP)


async def unknown_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик неизвестных сообщений."""
    if update.message and update.message.text:
        await update.message.reply_text(MSG_UNKNOWN)


async def error_handler(
    update: object, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Глобальный обработчик ошибок."""
    logger.exception("Ошибка при обработке update: %s", context.error)
    if isinstance(update, Update) and update.effective_message:
        try:
            await update.effective_message.reply_text(MSG_ERROR)
        except Exception:
            pass
