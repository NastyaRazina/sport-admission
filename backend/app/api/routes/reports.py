"""Модуль экспорта отчетов о допусках в CSV и PDF."""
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



@router.get("/reports", tags=["reports"])
def report(date_from: date, date_to: date, group: str | None = None, athlete_id: int | None = None,
           coach=Depends(require_coach), db: Session = Depends(get_db)):
    return ReportService(db).build_report(coach.id, date_from, date_to, group, athlete_id)


@router.get("/reports/export", tags=["reports"])
def export_report(date_from: date, date_to: date, format: str = Query("csv"), group: str | None = None,
                  athlete_id: int | None = None, coach=Depends(require_coach), db: Session = Depends(get_db)):
    if format not in ("csv", "pdf"):
        raise ValidationFailed("Недопустимый формат отчета.", "format")
    svc = ReportService(db)
    data = svc.build_report(coach.id, date_from, date_to, group, athlete_id)
    name = f"report_{date_from.isoformat()}_{date_to.isoformat()}.{format}"
    body, mime = (svc.to_csv(data), "text/csv; charset=utf-8") if format == "csv" else (svc.to_pdf(data), "application/pdf")
    EventLogRepository(db).write("Экспорт отчета", f"{name}", user_id=coach.id)
    db.commit()
    return Response(body, media_type=mime, headers={"Content-Disposition": f'attachment; filename="{name}"'})
