"""Тесты для db.database."""

from __future__ import annotations

import pytest

from db.database import Database


@pytest.mark.asyncio
async def test_init_db(tmp_db: Database) -> None:
    """Создание таблиц без ошибок."""
    trips = await tmp_db.get_user_trips(999, limit=1)
    assert trips == []


@pytest.mark.asyncio
async def test_upsert_user(tmp_db: Database) -> None:
    """Создание и обновление пользователя."""
    await tmp_db.upsert_user(1, "testuser", "Test")
    await tmp_db.upsert_user(1, "testuser2", "Test Updated")
    # Не должно быть исключения
    trip_id = await tmp_db.create_trip(
        1, "Москва", "Казань", "15.03.2026", "22.03.2026", None, True
    )
    assert trip_id > 0


@pytest.mark.asyncio
async def test_create_trip(tmp_db: Database) -> None:
    """Создание поездки, проверка возврата trip_id."""
    await tmp_db.upsert_user(2, None, "User2")
    trip_id = await tmp_db.create_trip(
        2, "Москва", "Париж", "01.06.2026", "10.06.2026", "отпуск", False
    )
    assert trip_id == 1


@pytest.mark.asyncio
async def test_get_user_trips(tmp_db: Database) -> None:
    """Получение поездок пользователя."""
    await tmp_db.upsert_user(3, None, None)
    await tmp_db.create_trip(3, "A", "B", "01.01.2026", None, None, False)
    await tmp_db.create_trip(3, "B", "C", "15.01.2026", None, None, False)
    trips = await tmp_db.get_user_trips(3, limit=10)
    assert len(trips) == 2
    origins = {t["origin"] for t in trips}
    destinations = {t["destination"] for t in trips}
    assert origins == {"A", "B"}
    assert destinations == {"B", "C"}


@pytest.mark.asyncio
async def test_get_user_trips_empty(tmp_db: Database) -> None:
    """Пустой результат для нового пользователя."""
    trips = await tmp_db.get_user_trips(99999, limit=10)
    assert trips == []
