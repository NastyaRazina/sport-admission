"""Модуль проверки учетных данных и модуль контроля доступа по ролям."""
from fastapi import Depends, Header
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.errors import AppError, Forbidden
from app.core.security import decode_token
from app.models import Athlete, User
from app.repositories import AthleteRepository, UserRepository


def get_current_user(authorization: str | None = Header(default=None), db: Session = Depends(get_db)) -> User:
    """Проверяет токен доступа из заголовка Authorization: Bearer <token>."""
    if not authorization or not authorization.startswith("Bearer "):
        raise AppError("Требуется вход в систему.", status_code=401)
    try:
        payload = decode_token(authorization.removeprefix("Bearer "))
    except Exception:
        raise AppError("Сеанс работы истек. Войдите в систему повторно.", status_code=401)
    user = UserRepository(db).get(int(payload["sub"]))
    if not user or not user.is_active:
        raise AppError("Учетная запись заблокирована.", status_code=401)
    return user


def require_role(role: str):
    """Пропускает запрос только пользователю с указанной ролью."""
    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role != role:
            raise Forbidden("Недостаточно прав.")
        return user
    return checker


require_coach = require_role("coach")
require_athlete = require_role("athlete")


def current_athlete(user: User = Depends(require_athlete), db: Session = Depends(get_db)) -> Athlete:
    athlete = AthleteRepository(db).by_user(user.id)
    if not athlete:
        raise Forbidden("Недостаточно прав.")
    return athlete
