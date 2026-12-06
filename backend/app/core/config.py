"""Настройки серверной части. Значения берутся из переменных окружения (файл .env)."""
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv("DATABASE_URL", "postgresql+psycopg://sport:sport@postgres:5432/sport_admission")
    jwt_secret: str = os.getenv("JWT_SECRET", "change-me")
    jwt_ttl_hours: int = int(os.getenv("JWT_TTL_HOURS", "12"))
    initial_coach_login: str = os.getenv("INITIAL_COACH_LOGIN", "coach")
    initial_coach_password: str = os.getenv("INITIAL_COACH_PASSWORD", "coach12345")
    initial_coach_name: str = os.getenv("INITIAL_COACH_NAME", "Бухвалова Светлана Юрьевна")
    protocols_file: str = os.getenv("PROTOCOLS_FILE", "/config/protocols.json")
    demo_data: bool = os.getenv("DEMO_DATA", "false").lower() in ("1", "true", "yes")
    critical_log_file: str = os.getenv("CRITICAL_LOG_FILE", "/var/log/sport-admission/critical.log")
    max_failed_logins: int = 5
    lock_minutes: int = 10


settings = Settings()
