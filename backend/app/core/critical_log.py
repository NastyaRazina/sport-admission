"""Модуль журнала критических событий: дублирует предупреждения и ошибки в отдельный файл."""
import logging
import os

from app.core.config import settings

_logger = logging.getLogger("sport_admission.critical")


def _setup() -> None:
    if _logger.handlers:
        return
    _logger.setLevel(logging.WARNING)
    try:
        os.makedirs(os.path.dirname(settings.critical_log_file), exist_ok=True)
        handler: logging.Handler = logging.FileHandler(settings.critical_log_file, encoding="utf-8")
    except OSError:
        handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    _logger.addHandler(handler)


def write_critical(level: str, event_type: str, message: str) -> None:
    _setup()
    _logger.log(logging.ERROR if level == "error" else logging.WARNING, "%s: %s", event_type, message)
