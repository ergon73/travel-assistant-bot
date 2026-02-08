"""Тесты для ai.client с моками."""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from ai.client import AIClient


@pytest.mark.asyncio
async def test_get_travel_info_success() -> None:
    """Мок успешного ответа AI."""
    with patch("ai.client.AsyncOpenAI") as mock_openai:
        mock_client = mock_openai.return_value
        mock_client.chat.completions.create = AsyncMock(
            return_value=MagicMock(
                choices=[
                    MagicMock(
                        message=MagicMock(content="Ответ про визы и таможню")
                    )
                ],
                usage=MagicMock(total_tokens=150),
            )
        )
        client = AIClient(api_key="test-key")
        result = await client.get_travel_info(
            "Москва", "Париж", "15.03.2026 - 22.03.2026", "", False
        )
        assert result["success"] is True
        assert "визы" in result["text"].lower() or "таможн" in result["text"].lower()
        assert result["tokens_used"] == 150


@pytest.mark.asyncio
async def test_get_travel_info_timeout() -> None:
    """Мок таймаута -> success=False."""
    with patch("ai.client.AsyncOpenAI") as mock_openai:
        mock_client = mock_openai.return_value
        mock_client.chat.completions.create = AsyncMock(
            side_effect=asyncio.TimeoutError()
        )
        client = AIClient(api_key="test-key", timeout=30, max_retries=1)
        result = await client.get_travel_info(
            "Москва", "Париж", "15.03.2026", "", False
        )
        assert result["success"] is False
        assert "времени" in result["text"].lower() or "время" in result["text"].lower()


@pytest.mark.asyncio
async def test_get_travel_info_domestic() -> None:
    """Проверка что используется domestic промпт."""
    prompt_used = None

    async def capture_prompt(*args, **kwargs):
        nonlocal prompt_used
        messages = kwargs.get("messages", [])
        for m in messages:
            if m.get("role") == "user":
                prompt_used = m.get("content", "")
                break
        return MagicMock(
            choices=[MagicMock(message=MagicMock(content="Транспорт: поезд"))],
            usage=MagicMock(total_tokens=50),
        )

    with patch("ai.client.AsyncOpenAI") as mock_openai:
        mock_client = mock_openai.return_value
        mock_client.chat.completions.create = AsyncMock(side_effect=capture_prompt)
        client = AIClient(api_key="test-key")
        await client.get_travel_info(
            "Москва", "Казань", "01.04.2026", "", True
        )
        assert prompt_used is not None
        assert "внутренняя" in prompt_used.lower() or "россии" in prompt_used.lower()
        assert "виз" not in prompt_used.lower() or "не пиши" in prompt_used.lower()
