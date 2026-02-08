"""Модуль работы с SQLite базой данных через aiosqlite."""

from __future__ import annotations

from typing import Any

import aiosqlite

from utils.logger import setup_logger

logger = setup_logger(__name__)

INIT_SQL = """
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    telegram_username TEXT,
    first_name TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS trips (
    trip_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    origin TEXT NOT NULL,
    destination TEXT NOT NULL,
    start_date TEXT NOT NULL,
    end_date TEXT,
    details TEXT,
    is_domestic INTEGER DEFAULT 0,
    ai_response TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS ai_requests (
    request_id INTEGER PRIMARY KEY AUTOINCREMENT,
    trip_id INTEGER NOT NULL,
    prompt TEXT NOT NULL,
    response TEXT NOT NULL,
    model TEXT DEFAULT 'perplexity/sonar-pro',
    tokens_used INTEGER,
    response_time_ms INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (trip_id) REFERENCES trips(trip_id)
);

CREATE INDEX IF NOT EXISTS idx_trips_user ON trips(user_id);
CREATE INDEX IF NOT EXISTS idx_requests_trip ON ai_requests(trip_id);
"""


class Database:
    """Класс для работы с SQLite базой данных."""

    def __init__(self, db_path: str) -> None:
        """Инициализация подключения к БД.

        Args:
            db_path: Путь к файлу базы данных.
        """
        self._db_path = db_path
        self._connection: aiosqlite.Connection | None = None

    async def init_db(self) -> None:
        """Создаёт таблицы в базе данных при первом запуске."""
        try:
            self._connection = await aiosqlite.connect(self._db_path)
            await self._connection.executescript(INIT_SQL)
            await self._connection.commit()
            logger.info("База данных инициализирована: %s", self._db_path)
        except Exception as e:
            logger.error("Ошибка инициализации БД: %s", e)
            raise

    async def _get_connection(self) -> aiosqlite.Connection:
        """Возвращает активное соединение с БД."""
        if self._connection is None:
            raise RuntimeError("База данных не инициализирована. Вызовите init_db()")
        return self._connection

    async def upsert_user(
        self,
        user_id: int,
        username: str | None,
        first_name: str | None,
    ) -> None:
        """Создаёт или обновляет запись пользователя.

        Args:
            user_id: Telegram ID пользователя.
            username: Имя пользователя в Telegram (без @).
            first_name: Имя пользователя.
        """
        try:
            conn = await self._get_connection()
            await conn.execute(
                """
                INSERT INTO users (user_id, telegram_username, first_name, last_active)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(user_id) DO UPDATE SET
                    telegram_username = excluded.telegram_username,
                    first_name = excluded.first_name,
                    last_active = excluded.last_active
                """,
                (user_id, username, first_name),
            )
            await conn.commit()
        except Exception as e:
            logger.error("Ошибка upsert_user user_id=%s: %s", user_id, e)
            raise

    async def create_trip(
        self,
        user_id: int,
        origin: str,
        destination: str,
        start_date: str,
        end_date: str | None,
        details: str | None,
        is_domestic: bool,
    ) -> int:
        """Создаёт запись поездки.

        Args:
            user_id: Telegram ID пользователя.
            origin: Город отправления.
            destination: Город назначения.
            start_date: Дата начала (YYYY-MM-DD или текст).
            end_date: Дата окончания или None.
            details: Дополнительные детали.
            is_domestic: Внутренняя поездка (Россия).

        Returns:
            ID созданной поездки.
        """
        try:
            conn = await self._get_connection()
            cursor = await conn.execute(
                """
                INSERT INTO trips (user_id, origin, destination, start_date, end_date,
                                  details, is_domestic)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    origin,
                    destination,
                    start_date,
                    end_date,
                    details,
                    1 if is_domestic else 0,
                ),
            )
            await conn.commit()
            return int(cursor.lastrowid or 0)
        except Exception as e:
            logger.error("Ошибка create_trip user_id=%s: %s", user_id, e)
            raise

    async def save_ai_response(self, trip_id: int, ai_response: str) -> None:
        """Сохраняет ответ AI в запись поездки.

        Args:
            trip_id: ID поездки.
            ai_response: Текст ответа AI.
        """
        try:
            conn = await self._get_connection()
            await conn.execute(
                "UPDATE trips SET ai_response = ? WHERE trip_id = ?",
                (ai_response, trip_id),
            )
            await conn.commit()
        except Exception as e:
            logger.error("Ошибка save_ai_response trip_id=%s: %s", trip_id, e)
            raise

    async def save_ai_request(
        self,
        trip_id: int,
        prompt: str,
        response: str,
        model: str,
        tokens_used: int | None,
        response_time_ms: int | None,
    ) -> None:
        """Сохраняет запись о запросе к AI.

        Args:
            trip_id: ID поездки.
            prompt: Текст промпта.
            response: Текст ответа.
            model: Использованная модель.
            tokens_used: Количество токенов.
            response_time_ms: Время ответа в мс.
        """
        try:
            conn = await self._get_connection()
            await conn.execute(
                """
                INSERT INTO ai_requests (trip_id, prompt, response, model,
                                        tokens_used, response_time_ms)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (trip_id, prompt, response, model, tokens_used, response_time_ms),
            )
            await conn.commit()
        except Exception as e:
            logger.error("Ошибка save_ai_request trip_id=%s: %s", trip_id, e)
            raise

    async def get_user_trips(self, user_id: int, limit: int = 10) -> list[dict[str, Any]]:
        """Получает список поездок пользователя.

        Args:
            user_id: Telegram ID пользователя.
            limit: Максимальное количество записей.

        Returns:
            Список словарей с данными поездок.
        """
        try:
            conn = await self._get_connection()
            conn.row_factory = aiosqlite.Row
            cursor = await conn.execute(
                """
                SELECT trip_id, origin, destination, start_date, end_date,
                       created_at
                FROM trips
                WHERE user_id = ?
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (user_id, limit),
            )
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
        except Exception as e:
            logger.error("Ошибка get_user_trips user_id=%s: %s", user_id, e)
            raise

    async def close(self) -> None:
        """Закрывает соединение с базой данных."""
        if self._connection:
            await self._connection.close()
            self._connection = None
            logger.info("Соединение с БД закрыто")
