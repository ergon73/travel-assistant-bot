"""Точка входа приложения Travel Assistant Bot."""

from __future__ import annotations

from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    MessageHandler,
    filters,
)

from ai.client import AIClient
from bot.conversation import get_conversation_handler, handle_after_trip_callback
from bot.handlers import (
    cancel,
    error_handler,
    help_command,
    history,
    start,
    unknown_message,
)
from config import settings
from db.database import Database
from utils.logger import setup_logger

logger = setup_logger("main")


async def post_init(application: Application) -> None:
    """Инициализация после старта приложения."""
    db = application.bot_data["db"]
    await db.init_db()
    logger.info("Бот запущен")


async def post_shutdown(application: Application) -> None:
    """Очистка при остановке приложения."""
    db = application.bot_data["db"]
    await db.close()
    logger.info("Бот остановлен")


def main() -> None:
    """Точка входа приложения."""
    settings.validate()

    db = Database(settings.DATABASE_PATH)
    ai_client = AIClient(
        api_key=settings.OPENROUTER_API_KEY,
        model=settings.AI_MODEL,
        timeout=settings.AI_TIMEOUT_SECONDS,
        max_retries=settings.AI_MAX_RETRIES,
    )

    app = Application.builder().token(settings.TELEGRAM_BOT_TOKEN).build()

    app.bot_data["db"] = db
    app.bot_data["ai_client"] = ai_client
    app.bot_data["settings"] = settings

    app.add_handler(get_conversation_handler())
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("history", history))
    app.add_handler(CommandHandler("cancel", cancel))
    app.add_handler(
        CallbackQueryHandler(
            handle_after_trip_callback, pattern="^(history|help)$"
        )
    )
    app.add_handler(MessageHandler(filters.ALL, unknown_message))
    app.add_error_handler(error_handler)

    app.post_init = post_init
    app.post_shutdown = post_shutdown

    logger.info("Запуск бота...")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
