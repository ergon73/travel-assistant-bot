"""Фикстуры для тестов."""

from __future__ import annotations

import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest
import pytest_asyncio

from ai.client import AIClient
from db.database import Database


@pytest.fixture
def tmp_db_path() -> str:
    """Путь к временному файлу БД."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        path = f.name
    yield path
    Path(path).unlink(missing_ok=True)


@pytest_asyncio.fixture
async def tmp_db(tmp_db_path: str):
    """Создаёт временную БД, инициализирует таблицы, закрывает после теста."""
    db = Database(tmp_db_path)
    await db.init_db()
    yield db
    await db.close()


@pytest.fixture
def ai_client():
    """Мок AIClient без реальных запросов к API."""
    client = MagicMock(spec=AIClient)
    client.get_travel_info = AsyncMock(
        return_value={
            "text": "Тестовый ответ AI",
            "tokens_used": 100,
            "response_time_ms": 500,
            "model": "perplexity/sonar-pro",
            "success": True,
        }
    )
    return client
