"""Клиент для OpenRouter API (Perplexity)."""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any

from openai import AsyncOpenAI

from ai.prompts import SYSTEM_PROMPT, get_user_prompt
from utils.logger import setup_logger

logger = setup_logger(__name__)

MSG_TIMEOUT = "⏱ Запрос занял слишком много времени. Попробуйте позже."
MSG_RATE_LIMIT = "🚫 Превышен лимит запросов. Попробуйте через час."
MSG_ERROR = "⚠️ Не удалось получить информацию. Попробуйте позже."


class AIClient:
    """Клиент для запросов к AI через OpenRouter."""

    def __init__(
        self,
        api_key: str,
        model: str = "perplexity/sonar-pro",
        timeout: int = 30,
        max_retries: int = 3,
    ) -> None:
        """Инициализация клиента.

        Args:
            api_key: API-ключ OpenRouter.
            model: Модель AI.
            timeout: Таймаут запроса в секундах.
            max_retries: Максимум повторных попыток.
        """
        self._client = AsyncOpenAI(
            api_key=api_key,
            base_url="https://openrouter.ai/api/v1",
        )
        self._model = model
        self._timeout = timeout
        self._max_retries = max_retries

    async def get_travel_info(
        self,
        origin: str,
        destination: str,
        dates: str,
        details: str,
        is_domestic: bool = False,
    ) -> dict[str, Any]:
        """Получает информацию о поездке от AI.

        Args:
            origin: Город отправления.
            destination: Город назначения.
            dates: Даты поездки.
            details: Дополнительные детали.
            is_domestic: Внутренняя поездка.

        Returns:
            Словарь с полями: text, tokens_used, response_time_ms, model, success.
        """
        user_prompt = get_user_prompt(origin, destination, dates, details, is_domestic)
        start_time = time.monotonic()

        logger.info(
            "AI API request: origin=%s, destination=%s, dates=%s, is_domestic=%s, "
            "model=%s",
            origin, destination, dates, is_domestic, self._model,
        )

        for attempt in range(self._max_retries):
            try:
                if attempt > 0:
                    logger.info("AI API retry attempt %d/%d", attempt + 1, self._max_retries)
                response = await asyncio.wait_for(
                    self._client.chat.completions.create(
                        model=self._model,
                        messages=[
                            {"role": "system", "content": SYSTEM_PROMPT},
                            {"role": "user", "content": user_prompt},
                        ],
                    ),
                    timeout=self._timeout,
                )
                elapsed_ms = int((time.monotonic() - start_time) * 1000)

                if response.choices and response.choices[0].message:
                    text = response.choices[0].message.content or ""
                    tokens = (
                        response.usage.total_tokens
                        if response.usage
                        else None
                    )
                    logger.info(
                        "AI API success: model=%s, tokens=%s, time=%dms, "
                        "route=%s -> %s",
                        self._model, tokens, elapsed_ms, origin, destination,
                    )
                    return {
                        "text": text,
                        "tokens_used": tokens or 0,
                        "response_time_ms": elapsed_ms,
                        "model": self._model,
                        "success": True,
                    }

                logger.warning("AI API empty response: origin=%s, destination=%s", origin, destination)
                return self._error_result(MSG_ERROR, elapsed_ms)

            except asyncio.TimeoutError:
                elapsed_ms = int((time.monotonic() - start_time) * 1000)
                logger.warning(
                    "AI API timeout: attempt=%d, timeout=%ds, origin=%s, destination=%s",
                    attempt + 1, self._timeout, origin, destination,
                )
                if attempt == self._max_retries - 1:
                    return self._error_result(MSG_TIMEOUT, elapsed_ms)
                await asyncio.sleep(2**attempt)

            except Exception as e:
                elapsed_ms = int((time.monotonic() - start_time) * 1000)
                logger.warning(
                    "AI API error: attempt=%d, origin=%s, destination=%s, error=%s",
                    attempt + 1, origin, destination, str(e),
                )
                logger.debug("AI API full traceback", exc_info=True)

                if "429" in str(e) or "rate" in str(e).lower():
                    return self._error_result(MSG_RATE_LIMIT, elapsed_ms)

                if attempt == self._max_retries - 1:
                    return self._error_result(MSG_ERROR, elapsed_ms)
                await asyncio.sleep(2**attempt)

        elapsed_ms = int((time.monotonic() - start_time) * 1000)
        logger.error(
            "AI API failed after %d attempts: origin=%s, destination=%s",
            self._max_retries, origin, destination,
        )
        return self._error_result(MSG_ERROR, elapsed_ms)

    def _error_result(self, text: str, elapsed_ms: int) -> dict[str, Any]:
        """Формирует результат при ошибке."""
        return {
            "text": text,
            "tokens_used": 0,
            "response_time_ms": elapsed_ms,
            "model": self._model,
            "success": False,
        }
