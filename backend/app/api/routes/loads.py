"""Нагрузка после тренировки (вводит спортсмен)."""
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



@router.post("/loads", tags=["loads"])
def add_load(data: LoadIn, athlete=Depends(current_athlete), db: Session = Depends(get_db)):
    load = AdmissionService(db).add_load(athlete, data.train_date, data.rpe, data.duration_min)
    return {"id": load.id, "load_value": load.load_value}


@router.get("/loads", tags=["loads"])
def list_loads(athlete=Depends(current_athlete), db: Session = Depends(get_db)):
    return [{"train_date": l.train_date.isoformat(), "rpe": l.rpe, "duration_min": l.duration_min, "load_value": l.load_value}
            for l in LoadRepository(db).for_athlete(athlete.id, 30)]
