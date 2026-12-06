"""ORM-модели таблиц базы данных (соответствуют ER-диаграмме)."""
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (BigInteger, Boolean, CheckConstraint, Date, DateTime, ForeignKey, Integer, Numeric,
                        SmallInteger, String, Text, UniqueConstraint, func)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base

# ---------- Пользователи ----------


class User(Base):
    __tablename__ = "users"
    __table_args__ = (CheckConstraint("role in ('athlete', 'coach')", name="ck_users_role"),
                      CheckConstraint("failed_attempts >= 0", name="ck_users_failed"))
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    login: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    failed_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class Athlete(Base):
    __tablename__ = "athletes"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    coach_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    birth_date: Mapped[date] = mapped_column(Date, nullable=False)
    sport: Mapped[str] = mapped_column(String(100), nullable=False)
    group_name: Mapped[str] = mapped_column(String(50), nullable=False)
    medical_valid_until: Mapped[date] = mapped_column(Date, nullable=False)
    user: Mapped[User] = relationship(foreign_keys=[user_id], lazy="joined")

# ---------- Настройки ----------


class WarmupProtocol(Base):
    __tablename__ = "warmup_protocols"
    __table_args__ = (CheckConstraint("mode in ('standard', 'short', 'rehab')", name="ck_protocol_mode"),)
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    mode: Mapped[str] = mapped_column(String(16), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    exercises: Mapped[list["ProtocolExercise"]] = relationship(order_by="ProtocolExercise.order_no", cascade="all, delete-orphan", lazy="selectin")


class ProtocolExercise(Base):
    __tablename__ = "protocol_exercises"
    __table_args__ = (UniqueConstraint("protocol_id", "order_no", name="uq_exercise_order"),
                      CheckConstraint("target_value > 0", name="ck_exercise_target"),
                      CheckConstraint("unit in ('reps', 'sec')", name="ck_exercise_unit"))
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    protocol_id: Mapped[int] = mapped_column(ForeignKey("warmup_protocols.id", ondelete="CASCADE"), nullable=False)
    order_no: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    instruction: Mapped[str] = mapped_column(Text, nullable=False)
    target_value: Mapped[int] = mapped_column(Integer, nullable=False)
    unit: Mapped[str] = mapped_column(String(8), nullable=False)
    is_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")


class AdmissionRule(Base):
    __tablename__ = "admission_rules"
    __table_args__ = (CheckConstraint("operator in ('>=', '>', '<', 'date')", name="ck_rule_operator"),)
    code: Mapped[str] = mapped_column(String(4), primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    operator: Mapped[str] = mapped_column(String(4), nullable=False)
    warn_threshold: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    deny_threshold: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    is_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    updated_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

# ---------- Сеансы допуска ----------


class AdmissionSession(Base):
    __tablename__ = "admission_sessions"
    __table_args__ = (
        CheckConstraint("status in ('questionnaire', 'warmup', 'finished', 'aborted')", name="ck_session_status"),
        CheckConstraint("hooper_index between 4 and 28", name="ck_session_hi"),
        CheckConstraint("auto_decision between 0 and 2", name="ck_session_auto"),
        CheckConstraint("final_decision between 0 and 2", name="ck_session_final"),
    )
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    athlete_id: Mapped[int] = mapped_column(ForeignKey("athletes.id", ondelete="RESTRICT"), nullable=False)
    protocol_id: Mapped[int | None] = mapped_column(ForeignKey("warmup_protocols.id", ondelete="SET NULL"))
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="questionnaire")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    hooper_index: Mapped[int | None] = mapped_column(SmallInteger)
    readiness_index: Mapped[Decimal | None] = mapped_column(Numeric(5, 1))
    hr_delta: Mapped[Decimal | None] = mapped_column(Numeric(5, 1))
    acwr: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    warmup_completion: Mapped[Decimal | None] = mapped_column(Numeric(5, 1))
    auto_decision: Mapped[int | None] = mapped_column(SmallInteger)
    final_decision: Mapped[int | None] = mapped_column(SmallInteger)
    athlete: Mapped[Athlete] = relationship(lazy="joined")
    questionnaire: Mapped["ReadinessQuestionnaire | None"] = relationship(uselist=False, cascade="all, delete-orphan", lazy="selectin")
    results: Mapped[list["ExerciseResult"]] = relationship(cascade="all, delete-orphan", lazy="selectin")
    reasons: Mapped[list["DecisionReason"]] = relationship(cascade="all, delete-orphan", lazy="selectin", order_by="DecisionReason.rule_code")
    overrides: Mapped[list["DecisionOverride"]] = relationship(cascade="all, delete-orphan", lazy="selectin", order_by="DecisionOverride.created_at")
    protocol: Mapped[WarmupProtocol | None] = relationship(lazy="selectin")


class ReadinessQuestionnaire(Base):
    __tablename__ = "readiness_questionnaires"
    __table_args__ = (
        CheckConstraint("sleep_quality between 1 and 7 and fatigue between 1 and 7 and stress between 1 and 7 and soreness between 1 and 7", name="ck_q_scores"),
        CheckConstraint("resting_hr between 30 and 120", name="ck_q_hr"),
        CheckConstraint("temperature between 34.0 and 42.0", name="ck_q_temp"),
        CheckConstraint("pain_level between 0 and 10", name="ck_q_pain"),
    )
    session_id: Mapped[int] = mapped_column(ForeignKey("admission_sessions.id", ondelete="CASCADE"), primary_key=True)
    sleep_quality: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    fatigue: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    stress: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    soreness: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    resting_hr: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    temperature: Mapped[Decimal] = mapped_column(Numeric(3, 1), nullable=False)
    pain_level: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    pain_location: Mapped[str | None] = mapped_column(String(100))
    illness_signs: Mapped[bool] = mapped_column(Boolean, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class ExerciseResult(Base):
    __tablename__ = "exercise_results"
    __table_args__ = (CheckConstraint("fact_value >= 0", name="ck_result_value"),)
    session_id: Mapped[int] = mapped_column(ForeignKey("admission_sessions.id", ondelete="CASCADE"), primary_key=True)
    exercise_id: Mapped[int] = mapped_column(ForeignKey("protocol_exercises.id", ondelete="RESTRICT"), primary_key=True)
    fact_value: Mapped[int] = mapped_column(Integer, nullable=False)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class DecisionReason(Base):
    __tablename__ = "decision_reasons"
    __table_args__ = (CheckConstraint("outcome in ('ok', 'warn', 'deny', 'nodata')", name="ck_reason_outcome"),)
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("admission_sessions.id", ondelete="CASCADE"), nullable=False)
    rule_code: Mapped[str] = mapped_column(ForeignKey("admission_rules.code", ondelete="RESTRICT"), nullable=False)
    actual_value: Mapped[str | None] = mapped_column(String(32))
    outcome: Mapped[str] = mapped_column(String(8), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)


class DecisionOverride(Base):
    __tablename__ = "decision_overrides"
    __table_args__ = (CheckConstraint("new_decision between 0 and 2", name="ck_override_new"),
                      CheckConstraint("char_length(comment) >= 10", name="ck_override_comment"))
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("admission_sessions.id", ondelete="CASCADE"), nullable=False)
    coach_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    old_decision: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    new_decision: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    comment: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

# ---------- История нагрузок и журнал ----------


class TrainingLoad(Base):
    __tablename__ = "training_loads"
    __table_args__ = (CheckConstraint("rpe between 0 and 10", name="ck_load_rpe"),
                      CheckConstraint("duration_min between 1 and 300", name="ck_load_duration"),
                      CheckConstraint("load_value >= 0", name="ck_load_value"))
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    athlete_id: Mapped[int] = mapped_column(ForeignKey("athletes.id", ondelete="CASCADE"), nullable=False)
    session_id: Mapped[int | None] = mapped_column(ForeignKey("admission_sessions.id", ondelete="SET NULL"))
    train_date: Mapped[date] = mapped_column(Date, nullable=False)
    rpe: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    duration_min: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    load_value: Mapped[int] = mapped_column(Integer, nullable=False)


class EventLog(Base):
    __tablename__ = "event_logs"
    __table_args__ = (CheckConstraint("level in ('info', 'warning', 'error')", name="ck_event_level"),)
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    event_type: Mapped[str] = mapped_column(String(40), nullable=False)
    level: Mapped[str] = mapped_column(String(8), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    user: Mapped[User | None] = relationship(lazy="joined")
