"""Валидация пользовательского ввода."""

from __future__ import annotations

import re
from datetime import date

from dateutil import parser as date_parser

# Список крупных российских городов для определения внутренней поездки
RUSSIAN_CITIES = {
    "москва",
    "санкт-петербург",
    "казань",
    "сочи",
    "новосибирск",
    "екатеринбург",
    "нижний новгород",
    "калининград",
    "владивосток",
    "краснодар",
    "самара",
    "ростов-на-дону",
    "уфа",
    "красноярск",
    "воронеж",
    "пермь",
    "волгоград",
}

# Шаблон даты ДД.ММ.ГГГГ
DATE_PATTERN = re.compile(r"(\d{1,2})\.(\d{1,2})\.(\d{4})")
MAX_DETAILS_LENGTH = 500


def validate_city(text: str) -> tuple[bool, str]:
    """Проверяет корректность названия города.

    Args:
        text: Введённый пользователем текст.

    Returns:
        (True, очищенный_текст) при успехе или (False, сообщение_ошибки).
    """
    cleaned = text.strip()
    if not cleaned:
        return False, "Введите название города."
    if len(cleaned) < 2:
        return False, "Название города должно быть не менее 2 символов."
    return True, cleaned


def validate_dates(text: str) -> tuple[bool, str, str | None]:
    """Парсит и проверяет даты поездки.

    Поддерживает форматы:
    - 15.03.2026
    - 15.03.2026 - 22.03.2026
    - 15.03.2026-22.03.2026

    Args:
        text: Строка с датой или диапазоном дат.

    Returns:
        (True, start_date, end_date) при успехе или (False, сообщение_ошибки, None).
    """
    cleaned = text.strip()
    if not cleaned:
        return False, "Введите даты. Формат: ДД.ММ.ГГГГ или ДД.ММ.ГГГГ - ДД.ММ.ГГГГ", None

    today = date.today()

    # Разделитель: пробел-дефис-пробел или просто дефис
    parts = re.split(r"\s*-\s*", cleaned, maxsplit=1)
    start_str = parts[0].strip()

    match = DATE_PATTERN.match(start_str)
    if not match:
        return (
            False,
            "Неверный формат даты. Используйте ДД.ММ.ГГГГ (например, 15.03.2026)",
            None,
        )

    try:
        start_date = date_parser.parse(start_str, dayfirst=True).date()
    except (ValueError, TypeError):
        return False, "Некорректная дата начала.", None

    if start_date < today:
        return False, "Дата начала не может быть в прошлом.", None

    end_date: date | None = None
    if len(parts) > 1:
        end_str = parts[1].strip()
        end_match = DATE_PATTERN.match(end_str)
        if not end_match:
            return (
                False,
                "Неверный формат даты окончания. Используйте ДД.ММ.ГГГГ",
                None,
            )
        try:
            end_date = date_parser.parse(end_str, dayfirst=True).date()
        except (ValueError, TypeError):
            return False, "Некорректная дата окончания.", None
        if end_date < start_date:
            return False, "Дата окончания не может быть раньше даты начала.", None

    start_formatted = start_date.strftime("%d.%m.%Y")
    end_formatted = end_date.strftime("%d.%m.%Y") if end_date else None

    return True, start_formatted, end_formatted


def validate_details(text: str) -> tuple[bool, str]:
    """Обрезает текст деталей до допустимой длины.

    Args:
        text: Введённый пользователем текст.

    Returns:
        (True, обрезанный_текст) — валидация всегда проходит.
    """
    cleaned = text.strip()
    if len(cleaned) > MAX_DETAILS_LENGTH:
        return True, cleaned[:MAX_DETAILS_LENGTH]
    return True, cleaned


def is_domestic_trip(origin: str, destination: str) -> bool:
    """Определяет, является ли поездка внутренней (Россия → Россия).

    Args:
        origin: Город отправления.
        destination: Город назначения.

    Returns:
        True если оба города в России.
    """
    origin_lower = origin.strip().lower()
    dest_lower = destination.strip().lower()

    # Проверка на "Россия" в названии
    if "россия" in origin_lower and "россия" in dest_lower:
        return True

    # Проверка по списку российских городов
    return origin_lower in RUSSIAN_CITIES and dest_lower in RUSSIAN_CITIES
