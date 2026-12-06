"""Сеансы допуска (анкета, разминка, решение) и журнал допусков."""
from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import current_athlete, get_current_user, require_coach
from app.core.db import get_db
from app.core.errors import AppError
from app.repositories import AthleteRepository, SessionRepository
from app.schemas import ExerciseResultIn, ModeIn, OverrideIn, QuestionnaireIn
from app.services.admission_service import AdmissionService
from app.services.decision_engine import DECISION_LABELS, MODE_LABELS, DecisionEngine, Decision, RuleResult

router = APIRouter(prefix="/sessions", tags=["sessions"])


def num(v):
    return None if v is None else float(v)


def session_out(s, svc: AdmissionService) -> dict:
    q = s.questionnaire
    d = Decision(level=s.final_decision or 0, reasons=[RuleResult(r.rule_code, r.actual_value, r.outcome, r.message) for r in s.reasons])
    facts = {r.exercise_id: r.fact_value for r in s.results}
    out = {
        "id": s.id, "status": s.status, "athlete_id": s.athlete_id, "athlete_name": s.athlete.user.full_name,
        "group_name": s.athlete.group_name, "medical_valid_until": s.athlete.medical_valid_until.isoformat(),
        "started_at": s.started_at.isoformat(), "finished_at": s.finished_at.isoformat() if s.finished_at else None,
        "hooper_index": s.hooper_index, "readiness_index": num(s.readiness_index), "hr_delta": num(s.hr_delta),
        "acwr": num(s.acwr), "warmup_completion": num(s.warmup_completion),
        "auto_decision": s.auto_decision, "final_decision": s.final_decision,
        "decision_label": DECISION_LABELS.get(s.final_decision) if s.final_decision is not None else None,
        "overridden": bool(s.overrides), "main_reason": DecisionEngine.explain(Decision(level=s.auto_decision or 0, reasons=d.reasons)) if s.reasons else "—",
        "reasons": [{"rule_code": r.rule_code, "actual_value": r.actual_value, "outcome": r.outcome, "message": r.message} for r in s.reasons],
        "overrides": [{"old_decision": o.old_decision, "new_decision": o.new_decision, "comment": o.comment,
                       "created_at": o.created_at.isoformat()} for o in s.overrides],
        "questionnaire": None, "protocol": None, "recommended_mode": None, "completion": None,
    }
    if q:
        out["questionnaire"] = {"sleep_quality": q.sleep_quality, "fatigue": q.fatigue, "stress": q.stress, "soreness": q.soreness,
                                "resting_hr": q.resting_hr, "temperature": float(q.temperature), "pain_level": q.pain_level,
                                "pain_location": q.pain_location, "illness_signs": q.illness_signs}
    if s.status in ("warmup", "finished") and s.auto_decision is not None:
        out["recommended_mode"] = svc.recommended_mode(s)
    if s.protocol:
        out["protocol"] = {"mode": s.protocol.mode, "name": s.protocol.name, "mode_label": MODE_LABELS[s.protocol.mode],
                           "exercises": [{"id": e.id, "order_no": e.order_no, "name": e.name, "instruction": e.instruction,
                                          "target_value": e.target_value, "unit": e.unit, "is_required": e.is_required,
                                          "fact_value": facts.get(e.id)} for e in s.protocol.exercises]}
        out["completion"] = s.warmup_completion and float(s.warmup_completion) or svc.completion(s)
    return out


@router.get("/current")
def current(athlete=Depends(current_athlete), db: Session = Depends(get_db)):
    svc = AdmissionService(db)
    s = svc.sessions.unfinished_today(athlete.id, date.today())
    return {"session": session_out(s, svc) if s else None, "medical_valid_until": athlete.medical_valid_until.isoformat(),
            "hr_history": svc.sessions.hr_history(athlete.id, before_session=-1)}


@router.post("")
def start(athlete=Depends(current_athlete), db: Session = Depends(get_db)):
    svc = AdmissionService(db)
    return session_out(svc.start_session(athlete), svc)


@router.get("/{session_id}")
def get_session(session_id: int, user=Depends(get_current_user), db: Session = Depends(get_db)):
    svc = AdmissionService(db)
    return session_out(svc.get_owned(session_id, user), svc)


@router.post("/{session_id}/questionnaire")
def submit(session_id: int, data: QuestionnaireIn, user=Depends(get_current_user), db: Session = Depends(get_db)):
    svc = AdmissionService(db)
    s = svc.get_owned(session_id, user)
    svc.submit_questionnaire(s, data.model_dump())
    return session_out(s, svc)


@router.post("/{session_id}/mode")
def select_mode(session_id: int, data: ModeIn, user=Depends(get_current_user), db: Session = Depends(get_db)):
    svc = AdmissionService(db)
    s = svc.get_owned(session_id, user)
    svc.select_mode(s, data.mode)
    return session_out(s, svc)


@router.put("/{session_id}/exercises/{exercise_id}")
def save_result(session_id: int, exercise_id: int, data: ExerciseResultIn, user=Depends(get_current_user), db: Session = Depends(get_db)):
    svc = AdmissionService(db)
    s = svc.get_owned(session_id, user)
    svc.save_exercise_result(s, exercise_id, data.fact_value)
    return session_out(s, svc)


@router.post("/{session_id}/complete")
def complete(session_id: int, user=Depends(get_current_user), db: Session = Depends(get_db)):
    svc = AdmissionService(db)
    s = svc.get_owned(session_id, user)
    svc.complete_warmup(s)
    return session_out(s, svc)


@router.post("/{session_id}/abort")
def abort(session_id: int, user=Depends(get_current_user), db: Session = Depends(get_db)):
    svc = AdmissionService(db)
    s = svc.get_owned(session_id, user)
    svc.abort(s)
    return session_out(s, svc)


@router.post("/{session_id}/override")
def override(session_id: int, data: OverrideIn, coach=Depends(require_coach), db: Session = Depends(get_db)):
    svc = AdmissionService(db)
    s = svc.get_owned(session_id, coach)
    svc.override_decision(s, coach.id, data.new_decision, data.comment)
    return session_out(s, svc)


@router.get("")
def journal(date_from: date | None = Query(None), date_to: date | None = Query(None), group: str | None = None,
            user=Depends(get_current_user), db: Session = Depends(get_db)):
    """Журнал допусков: спортсмену – свои сеансы, тренеру – сеансы его спортсменов."""
    svc = AdmissionService(db)
    athletes = AthleteRepository(db)
    if user.role == "athlete":
        a = athletes.by_user(user.id)
        ids, roster = [a.id], [a]
        date_from = date_from or date(2000, 1, 1)
    else:
        roster = athletes.list(user.id, group)
        ids = [a.id for a in roster]
    date_from, date_to = date_from or date.today(), date_to or date.today()
    if date_from > date_to:
        raise AppError("Дата начала не может быть позже даты окончания.", status_code=422)
    items = [session_out(s, svc) for s in SessionRepository(db).journal(ids, date_from, date_to)]
    not_passed = [] if user.role == "athlete" else [
        {"athlete_id": a.id, "athlete_name": a.user.full_name} for a in roster
        if a.user.is_active and not any(i["athlete_id"] == a.id for i in items)]
    return {"items": items, "not_passed": not_passed, "groups": athletes.groups(user.id) if user.role == "coach" else []}
