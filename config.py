"""Конфигурация приложения. Загружает переменные из .env файла."""

from __future__ import annotations

import os

from dotenv import load_dotenv

load_dotenv()


class Settings:
    """Настройки приложения, загружаемые из переменных окружения."""

    # Telegram
    TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")

    # OpenRouter / AI
    OPENROUTER_API_KEY: str = os.getenv("OPENROUTER_API_KEY", "")
    AI_MODEL: str = os.getenv("AI_MODEL", "perplexity/sonar-pro")
    AI_TIMEOUT_SECONDS: int = int(os.getenv("AI_TIMEOUT_SECONDS", "30"))
    AI_MAX_RETRIES: int = int(os.getenv("AI_MAX_RETRIES", "3"))

    # Database
    DATABASE_PATH: str = os.getenv("DATABASE_PATH", "./travel_bot.db")

    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE: str = os.getenv("LOG_FILE", "./logs/bot.log")

    # Rate Limiting
    MAX_AI_REQUESTS_PER_MINUTE: int = int(os.getenv("MAX_AI_REQUESTS_PER_MINUTE", "5"))

    # Session
    SESSION_TIMEOUT_MINUTES: int = int(os.getenv("SESSION_TIMEOUT_MINUTES", "30"))
    HISTORY_LIMIT: int = int(os.getenv("HISTORY_LIMIT", "10"))

    def validate(self) -> None:
        """Проверяет наличие обязательных настроек."""
        if not self.TELEGRAM_BOT_TOKEN:
            raise ValueError("TELEGRAM_BOT_TOKEN не задан в .env")
        if not self.OPENROUTER_API_KEY:
            raise ValueError("OPENROUTER_API_KEY не задан в .env")


settings = Settings()
