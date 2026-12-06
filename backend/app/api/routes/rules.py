"""Модуль настройки правил допуска (база правил)."""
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



def rule_out(r) -> dict:
    f = lambda v: None if v is None else float(v)
    return {"code": r.code, "name": r.name, "operator": r.operator, "warn_threshold": f(r.warn_threshold),
            "deny_threshold": f(r.deny_threshold), "is_enabled": r.is_enabled}


@router.get("/rules", tags=["rules"])
def list_rules(coach=Depends(require_coach), db: Session = Depends(get_db)):
    return [rule_out(r) for r in RuleRepository(db).all()]


@router.put("/rules", tags=["rules"])
def update_rules(data: list[RuleIn], coach=Depends(require_coach), db: Session = Depends(get_db)):
    repo, log = RuleRepository(db), EventLogRepository(db)
    for item in data:
        r = repo.get(item.code)
        if not r:
            raise NotFound(f"Правило {item.code} не найдено.")
        w, d = item.warn_threshold, item.deny_threshold
        if r.operator in (">=", ">") and w is not None and d is not None and d <= w:
            raise ValidationFailed(f"{r.code}: порог запрета должен быть строже порога ограничения.", item.code)
        if r.operator == "<" and w is not None and d is not None and d >= w:
            raise ValidationFailed(f"{r.code}: порог запрета должен быть строже порога ограничения.", item.code)
        new_w = None if w is None else Decimal(str(w))
        new_d = None if d is None else Decimal(str(d))
        changed = (r.warn_threshold != new_w) or (r.deny_threshold != new_d) or (r.is_enabled != item.is_enabled)
        if changed and r.operator != "date":
            log.write("Изменение правила", f"{r.code}: ограничение {r.warn_threshold} → {new_w}, запрет {r.deny_threshold} → {new_d}, "
                      f"{'включено' if item.is_enabled else 'отключено'}", user_id=coach.id)
            r.warn_threshold, r.deny_threshold = new_w, new_d
        if changed and r.operator == "date":
            log.write("Изменение правила", f"{r.code}: {'включено' if item.is_enabled else 'отключено'}", user_id=coach.id)
        r.is_enabled, r.updated_by, r.updated_at = item.is_enabled, coach.id, datetime.now().astimezone()
    db.commit()
    return [rule_out(r) for r in repo.all()]
