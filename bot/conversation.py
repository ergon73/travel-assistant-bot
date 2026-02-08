"""ConversationHandler — диалог создания поездки."""

from __future__ import annotations

import logging
import time
from telegram import Update
from telegram.ext import (
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

from bot.keyboards import (
    after_trip_keyboard,
    back_cancel_keyboard,
    cancel_keyboard,
    confirm_keyboard,
    skip_back_cancel_keyboard,
)
from utils.logger import setup_logger
from utils.validators import (
    is_domestic_trip,
    validate_city,
    validate_dates,
    validate_details,
)

logger = setup_logger(__name__)

# Состояния диалога
ORIGIN, DESTINATION, DATES, DETAILS, CONFIRM = range(5)

MSG_ORIGIN = "📍 Откуда вы планируете поездку?"
MSG_DESTINATION = "🛬 Куда вы едете?"
MSG_DESTINATION_OK = "✅ Отправление: {origin}. " + MSG_DESTINATION
MSG_DATES = "📅 Когда планируете поездку?\n\nФормат: ДД.ММ.ГГГГ или ДД.ММ.ГГГГ - ДД.ММ.ГГГГ"
MSG_DATES_OK = "✅ Маршрут: {origin} → {destination}. " + MSG_DATES
MSG_DETAILS = "📝 Есть ли особые обстоятельства? (дети, ограничения здоровья и т.п.)"
MSG_DETAILS_OK = "📅 Даты: {dates}. " + MSG_DETAILS
MSG_WAIT_AI = "⏳ Собираю актуальную информацию... Это может занять до 30 секунд."
MSG_RATE_LIMIT = "🚫 Вы отправляете запросы слишком часто. Подождите минуту."
MSG_CANCELED = "❌ Операция отменена."
MSG_AI_ERROR = "⚠️ Не удалось получить информацию. Попробуйте позже."
MSG_NEW_TRIP_PROMPT = "📍 Откуда вы планируете поездку?"
MSG_USE_NEWTRIP = "Используйте /newtrip для новой поездки."
TELEGRAM_MAX_MESSAGE = 4096


def _get_chat_id(update: Update) -> int:
    """Возвращает chat_id из update."""
    if update.callback_query:
        return update.callback_query.message.chat.id
    if update.message:
        return update.message.chat.id
    return 0


def _get_user(update: Update):
    """Возвращает пользователя из update."""
    if update.callback_query:
        return update.callback_query.from_user
    if update.message:
        return update.message.from_user
    return None


def _get_message(update: Update):
    """Возвращает сообщение для ответа."""
    if update.callback_query:
        return update.callback_query.message
    return update.message


async def _send_or_edit(
    update: Update,
    text: str,
    keyboard=None,
) -> None:
    """Отправляет сообщение или редактирует существующее."""
    msg = _get_message(update)
    if update.callback_query:
        await update.callback_query.answer()
        await msg.edit_text(text=text, reply_markup=keyboard)
    else:
        await msg.reply_text(text=text, reply_markup=keyboard)


async def newtrip_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Начало диалога /newtrip."""
    context.user_data["trip"] = {
        "origin": "",
        "destination": "",
        "start_date": "",
        "end_date": "",
        "details": "",
        "is_domestic": False,
    }
    await _send_or_edit(update, MSG_ORIGIN, cancel_keyboard)
    return ORIGIN


async def receive_origin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Приём города отправления."""
    ok, result = validate_city(update.message.text or "")
    if not ok:
        await update.message.reply_text(result, reply_markup=cancel_keyboard)
        return ORIGIN

    context.user_data["trip"]["origin"] = result
    text = MSG_DESTINATION_OK.format(origin=result)
    await update.message.reply_text(text, reply_markup=back_cancel_keyboard)
    return DESTINATION


async def receive_destination(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Приём города назначения."""
    ok, result = validate_city(update.message.text or "")
    if not ok:
        await update.message.reply_text(result, reply_markup=back_cancel_keyboard)
        return DESTINATION

    trip = context.user_data["trip"]
    trip["destination"] = result
    trip["is_domestic"] = is_domestic_trip(trip["origin"], result)
    text = MSG_DATES_OK.format(origin=trip["origin"], destination=result)
    await update.message.reply_text(text, reply_markup=back_cancel_keyboard)
    return DATES


async def receive_dates(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Приём дат поездки."""
    ok, start_date, end_date = validate_dates(update.message.text or "")
    if not ok:
        await update.message.reply_text(start_date, reply_markup=back_cancel_keyboard)
        return DATES

    trip = context.user_data["trip"]
    trip["start_date"] = start_date
    trip["end_date"] = end_date if end_date else start_date
    dates_display = f"{start_date} - {end_date}" if end_date else start_date
    trip["dates_display"] = dates_display
    text = MSG_DETAILS_OK.format(dates=dates_display)
    await update.message.reply_text(text, reply_markup=skip_back_cancel_keyboard)
    return DETAILS


async def receive_details(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Приём деталей поездки."""
    ok, result = validate_details(update.message.text or "")
    context.user_data["trip"]["details"] = result
    return await _show_confirm(update, context)


async def _show_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Показывает сводку и переходит в CONFIRM."""
    trip = context.user_data["trip"]
    details = trip.get("details", "") or "не указаны"
    summary = (
        "📋 Проверьте данные:\n\n"
        f"🛫 Откуда: {trip['origin']}\n"
        f"🛬 Куда: {trip['destination']}\n"
        f"📅 Даты: {trip['start_date']} - {trip['end_date']}\n"
        f"📝 Особенности: {details}\n\n"
        "Всё верно?"
    )
    msg = _get_message(update)
    if update.callback_query:
        await update.callback_query.answer()
        await msg.edit_text(text=summary, reply_markup=confirm_keyboard)
    else:
        await msg.reply_text(text=summary, reply_markup=confirm_keyboard)
    return CONFIRM


async def handle_back(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Обработка кнопки «Назад»."""
    query = update.callback_query
    await query.answer()

    # Определяем текущее состояние по последнему сообщению или user_data
    # Проще: храним в user_data текущий шаг при переходах
    # Или определяем по наличию данных в trip
    trip = context.user_data.get("trip", {})

    if trip.get("start_date"):
        trip["start_date"] = ""
        trip["end_date"] = ""
        trip["dates_display"] = ""
        text = MSG_DATES_OK.format(
            origin=trip["origin"], destination=trip["destination"]
        )
        await query.message.edit_text(text=text, reply_markup=back_cancel_keyboard)
        return DATES
    if trip.get("destination"):
        trip["destination"] = ""
        trip["is_domestic"] = False
        text = MSG_DESTINATION_OK.format(origin=trip["origin"])
        await query.message.edit_text(text=text, reply_markup=back_cancel_keyboard)
        return DESTINATION
    if trip.get("origin"):
        trip["origin"] = ""
        await query.message.edit_text(text=MSG_ORIGIN, reply_markup=cancel_keyboard)
        return ORIGIN

    return ORIGIN


async def handle_skip(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Обработка кнопки «Пропустить» на шаге DETAILS."""
    context.user_data["trip"]["details"] = ""
    return await _show_confirm(update, context)


async def handle_edit(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Обработка кнопки «Изменить» — возврат к ORIGIN."""
    await newtrip_start(update, context)
    return ORIGIN


async def cancel_conversation(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    """Отмена диалога."""
    if update.callback_query:
        await update.callback_query.answer()
        await _get_message(update).edit_text(MSG_CANCELED)
    else:
        await update.message.reply_text(MSG_CANCELED)
    context.user_data.pop("trip", None)
    return ConversationHandler.END


async def handle_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Подтверждение — отправка запроса к AI."""
    query = update.callback_query
    await query.answer()

    settings = context.bot_data.get("settings")
    db = context.bot_data.get("db")
    ai_client = context.bot_data.get("ai_client")

    if not all([settings, db, ai_client]):
        await query.message.edit_text("⚠️ Ошибка конфигурации. Попробуйте позже.")
        return ConversationHandler.END

    # Rate limiting
    times: list = context.user_data.setdefault("ai_request_times", [])
    now = time.time()
    times[:] = [t for t in times if now - t < 60]
    if len(times) >= settings.MAX_AI_REQUESTS_PER_MINUTE:
        await query.message.edit_text(MSG_RATE_LIMIT)
        return ConversationHandler.END
    times.append(now)

    await query.message.edit_text(MSG_WAIT_AI)

    user = _get_user(update)
    user_id = user.id if user else 0
    username = user.username if user else None
    first_name = user.first_name if user else None

    trip = context.user_data["trip"]
    origin = trip["origin"]
    destination = trip["destination"]
    start_date = trip["start_date"]
    end_date = trip.get("end_date") or start_date
    details = trip.get("details", "")
    dates_display = trip.get("dates_display", f"{start_date} - {end_date}")
    is_domestic = trip.get("is_domestic", False)

    try:
        await db.upsert_user(user_id, username, first_name)

        result = await ai_client.get_travel_info(
            origin, destination, dates_display, details, is_domestic
        )

        if not result.get("success"):
            text = result.get("text", MSG_AI_ERROR)
            await query.message.edit_text(
                text=text, reply_markup=after_trip_keyboard
            )
            context.user_data.pop("trip", None)
            return ConversationHandler.END

        text = result["text"]
        trip_id = await db.create_trip(
            user_id, origin, destination, start_date, end_date, details, is_domestic
        )
        await db.save_ai_response(trip_id, text)
        await db.save_ai_request(
            trip_id,
            f"{origin}→{destination}",
            text[:500],
            result.get("model", ""),
            result.get("tokens_used"),
            result.get("response_time_ms"),
        )

        # Разбивка на части если > 4096
        if len(text) > TELEGRAM_MAX_MESSAGE:
            for i in range(0, len(text), TELEGRAM_MAX_MESSAGE):
                chunk = text[i : i + TELEGRAM_MAX_MESSAGE]
                await context.bot.send_message(
                    chat_id=query.message.chat.id, text=chunk
                )
            await context.bot.send_message(
                chat_id=query.message.chat.id,
                text="Готово! Можете задать новый запрос.",
                reply_markup=after_trip_keyboard,
            )
        else:
            await query.message.edit_text(
                text=text, reply_markup=after_trip_keyboard
            )

    except Exception as e:
        logger.exception("Ошибка при обработке AI-запроса: %s", e)
        await query.message.edit_text(
            "⚠️ Не удалось получить информацию. Попробуйте позже.",
            reply_markup=after_trip_keyboard,
        )

    context.user_data.pop("trip", None)
    return ConversationHandler.END


async def handle_after_trip_callback(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Обработка кнопок после поездки: new_trip, history, help."""
    query = update.callback_query
    await query.answer()

    if query.data == "new_trip":
        await newtrip_start(update, context)
    elif query.data == "history":
        from bot.handlers import MSG_HISTORY_EMPTY

        db = context.bot_data.get("db")
        settings = context.bot_data.get("settings")
        if db and settings:
            user_id = update.effective_user.id if update.effective_user else 0
            trips = await db.get_user_trips(user_id, limit=settings.HISTORY_LIMIT)
            if not trips:
                await query.message.reply_text(MSG_HISTORY_EMPTY)
            else:
                lines = []
                for t in trips:
                    lines.append(
                        f"📍 {t.get('origin', '')} → {t.get('destination', '')}"
                    )
                    lines.append(f"📅 {t.get('start_date', '')}")
                    lines.append(f"🕐 Запрос: {t.get('created_at', '')}")
                    lines.append("")
                await query.message.reply_text("\n".join(lines).strip())
        else:
            await query.message.reply_text("⚠️ Ошибка.")
    elif query.data == "help":
        from bot.handlers import MSG_HELP

        await query.message.reply_text(MSG_HELP)


def get_conversation_handler() -> ConversationHandler:
    """Возвращает настроенный ConversationHandler."""
    conv_handler = ConversationHandler(
        entry_points=[
            CommandHandler("newtrip", newtrip_start),
            CallbackQueryHandler(newtrip_start, pattern="^new_trip$"),
        ],
        states={
            ORIGIN: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, receive_origin),
                CallbackQueryHandler(cancel_conversation, pattern="^cancel$"),
            ],
            DESTINATION: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, receive_destination),
                CallbackQueryHandler(handle_back, pattern="^back$"),
                CallbackQueryHandler(cancel_conversation, pattern="^cancel$"),
            ],
            DATES: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, receive_dates),
                CallbackQueryHandler(handle_back, pattern="^back$"),
                CallbackQueryHandler(cancel_conversation, pattern="^cancel$"),
            ],
            DETAILS: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, receive_details),
                CallbackQueryHandler(handle_skip, pattern="^skip$"),
                CallbackQueryHandler(handle_back, pattern="^back$"),
                CallbackQueryHandler(cancel_conversation, pattern="^cancel$"),
            ],
            CONFIRM: [
                CallbackQueryHandler(handle_confirm, pattern="^confirm$"),
                CallbackQueryHandler(handle_edit, pattern="^edit$"),
                CallbackQueryHandler(cancel_conversation, pattern="^cancel$"),
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel_conversation)],
    )
    return conv_handler
