"""Модуль настройки протоколов разминки."""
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



def protocol_out(p) -> dict:
    return {"id": p.id, "mode": p.mode, "name": p.name, "description": p.description, "is_active": p.is_active,
            "exercises": [{"id": e.id, "order_no": e.order_no, "name": e.name, "instruction": e.instruction,
                           "target_value": e.target_value, "unit": e.unit, "is_required": e.is_required} for e in p.exercises]}


@router.get("/protocols", tags=["protocols"])
def list_protocols(user=Depends(get_current_user), db: Session = Depends(get_db)):
    return [protocol_out(p) for p in ProtocolRepository(db).list()]


@router.put("/protocols/{mode}", tags=["protocols"])
def save_protocol(mode: str, data: ProtocolIn, coach=Depends(require_coach), db: Session = Depends(get_db)):
    repo = ProtocolRepository(db)
    p = repo.by_mode(mode)
    if not p:
        raise NotFound("Протокол не найден.")
    if not data.name.strip():
        raise ValidationFailed("Укажите название протокола.", "name")
    if not data.exercises:
        raise ValidationFailed("Протокол должен содержать хотя бы одно упражнение.", "exercises")
    for e in data.exercises:
        if not e.name.strip() or not e.instruction.strip():
            raise ValidationFailed("Для каждого упражнения укажите название и инструкцию.", "exercises")
        if e.target_value <= 0 or e.unit not in ("reps", "sec"):
            raise ValidationFailed("Целевой объем должен быть больше нуля.", "exercises")
    # упражнения, уже использованные в сеансах, сохраняются; новый набор заменяет порядок и параметры
    old = {e.order_no: e for e in p.exercises}
    keep = []
    for i, e in enumerate(data.exercises, start=1):
        ex = old.get(i) or ProtocolExercise(order_no=i)
        ex.name, ex.instruction, ex.target_value, ex.unit, ex.is_required = e.name.strip(), e.instruction.strip(), e.target_value, e.unit, e.is_required
        keep.append(ex)
    p.exercises = keep
    p.name, p.updated_at = data.name.strip(), datetime.now().astimezone()
    EventLogRepository(db).write("Изменение протокола", f"{p.name}: {len(keep)} упр.", user_id=coach.id)
    db.commit()
    return protocol_out(p)
