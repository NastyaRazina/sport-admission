"""Сценарий сеанса допуска: анкета, разминка, решение, ручное изменение решения."""
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.errors import Forbidden, NotFound, ValidationFailed
from app.models import (AdmissionSession, Athlete, DecisionOverride, DecisionReason, ExerciseResult,
                        ReadinessQuestionnaire, TrainingLoad)
from app.repositories import (AthleteRepository, EventLogRepository, LoadRepository, ProtocolRepository,
                              RuleRepository, SessionRepository)
from app.services import readiness
from app.services.decision_engine import DECISION_LABELS, Decision, DecisionEngine, Metrics

SCORE_FIELDS = {"sleep_quality": "качества сна", "fatigue": "усталости", "stress": "стресса", "soreness": "мышечной болезненности"}


def validate_questionnaire(q: dict) -> None:
    """Контроль допустимых значений анкеты (повторяет проверку клиентской части)."""
    for f, title in SCORE_FIELDS.items():
        v = q.get(f)
        if v is None:
            raise ValidationFailed(f"Укажите оценку {title}.", f)
        if not isinstance(v, int) or not 1 <= v <= 7:
            raise ValidationFailed(f"Оценка {title} должна быть от 1 до 7.", f)
    hr = q.get("resting_hr")
    if not isinstance(hr, int) or not 30 <= hr <= 120:
        raise ValidationFailed("ЧСС покоя должна быть от 30 до 120 уд/мин.", "resting_hr")
    t = q.get("temperature")
    if not isinstance(t, (int, float)) or not 34.0 <= t <= 42.0:
        raise ValidationFailed("Температура должна быть от 34,0 до 42,0 °C.", "temperature")
    p = q.get("pain_level")
    if not isinstance(p, int) or not 0 <= p <= 10:
        raise ValidationFailed("Уровень боли должен быть от 0 до 10.", "pain_level")
    if len(q.get("pain_location") or "") > 100:
        raise ValidationFailed("Локализация боли – не более 100 символов.", "pain_location")


class AdmissionService:
    def __init__(self, db: Session):
        self.db = db
        self.sessions = SessionRepository(db)
        self.athletes = AthleteRepository(db)
        self.protocols = ProtocolRepository(db)
        self.rules = RuleRepository(db)
        self.loads = LoadRepository(db)
        self.log = EventLogRepository(db)

    # ----- сеанс -----
    def start_session(self, athlete: Athlete, now: datetime | None = None) -> AdmissionSession:
        now = now or datetime.now().astimezone()
        current = self.sessions.unfinished_today(athlete.id, now.date())
        if current:
            return current
        s = self.sessions.save(AdmissionSession(athlete_id=athlete.id, status="questionnaire", started_at=now))
        self.db.commit()
        return s

    def get_owned(self, session_id: int, user) -> AdmissionSession:
        s = self.sessions.get(session_id)
        if not s:
            raise NotFound("Сеанс допуска не найден.")
        if user.role == "athlete" and s.athlete.user_id != user.id:
            raise Forbidden("Недостаточно прав.")
        if user.role == "coach" and s.athlete.coach_id != user.id:
            raise Forbidden("Недостаточно прав.")
        return s

    def _metrics(self, s: AdmissionSession, q: ReadinessQuestionnaire, today: date) -> Metrics:
        hi = readiness.hooper_index(q.sleep_quality, q.fatigue, q.stress, q.soreness)
        sum7, sum28, days = self.loads.sums(s.athlete_id, today)
        return Metrics(
            medical_valid_until=s.athlete.medical_valid_until, today=today, temperature=float(q.temperature),
            illness=q.illness_signs, pain_level=q.pain_level, hooper_index=hi,
            readiness_index=readiness.readiness_index(hi),
            hr_delta=readiness.hr_delta(q.resting_hr, self.sessions.hr_history(s.athlete_id, s.id)),
            acwr=readiness.acwr(sum7, sum28, days),
            warmup_completion=float(s.warmup_completion) if s.warmup_completion is not None else None)

    def _store_decision(self, s: AdmissionSession, d: Decision) -> None:
        s.reasons.clear()
        self.db.flush()
        for r in d.reasons:
            s.reasons.append(DecisionReason(rule_code=r.rule_code, actual_value=r.actual_value, outcome=r.outcome, message=r.message))
        s.auto_decision = d.level
        s.final_decision = d.level

    def submit_questionnaire(self, s: AdmissionSession, data: dict, now: datetime | None = None) -> Decision:
        now = now or datetime.now().astimezone()
        if s.status != "questionnaire":
            raise ValidationFailed("Анкета для этого сеанса уже отправлена.")
        validate_questionnaire(data)
        q = ReadinessQuestionnaire(session_id=s.id, sleep_quality=data["sleep_quality"], fatigue=data["fatigue"],
                                   stress=data["stress"], soreness=data["soreness"], resting_hr=data["resting_hr"],
                                   temperature=Decimal(str(round(float(data["temperature"]), 1))), pain_level=data["pain_level"],
                                   pain_location=(data.get("pain_location") or None), illness_signs=bool(data.get("illness_signs")),
                                   created_at=now)
        s.questionnaire = q
        self.db.flush()
        m = self._metrics(s, q, now.date())
        d = DecisionEngine(self.rules.all()).evaluate(m, with_warmup=False)
        s.hooper_index, s.readiness_index = m.hooper_index, Decimal(str(m.readiness_index))
        s.hr_delta = Decimal(str(m.hr_delta)) if m.hr_delta is not None else None
        s.acwr = Decimal(str(m.acwr)) if m.acwr is not None else None
        self._store_decision(s, d)
        if d.level == 2:
            s.status, s.finished_at = "finished", now
        else:
            s.status = "warmup"
        self.log.write("Анкета заполнена", f"Сеанс {s.id}: HI = {m.hooper_index}, R = {str(m.readiness_index).replace('.', ',')} %, "
                       f"предварительно «{d.label}»", user_id=s.athlete.user_id)
        if d.level == 2:
            self.log.write("Решение о допуске", f"Сеанс {s.id}: «{d.label}»" + (f" ({DecisionEngine.explain(d)})" if d.level else ""), user_id=s.athlete.user_id)
        self.db.commit()
        return d

    def preliminary(self, s: AdmissionSession) -> Decision:
        return Decision(level=s.auto_decision or 0, reasons=[])

    def recommended_mode(self, s: AdmissionSession) -> str:
        from app.services.decision_engine import RuleResult
        d = Decision(level=s.auto_decision or 0,
                     reasons=[RuleResult(r.rule_code, r.actual_value, r.outcome, r.message) for r in s.reasons])
        return DecisionEngine.recommend_mode(d)

    def select_mode(self, s: AdmissionSession, mode: str) -> AdmissionSession:
        if s.status != "warmup":
            raise ValidationFailed("Режим разминки выбирается после отправки анкеты.")
        if mode == "standard" and (s.auto_decision or 0) >= 1:
            raise ValidationFailed("При допуске с ограничением режим «Стандартная» недоступен.", "mode")
        protocol = self.protocols.by_mode(mode)
        if not protocol or not protocol.is_active:
            raise ValidationFailed("Протокол разминки не найден.", "mode")
        if s.protocol_id != protocol.id:
            s.results.clear()
            s.protocol_id = protocol.id
            s.protocol = protocol
        self.db.commit()
        return s

    def save_exercise_result(self, s: AdmissionSession, exercise_id: int, fact_value: int, now: datetime | None = None) -> None:
        if s.status != "warmup" or not s.protocol_id:
            raise ValidationFailed("Сначала выберите режим разминки.")
        ex = self.protocols.exercise(exercise_id)
        if not ex or ex.protocol_id != s.protocol_id:
            raise ValidationFailed("Упражнение не входит в выбранный протокол.")
        if fact_value < 0 or fact_value > ex.target_value * 3:
            raise ValidationFailed("Недопустимый объем выполнения упражнения.", "fact_value")
        existing = next((r for r in s.results if r.exercise_id == exercise_id), None)
        if existing:
            existing.fact_value = fact_value
            existing.completed_at = now or datetime.now().astimezone()
        else:
            s.results.append(ExerciseResult(exercise_id=exercise_id, fact_value=fact_value, completed_at=now or datetime.now().astimezone()))
        self.db.commit()

    def completion(self, s: AdmissionSession) -> float:
        facts = {r.exercise_id: r.fact_value for r in s.results}
        req = [(facts.get(e.id, 0), e.target_value) for e in (s.protocol.exercises if s.protocol else []) if e.is_required]
        return readiness.warmup_completion(req)

    def complete_warmup(self, s: AdmissionSession, now: datetime | None = None) -> Decision:
        now = now or datetime.now().astimezone()
        if s.status != "warmup" or not s.protocol_id:
            raise ValidationFailed("Сначала выберите режим разминки.")
        s.warmup_completion = Decimal(str(self.completion(s)))
        m = self._metrics(s, s.questionnaire, now.date())
        m.hr_delta = float(s.hr_delta) if s.hr_delta is not None else None
        m.acwr = float(s.acwr) if s.acwr is not None else None
        d = DecisionEngine(self.rules.all()).evaluate(m, with_warmup=True)
        self._store_decision(s, d)
        s.status, s.finished_at = "finished", now
        self.log.write("Решение о допуске", f"Сеанс {s.id}: «{d.label}»" + (f" ({DecisionEngine.explain(d)})" if d.level else ""), user_id=s.athlete.user_id)
        self.db.commit()
        return d

    def abort(self, s: AdmissionSession) -> None:
        if s.status in ("questionnaire", "warmup"):
            s.status, s.finished_at = "aborted", datetime.now().astimezone()
            self.db.commit()

    # ----- тренер -----
    def override_decision(self, s: AdmissionSession, coach_id: int, new_decision: int, comment: str) -> None:
        if s.status != "finished" or s.final_decision is None:
            raise ValidationFailed("Изменить можно только вынесенное решение.")
        if new_decision not in (0, 1, 2):
            raise ValidationFailed("Недопустимое решение.", "new_decision")
        if len((comment or "").strip()) < 10:
            raise ValidationFailed("Комментарий должен содержать не менее 10 символов.", "comment")
        s.overrides.append(DecisionOverride(coach_id=coach_id, old_decision=s.final_decision,
                                            new_decision=new_decision, comment=comment.strip()))
        self.log.write("Изменение решения", f"Сеанс {s.id}: «{DECISION_LABELS[s.final_decision]}» → «{DECISION_LABELS[new_decision]}», "
                       f"{s.athlete.user.full_name}", user_id=coach_id)
        s.final_decision = new_decision
        self.db.commit()

    # ----- нагрузка -----
    def add_load(self, athlete: Athlete, train_date: date, rpe: int, duration_min: int) -> TrainingLoad:
        if not isinstance(rpe, int) or not 0 <= rpe <= 10:
            raise ValidationFailed("Оценка RPE должна быть от 0 до 10.", "rpe")
        if not isinstance(duration_min, int) or not 1 <= duration_min <= 300:
            raise ValidationFailed("Длительность тренировки должна быть от 1 до 300 мин.", "duration_min")
        if train_date > date.today():
            raise ValidationFailed("Нельзя внести нагрузку за будущую дату.", "train_date")
        load = self.loads.add(TrainingLoad(athlete_id=athlete.id, train_date=train_date, rpe=rpe, duration_min=duration_min,
                                           load_value=readiness.training_load(rpe, duration_min)))
        self.db.commit()
        return load
