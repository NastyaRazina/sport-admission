"""Репозитории: доступ к таблицам базы данных."""
from __future__ import annotations
from datetime import date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.critical_log import write_critical
from app.models import (AdmissionRule, AdmissionSession, Athlete, EventLog, ProtocolExercise, ReadinessQuestionnaire,
                        TrainingLoad, User, WarmupProtocol)


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, user_id: int) -> User | None:
        return self.db.get(User, user_id)

    def by_login(self, login: str) -> User | None:
        return self.db.scalar(select(User).where(User.login == login))

    def create(self, login: str, password_hash: str, full_name: str, role: str) -> User:
        user = User(login=login, password_hash=password_hash, full_name=full_name, role=role)
        self.db.add(user)
        self.db.flush()
        return user


class AthleteRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, athlete_id: int) -> Athlete | None:
        return self.db.get(Athlete, athlete_id)

    def by_user(self, user_id: int) -> Athlete | None:
        return self.db.scalar(select(Athlete).where(Athlete.user_id == user_id))

    def list(self, coach_id: int, group: str | None = None, search: str | None = None) -> list[Athlete]:
        q = select(Athlete).join(User, Athlete.user_id == User.id).where(Athlete.coach_id == coach_id)
        if group:
            q = q.where(Athlete.group_name == group)
        if search:
            q = q.where(User.full_name.ilike(f"%{search}%"))
        return list(self.db.scalars(q.order_by(User.full_name)))

    def groups(self, coach_id: int) -> list[str]:
        return list(self.db.scalars(select(Athlete.group_name).where(Athlete.coach_id == coach_id).distinct().order_by(Athlete.group_name)))

    def save(self, athlete: Athlete) -> Athlete:
        self.db.add(athlete)
        self.db.flush()
        return athlete


class SessionRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, session_id: int) -> AdmissionSession | None:
        return self.db.get(AdmissionSession, session_id)

    def unfinished_today(self, athlete_id: int, today: date) -> AdmissionSession | None:
        start = datetime.combine(today, datetime.min.time()).astimezone()
        return self.db.scalar(select(AdmissionSession).where(
            AdmissionSession.athlete_id == athlete_id, AdmissionSession.status.in_(("questionnaire", "warmup")),
            AdmissionSession.started_at >= start).order_by(AdmissionSession.id.desc()))

    def hr_history(self, athlete_id: int, before_session: int, limit: int = 7) -> list[int]:
        """ЧСС покоя из предыдущих анкет спортсмена (не более limit последних)."""
        rows = self.db.scalars(select(ReadinessQuestionnaire.resting_hr)
                               .join(AdmissionSession, AdmissionSession.id == ReadinessQuestionnaire.session_id)
                               .where(AdmissionSession.athlete_id == athlete_id, AdmissionSession.id != before_session)
                               .order_by(ReadinessQuestionnaire.created_at.desc()).limit(limit))
        return list(rows)

    def journal(self, athlete_ids: list[int], date_from: date, date_to: date) -> list[AdmissionSession]:
        start = datetime.combine(date_from, datetime.min.time()).astimezone()
        end = datetime.combine(date_to + timedelta(days=1), datetime.min.time()).astimezone()
        return list(self.db.scalars(select(AdmissionSession).where(
            AdmissionSession.athlete_id.in_(athlete_ids), AdmissionSession.started_at >= start,
            AdmissionSession.started_at < end).order_by(AdmissionSession.started_at.desc())))

    def save(self, session: AdmissionSession) -> AdmissionSession:
        self.db.add(session)
        self.db.flush()
        return session


class ProtocolRepository:
    def __init__(self, db: Session):
        self.db = db

    def list(self) -> list[WarmupProtocol]:
        order = {"standard": 0, "short": 1, "rehab": 2}
        return sorted(self.db.scalars(select(WarmupProtocol)), key=lambda p: order.get(p.mode, 9))

    def by_mode(self, mode: str) -> WarmupProtocol | None:
        return self.db.scalar(select(WarmupProtocol).where(WarmupProtocol.mode == mode))

    def exercise(self, exercise_id: int) -> ProtocolExercise | None:
        return self.db.get(ProtocolExercise, exercise_id)

    def save(self, protocol: WarmupProtocol) -> WarmupProtocol:
        self.db.add(protocol)
        self.db.flush()
        return protocol


class RuleRepository:
    def __init__(self, db: Session):
        self.db = db

    def all(self) -> list[AdmissionRule]:
        return list(self.db.scalars(select(AdmissionRule).order_by(AdmissionRule.code)))

    def enabled(self) -> list[AdmissionRule]:
        return [r for r in self.all() if r.is_enabled]

    def get(self, code: str) -> AdmissionRule | None:
        return self.db.get(AdmissionRule, code)


class LoadRepository:
    def __init__(self, db: Session):
        self.db = db

    def add(self, load: TrainingLoad) -> TrainingLoad:
        self.db.add(load)
        self.db.flush()
        return load

    def for_athlete(self, athlete_id: int, limit: int = 60) -> list[TrainingLoad]:
        return list(self.db.scalars(select(TrainingLoad).where(TrainingLoad.athlete_id == athlete_id)
                                    .order_by(TrainingLoad.train_date.desc()).limit(limit)))

    def sums(self, athlete_id: int, today: date) -> tuple[int, int, int]:
        """Сумма нагрузок за 7 и 28 предыдущих дней и длина истории в днях."""
        def total(days: int) -> int:
            return int(self.db.scalar(select(func.coalesce(func.sum(TrainingLoad.load_value), 0)).where(
                TrainingLoad.athlete_id == athlete_id, TrainingLoad.train_date >= today - timedelta(days=days),
                TrainingLoad.train_date < today)))
        first = self.db.scalar(select(func.min(TrainingLoad.train_date)).where(TrainingLoad.athlete_id == athlete_id))
        history_days = (today - first).days if first else 0
        return total(7), total(28), history_days


class EventLogRepository:
    def __init__(self, db: Session):
        self.db = db

    def write(self, event_type: str, message: str, level: str = "info", user_id: int | None = None) -> None:
        self.db.add(EventLog(event_type=event_type, message=message, level=level, user_id=user_id))
        if level in ("warning", "error"):
            write_critical(level, event_type, message)

    def list(self, date_from: date, date_to: date, level: str | None = None, event_type: str | None = None) -> list[EventLog]:
        start = datetime.combine(date_from, datetime.min.time()).astimezone()
        end = datetime.combine(date_to + timedelta(days=1), datetime.min.time()).astimezone()
        q = select(EventLog).where(EventLog.created_at >= start, EventLog.created_at < end)
        if level:
            q = q.where(EventLog.level == level)
        if event_type:
            q = q.where(EventLog.event_type == event_type)
        return list(self.db.scalars(q.order_by(EventLog.created_at.desc()).limit(500)))

    def types(self) -> list[str]:
        return list(self.db.scalars(select(EventLog.event_type).distinct().order_by(EventLog.event_type)))
