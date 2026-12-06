"""Механизм логического вывода решения о допуске и модуль объяснения решения."""
from dataclasses import dataclass, field
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from app.models import AdmissionRule

DECISION_LABELS = {0: "Допущен", 1: "Допущен с ограничением", 2: "Не допущен"}
MODE_LABELS = {"standard": "Стандартная", "short": "Сокращенная", "rehab": "Реабилитационная"}
LEVEL = {"ok": 0, "nodata": 0, "warn": 1, "deny": 2}


@dataclass
class Metrics:
    medical_valid_until: date
    today: date
    temperature: float
    illness: bool
    pain_level: int
    hooper_index: int
    readiness_index: float
    hr_delta: float | None
    acwr: float | None
    warmup_completion: float | None = None


@dataclass
class RuleResult:
    rule_code: str
    actual_value: str | None
    outcome: str  # ok | warn | deny | nodata
    message: str


@dataclass
class Decision:
    level: int
    reasons: list[RuleResult] = field(default_factory=list)

    @property
    def label(self) -> str:
        return DECISION_LABELS[self.level]


def fmt(x: float | None, digits: int = 1) -> str:
    if x is None:
        return "—"
    q = Decimal(1).scaleb(-digits)
    return str(Decimal(str(x)).quantize(q, rounding=ROUND_HALF_UP)).replace(".", ",")


def _cmp(op: str, x: float, t: Decimal | None) -> bool:
    if t is None:
        return False
    t = float(t)
    return {">=": x >= t, ">": x > t, "<": x < t}[op]


class DecisionEngine:
    """Применяет включенные правила к показателям; итог — наиболее строгий результат D = max(d_k)."""

    def __init__(self, rules: list[AdmissionRule]):
        self.rules = [r for r in rules if r.is_enabled]

    def evaluate(self, m: Metrics, with_warmup: bool) -> Decision:
        reasons: list[RuleResult] = []
        for rule in self.rules:
            if rule.code == "П7" and not with_warmup:
                continue
            reasons.append(self._apply(rule, m))
        level = max((LEVEL[r.outcome] for r in reasons), default=0)
        return Decision(level=level, reasons=reasons)

    def _apply(self, rule: AdmissionRule, m: Metrics) -> RuleResult:
        code = rule.code
        if code == "П1":
            ok = m.medical_valid_until >= m.today
            value = m.medical_valid_until.strftime("до %d.%m.%Y")
            return RuleResult(code, value, "ok" if ok else "deny",
                              "Медицинский допуск действует" if ok else f"Медицинский допуск истек {m.medical_valid_until:%d.%m.%Y}")
        if code == "П2":
            deny = m.illness or _cmp(rule.operator, m.temperature, rule.deny_threshold)
            value = f"{fmt(m.temperature)} °C" + (", есть симптомы" if m.illness else "")
            return RuleResult(code, value, "deny" if deny else "ok",
                              "Признаки заболевания" if deny else "Признаков заболевания нет")
        x, value_text, title = {
            "П3": (m.pain_level, str(m.pain_level), "Боль"),
            "П4": (m.hooper_index, str(m.hooper_index), "Индекс Хупера HI"),
            "П5": (m.hr_delta, (f"+{fmt(m.hr_delta)}" if (m.hr_delta or 0) > 0 else fmt(m.hr_delta)) + " уд/мин", "Отклонение ЧСС покоя"),
            "П6": (m.acwr, fmt(m.acwr, 2), "ACWR"),
            "П7": (m.warmup_completion, f"{fmt(m.warmup_completion)} %", "Выполнение разминки K"),
        }[code]
        if x is None:
            return RuleResult(code, None, "nodata", f"{title}: недостаточно данных")
        if _cmp(rule.operator, float(x), rule.deny_threshold):
            return RuleResult(code, value_text, "deny", f"{title} = {value_text} (порог запрета {self._t(rule.deny_threshold)})")
        if _cmp(rule.operator, float(x), rule.warn_threshold):
            return RuleResult(code, value_text, "warn", f"{title} = {value_text} (порог ограничения {self._t(rule.warn_threshold)})")
        return RuleResult(code, value_text, "ok", f"{title} в норме")

    @staticmethod
    def _t(v: Decimal | None) -> str:
        if v is None:
            return "—"
        v = float(v)
        return fmt(v, 0) if v == int(v) else fmt(v, 2)

    @staticmethod
    def recommend_mode(decision: Decision) -> str:
        """Рекомендуемый режим разминки по предварительному решению."""
        if decision.level == 0:
            return "standard"
        if any(r.rule_code == "П3" and r.outcome == "warn" for r in decision.reasons):
            return "rehab"
        return "short"

    @staticmethod
    def explain(decision: Decision) -> str:
        """Основная причина решения для журнала допусков."""
        worst = [r for r in decision.reasons if LEVEL[r.outcome] == decision.level and r.outcome in ("warn", "deny")]
        return f"{worst[0].rule_code}: {worst[0].message}" if worst else "—"
