"""Тесты для utils.validators."""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from utils.validators import is_domestic_trip, validate_city, validate_dates


def test_validate_city_valid() -> None:
    """Москва -> True."""
    ok, result = validate_city("Москва")
    assert ok is True
    assert result == "Москва"


def test_validate_city_empty() -> None:
    """Пустая строка -> False."""
    ok, result = validate_city("")
    assert ok is False
    assert "город" in result.lower()


def test_validate_city_short() -> None:
    """Один символ -> False."""
    ok, result = validate_city("М")
    assert ok is False
    assert "2" in result or "символ" in result.lower()


def test_validate_dates_single() -> None:
    """Одна дата 15.03.2026 -> True."""
    ok, start, end = validate_dates("15.03.2026")
    assert ok is True
    assert start == "15.03.2026"
    assert end is None


def test_validate_dates_range() -> None:
    """Диапазон дат -> True."""
    ok, start, end = validate_dates("15.03.2026 - 22.03.2026")
    assert ok is True
    assert start == "15.03.2026"
    assert end == "22.03.2026"


def test_validate_dates_past() -> None:
    """Дата в прошлом -> False."""
    past = date.today() - timedelta(days=1)
    date_str = past.strftime("%d.%m.%Y")
    ok, result, _ = validate_dates(date_str)
    assert ok is False
    assert "прошл" in result.lower() or "прошлом" in result.lower()


def test_validate_dates_invalid_format() -> None:
    """Формат ISO 2026-03-15 -> False."""
    ok, result, _ = validate_dates("2026-03-15")
    assert ok is False
    assert "формат" in result.lower() or "ДД.ММ" in result


def test_validate_dates_end_before_start() -> None:
    """Конец раньше начала -> False."""
    ok, result, _ = validate_dates("22.03.2026 - 15.03.2026")
    assert ok is False
    assert "раньше" in result.lower() or "начал" in result.lower()


def test_is_domestic_trip_true() -> None:
    """Москва -> Казань -> True."""
    assert is_domestic_trip("Москва", "Казань") is True


def test_is_domestic_trip_false() -> None:
    """Москва -> Париж -> False."""
    assert is_domestic_trip("Москва", "Париж") is False
