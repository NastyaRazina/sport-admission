"""Журнал событий для тренера."""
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



@router.get("/events", tags=["events"])
def events(date_from: date, date_to: date, level: str | None = None, event_type: str | None = None,
           coach=Depends(require_coach), db: Session = Depends(get_db)):
    check_period(date_from, date_to)
    repo = EventLogRepository(db)
    return {"items": [{"created_at": e.created_at.isoformat(), "user": e.user.full_name if e.user else None,
                       "event_type": e.event_type, "level": e.level, "message": e.message}
                      for e in repo.list(date_from, date_to, level or None, event_type or None)],
            "types": repo.types()}
