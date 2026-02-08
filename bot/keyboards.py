"""Inline-клавиатуры для бота."""

from __future__ import annotations

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

# Одна кнопка отмены
cancel_keyboard = InlineKeyboardMarkup(
    [[InlineKeyboardButton("❌ Отменить", callback_data="cancel")]]
)

# Назад и отмена
back_cancel_keyboard = InlineKeyboardMarkup(
    [
        [
            InlineKeyboardButton("◀️ Назад", callback_data="back"),
            InlineKeyboardButton("❌ Отменить", callback_data="cancel"),
        ]
    ]
)

# Пропустить, назад, отмена
skip_back_cancel_keyboard = InlineKeyboardMarkup(
    [
        [
            InlineKeyboardButton("Пропустить", callback_data="skip"),
            InlineKeyboardButton("◀️ Назад", callback_data="back"),
            InlineKeyboardButton("❌ Отменить", callback_data="cancel"),
        ]
    ]
)

# Подтвердить, изменить, отмена
confirm_keyboard = InlineKeyboardMarkup(
    [
        [
            InlineKeyboardButton("✅ Подтвердить", callback_data="confirm"),
            InlineKeyboardButton("✏️ Изменить", callback_data="edit"),
            InlineKeyboardButton("❌ Отменить", callback_data="cancel"),
        ]
    ]
)

# После поездки: новая, история, помощь
after_trip_keyboard = InlineKeyboardMarkup(
    [
        [
            InlineKeyboardButton("🔄 Новая поездка", callback_data="new_trip"),
            InlineKeyboardButton("📜 История", callback_data="history"),
            InlineKeyboardButton("ℹ️ Помощь", callback_data="help"),
        ]
    ]
)
