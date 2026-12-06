"""DTO (схемы Pydantic) запросов к REST API. Диапазоны проверяются в сервисах с сообщениями на русском языке."""
from datetime import date

from pydantic import BaseModel


class LoginIn(BaseModel):
    login: str
    password: str


class QuestionnaireIn(BaseModel):
    sleep_quality: int | None = None
    fatigue: int | None = None
    stress: int | None = None
    soreness: int | None = None
    resting_hr: int | None = None
    temperature: float | None = None
    pain_level: int | None = None
    pain_location: str | None = None
    illness_signs: bool = False


class ModeIn(BaseModel):
    mode: str


class ExerciseResultIn(BaseModel):
    fact_value: int


class OverrideIn(BaseModel):
    new_decision: int
    comment: str = ""


class LoadIn(BaseModel):
    train_date: date
    rpe: int | None = None
    duration_min: int | None = None


class AthleteIn(BaseModel):
    full_name: str
    login: str
    birth_date: date
    sport: str
    group_name: str
    medical_valid_until: date
    is_active: bool = True


class ExerciseIn(BaseModel):
    name: str
    instruction: str
    target_value: int
    unit: str
    is_required: bool = True


class ProtocolIn(BaseModel):
    name: str
    exercises: list[ExerciseIn]


class RuleIn(BaseModel):
    code: str
    warn_threshold: float | None = None
    deny_threshold: float | None = None
    is_enabled: bool = True
