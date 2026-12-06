"""Вход в систему: проверка логина и пароля, блокировка после 5 неудачных попыток."""
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.db import get_db
from app.core.errors import AppError
from app.core.security import create_token, verify_password
from app.repositories import AthleteRepository, EventLogRepository, UserRepository
from app.schemas import LoginIn

router = APIRouter(prefix="/auth", tags=["auth"])


def user_out(user, db) -> dict:
    a = AthleteRepository(db).by_user(user.id) if user.role == "athlete" else None
    return {"id": user.id, "login": user.login, "full_name": user.full_name, "role": user.role,
            "athlete_id": a.id if a else None, "group_name": a.group_name if a else None}


@router.post("/login")
def login(data: LoginIn, db: Session = Depends(get_db)):
    users, log = UserRepository(db), EventLogRepository(db)
    user = users.by_login(data.login.strip())
    now = datetime.now().astimezone()
    if user and user.locked_until and user.locked_until > now:
        raise AppError("Учетная запись временно заблокирована. Повторите попытку через 10 минут.", status_code=423)
    if not user or not verify_password(data.password, user.password_hash):
        if user:
            user.failed_attempts += 1
            if user.failed_attempts >= settings.max_failed_logins:
                user.locked_until, user.failed_attempts = now + timedelta(minutes=settings.lock_minutes), 0
                log.write("Блокировка учетной записи", f"Логин {user.login}: {settings.max_failed_logins} неудачных попыток входа", "warning", user.id)
                db.commit()
                raise AppError("Учетная запись временно заблокирована. Повторите попытку через 10 минут.", status_code=423)
            log.write("Неудачный вход", f"Логин {user.login}: неверный пароль (попытка {user.failed_attempts} из {settings.max_failed_logins})", "warning")
        else:
            log.write("Неудачный вход", f"Логин {data.login[:64]}: пользователь не найден", "warning")
        db.commit()
        raise AppError("Неверный логин или пароль.", status_code=401)
    if not user.is_active:
        raise AppError("Учетная запись заблокирована. Обратитесь к тренеру.", status_code=403)
    user.failed_attempts, user.locked_until = 0, None
    log.write("Вход в систему", f"{user.full_name}", user_id=user.id)
    db.commit()
    return {"token": create_token(user.id, user.role), "user": user_out(user, db)}


@router.get("/me")
def me(user=Depends(get_current_user), db: Session = Depends(get_db)):
    return user_out(user, db)
