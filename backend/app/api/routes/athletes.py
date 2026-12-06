"""Модуль ведения базы спортсменов и статистика спортсмена."""
from datetime import date, datetime, timedelta
from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import current_athlete, get_current_user, require_coach
from app.core.db import get_db
from app.core.errors import NotFound, ValidationFailed
from app.core.security import generate_password, hash_password
from app.models import Athlete, ProtocolExercise
from app.repositories import (AthleteRepository, EventLogRepository, LoadRepository, ProtocolRepository, RuleRepository,
                              UserRepository)
from app.schemas import AthleteIn, LoadIn, ProtocolIn, RuleIn
from app.services.admission_service import AdmissionService
from app.services.report_service import ReportService, check_period

router = APIRouter()



def athlete_out(a: Athlete) -> dict:
    return {"id": a.id, "full_name": a.user.full_name, "login": a.user.login, "is_active": a.user.is_active,
            "birth_date": a.birth_date.isoformat(), "sport": a.sport, "group_name": a.group_name,
            "medical_valid_until": a.medical_valid_until.isoformat(), "medical_expired": a.medical_valid_until < date.today()}


def check_athlete(data: AthleteIn) -> None:
    if len(data.full_name.strip()) < 5:
        raise ValidationFailed("Укажите ФИО спортсмена.", "full_name")
    if not data.login.strip() or len(data.login) > 64:
        raise ValidationFailed("Укажите логин (не более 64 символов).", "login")
    if not data.group_name.strip():
        raise ValidationFailed("Укажите группу.", "group_name")
    if not data.sport.strip():
        raise ValidationFailed("Укажите вид спорта.", "sport")
    if data.birth_date >= date.today():
        raise ValidationFailed("Дата рождения указана неверно.", "birth_date")


@router.get("/athletes", tags=["athletes"])
def list_athletes(group: str | None = None, search: str | None = None, coach=Depends(require_coach), db: Session = Depends(get_db)):
    repo = AthleteRepository(db)
    return {"items": [athlete_out(a) for a in repo.list(coach.id, group, search)], "groups": repo.groups(coach.id)}


@router.post("/athletes", tags=["athletes"])
def create_athlete(data: AthleteIn, coach=Depends(require_coach), db: Session = Depends(get_db)):
    check_athlete(data)
    users = UserRepository(db)
    if users.by_login(data.login.strip()):
        raise ValidationFailed("Пользователь с таким логином уже существует.", "login")
    password = generate_password()
    user = users.create(data.login.strip(), hash_password(password), data.full_name.strip(), "athlete")
    a = AthleteRepository(db).save(Athlete(user_id=user.id, coach_id=coach.id, birth_date=data.birth_date, sport=data.sport.strip(),
                                           group_name=data.group_name.strip(), medical_valid_until=data.medical_valid_until))
    EventLogRepository(db).write("Добавление спортсмена", f"{user.full_name}, группа {a.group_name}", user_id=coach.id)
    db.commit()
    return {"athlete": athlete_out(a), "password": password}


@router.put("/athletes/{athlete_id}", tags=["athletes"])
def update_athlete(athlete_id: int, data: AthleteIn, coach=Depends(require_coach), db: Session = Depends(get_db)):
    check_athlete(data)
    a = AthleteRepository(db).get(athlete_id)
    if not a or a.coach_id != coach.id:
        raise NotFound("Спортсмен не найден.")
    a.user.full_name, a.user.is_active = data.full_name.strip(), data.is_active
    a.birth_date, a.sport, a.group_name, a.medical_valid_until = data.birth_date, data.sport.strip(), data.group_name.strip(), data.medical_valid_until
    EventLogRepository(db).write("Изменение спортсмена", f"{a.user.full_name}" + ("" if data.is_active else ": учетная запись заблокирована"), user_id=coach.id)
    db.commit()
    return athlete_out(a)


@router.get("/athletes/{athlete_id}/statistics", tags=["athletes"])
def athlete_statistics(athlete_id: int, date_from: date | None = None, date_to: date | None = None,
                       coach=Depends(require_coach), db: Session = Depends(get_db)):
    a = AthleteRepository(db).get(athlete_id)
    if not a or a.coach_id != coach.id:
        raise NotFound("Спортсмен не найден.")
    date_to = date_to or date.today()
    date_from = date_from or date_to - timedelta(days=29)
    return {"athlete": athlete_out(a), **ReportService(db).athlete_statistics(a, date_from, date_to),
            "date_from": date_from.isoformat(), "date_to": date_to.isoformat()}
