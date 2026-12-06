"""Модуль расчета показателей готовности (формулы (1)–(6) РПЗ). Не обращается к базе данных."""


def hooper_index(sleep: int, fatigue: int, stress: int, soreness: int) -> int:
    """(1) HI = S + F + St + DMS."""
    return sleep + fatigue + stress + soreness


def readiness_index(hi: int) -> float:
    """(2) R = (28 − HI) / 24 · 100 %."""
    return round((28 - hi) / 24 * 100, 1)


def hr_delta(hr: int, history: list[int]) -> float | None:
    """(3) Отклонение ЧСС покоя от среднего за n ≤ 7 предыдущих анкет; нужно не менее 3 значений."""
    if len(history) < 3:
        return None
    last = history[:7]
    return round(hr - sum(last) / len(last), 1)


def training_load(rpe: int, duration_min: int) -> int:
    """(4) L = RPE · t."""
    return rpe * duration_min


def acwr(sum7: int, sum28: int, history_days: int) -> float | None:
    """(5) ACWR = ΣL7 / (ΣL28 / 4); история нагрузок должна охватывать не менее 28 дней."""
    if history_days < 28 or sum28 <= 0:
        return None
    return round(sum7 / (sum28 / 4), 2)


def warmup_completion(results: list[tuple[int, int]]) -> float:
    """(6) K = 1/m · Σ min(f_j / g_j, 1) · 100 % по обязательным упражнениям; results — пары (факт, цель)."""
    if not results:
        return 100.0
    return round(sum(min(f / g, 1) for f, g in results) / len(results) * 100, 1)
