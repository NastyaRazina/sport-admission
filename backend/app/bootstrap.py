"""Первичная настройка: протоколы и правила из config/protocols.json, первый тренер, демонстрационные данные."""
import json
import random
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from sqlalchemy import select

from app.core.config import settings
from app.core.db import SessionLocal
from app.core.security import hash_password
from app.models import AdmissionRule, Athlete, ProtocolExercise, TrainingLoad, User, WarmupProtocol
from app.repositories import EventLogRepository, ProtocolRepository, UserRepository
from app.services import readiness
from app.services.admission_service import AdmissionService


def load_settings(db) -> None:
    with open(settings.protocols_file, encoding="utf-8") as f:
        cfg = json.load(f)
    if not db.scalar(select(WarmupProtocol.id).limit(1)):
        for p in cfg["protocols"]:
            proto = WarmupProtocol(mode=p["mode"], name=p["name"], description=p.get("description"))
            proto.exercises = [ProtocolExercise(order_no=i, **e) for i, e in enumerate(p["exercises"], start=1)]
            db.add(proto)
    if not db.scalar(select(AdmissionRule.code).limit(1)):
        for r in cfg["rules"]:
            db.add(AdmissionRule(code=r["code"], name=r["name"], operator=r["operator"],
                                 warn_threshold=None if r["warn_threshold"] is None else Decimal(str(r["warn_threshold"])),
                                 deny_threshold=None if r["deny_threshold"] is None else Decimal(str(r["deny_threshold"]))))
    db.commit()


def create_first_coach(db) -> User:
    coach = db.scalar(select(User).where(User.role == "coach").order_by(User.id))
    if coach:
        return coach
    coach = UserRepository(db).create(settings.initial_coach_login, hash_password(settings.initial_coach_password),
                                      settings.initial_coach_name, "coach")
    EventLogRepository(db).write("Создание учетной записи", f"Первый тренер {coach.full_name}", user_id=coach.id)
    db.commit()
    return coach

# ---------------- демонстрационные данные ----------------


DEMO = [  # ФИО, логин, группа, вид спорта, сдвиг срока мед. допуска (дни), профиль сегодняшней анкеты
    ("Андреев Максим Олегович", "andreev.m", "Мужская сборная", "Волейбол", 200, "good"),
    ("Белова Ксения Игоревна", "belova.k", "Женская сборная", "Волейбол", 106, None),
    ("Воронцов Илья Сергеевич", "vorontsov.i", "Мужская сборная", "Волейбол", 74, "hooper17"),
    ("Григорьева Дарья Павловна", "grigorieva.d", "Женская сборная", "Волейбол", 150, "good"),
    ("Денисов Артём Павлович", "denisov.a", "Мужская сборная", "Волейбол", -2, "expired"),
    ("Егорова Полина Андреевна", "egorova.p", "Женская сборная", "Волейбол", 185, "new"),
    ("Жуков Тимофей Ильич", "zhukov.t", "Мужская сборная", "Волейбол", 19, "warmup72"),
    ("Захарова Алина Романовна", "zakharova.a", "Женская сборная", "Волейбол", 240, "override"),
    ("Ильин Роман Викторович", "ilin.r", "Мужская сборная", "Волейбол", 120, "absent"),
    ("Казаков Никита Олегович", "kazakov.n", "Мужская сборная", "Волейбол", 90, "pain4"),
    ("Лебедева Анна Сергеевна", "lebedeva.a", "Женская сборная", "Волейбол", 130, "fever"),
    ("Морозов Глеб Андреевич", "morozov.g", "Мужская сборная", "Волейбол", 210, "good"),
    ("Николаева Софья Ильинична", "nikolaeva.s", "Женская сборная", "Волейбол", 160, "good"),
    ("Козлова Вероника Денисовна", "kozlova.v", "Женская сборная", "Волейбол", 140, "blocked"),
]
DEMO_PASSWORD = "sport12345"


def _at(day: date, hh: int, mm: int) -> datetime:
    return datetime.combine(day, time(hh, mm)).astimezone()


def _pass(db, athlete, day: date, q: dict, rnd: random.Random, hh=16, mm=25, completion=1.0, mode=None):
    svc = AdmissionService(db)
    s = svc.start_session(athlete, _at(day, hh, mm))
    d = svc.submit_questionnaire(s, q, _at(day, hh, mm + 2))
    if d.level == 2:
        return s
    svc.select_mode(s, mode or svc.recommended_mode(s))
    exercises = [e for e in s.protocol.exercises]
    for i, e in enumerate(exercises):
        fact = e.target_value if i < len(exercises) - 2 else round(e.target_value * completion)
        svc.save_exercise_result(s, e.id, fact, _at(day, hh, mm + 4 + i))
    svc.complete_warmup(s, _at(day, hh, mm + 12 + rnd.randint(0, 4)))
    return s


def _q(rnd, hr, sleep=None, fatigue=None, stress=None, soreness=None, **kw) -> dict:
    q = {"sleep_quality": sleep or rnd.randint(2, 3), "fatigue": fatigue or rnd.randint(2, 4), "stress": stress or rnd.randint(1, 3),
         "soreness": soreness or rnd.randint(2, 4), "resting_hr": hr, "temperature": rnd.choice([36.4, 36.5, 36.6, 36.7]),
         "pain_level": 0, "pain_location": None, "illness_signs": False}
    q.update(kw)
    return q


def demo_data(db, coach: User) -> None:
    if db.scalar(select(Athlete.id).limit(1)):
        return
    rnd = random.Random(2026)
    today = date.today()
    users = UserRepository(db)
    pwd = hash_password(DEMO_PASSWORD)
    athletes = []
    for i, (name, login, group, sport, med, profile) in enumerate(DEMO):
        u = users.create(login, pwd, name, "athlete")
        u.is_active = profile != "blocked"
        a = Athlete(user_id=u.id, coach_id=coach.id, birth_date=date(2005 + i % 4, 1 + i % 12, 3 + i), sport=sport,
                    group_name=group, medical_valid_until=today + timedelta(days=med))
        if name.startswith("Белова"):
            a.medical_valid_until = date(today.year + (1 if today.month > 3 else 0), 3, 15)
        db.add(a)
        athletes.append((a, profile))
    db.commit()

    for a, profile in athletes:
        base_hr = rnd.randint(54, 62)
        days = 9 if profile == "new" else 56
        for back in range(days, 0, -1):
            day = today - timedelta(days=back)
            if back % 7 == 0:          # день отдыха
                continue
            if a.user.full_name.startswith("Белова"):
                load = 455 if back <= 7 else ([250, 240, 210][back % 3] if back <= 28 else 300)
                rpe = 7 if back <= 7 else 5
                dur = round(load / rpe)
                load = rpe * dur if back > 7 else 455
                if back <= 7:
                    rpe, dur = 7, 65
            else:
                rpe, dur = rnd.randint(5, 7), rnd.choice([70, 75, 80, 85, 90])
                load = rpe * dur
            hr = base_hr + rnd.randint(-2, 2)
            if a.user.full_name.startswith("Белова"):
                hr = [57, 58, 56, 57, 58, 56, 57, 59, 57, 58, 57][back % 11] if back > 7 else [56, 58, 57, 59, 57, 58, 57][back - 1]
            if profile == "new" and back > 2:
                db.add(TrainingLoad(athlete_id=a.id, train_date=day, rpe=rpe, duration_min=dur, load_value=rpe * dur))
                continue
            if profile in ("blocked",) and back < 20:
                continue
            roll = rnd.random()
            if a.user.full_name.startswith("Белова") or roll > 0.16:
                q = _q(rnd, hr)
            elif roll > 0.04:
                q = _q(rnd, hr + rnd.randint(2, 6), rnd.randint(3, 5), rnd.randint(4, 5), rnd.randint(3, 4), rnd.randint(4, 5))
            else:
                q = _q(rnd, hr + 7, 4, 4, 3, 3, temperature=37.6)
            s = _pass(db, a, day, q, rnd, hh=16, mm=rnd.randint(10, 40))
            db.add(TrainingLoad(athlete_id=a.id, session_id=s.id, train_date=day, rpe=rpe, duration_min=dur, load_value=rpe * dur))
            db.commit()
    # Белова: точные суммы нагрузок для примера РПЗ (ΣL7 = 2730, ΣL28 = 7000)
    belova = next(a for a, _ in athletes if a.user.full_name.startswith("Белова"))
    loads = list(db.scalars(select(TrainingLoad).where(TrainingLoad.athlete_id == belova.id)))
    window = [l for l in loads if today - timedelta(days=28) <= l.train_date <= today - timedelta(days=8)]
    plan = [250] * 7 + [240] * 7 + [210] * 4
    for l, v in zip(sorted(window, key=lambda x: x.train_date), plan):
        l.rpe, l.duration_min, l.load_value = 5, v // 5, v
    for l in loads:
        if today - timedelta(days=7) <= l.train_date < today:
            l.rpe, l.duration_min, l.load_value = 7, 65, 455
    db.commit()

    # ----- сегодняшние сеансы группы -----
    def hr_norm(a):
        from app.repositories import SessionRepository
        h = SessionRepository(db).hr_history(a.id, -1)
        return round(sum(h[:7]) / len(h[:7])) if h else 58

    svc = AdmissionService(db)
    for a, profile in athletes:
        if profile in (None, "absent", "blocked"):
            continue
        hr = hr_norm(a)
        t = (16, rnd.randint(15, 45))
        if profile == "good":
            _pass(db, a, today, _q(rnd, hr, 2, 2, 2, 3), rnd, *t)
        elif profile == "hooper17":
            _pass(db, a, today, _q(rnd, hr + 2, 4, 5, 4, 4), rnd, *t)
        elif profile == "expired":
            _pass(db, a, today, _q(rnd, hr, 3, 3, 2, 3), rnd, *t)
        elif profile == "new":
            _pass(db, a, today, _q(rnd, 60, 2, 3, 2, 3), rnd, *t)
        elif profile == "warmup72":
            _pass(db, a, today, _q(rnd, hr + 1, 4, 4, 3, 4), rnd, *t, completion=0.44)
        elif profile == "override":
            s = _pass(db, a, today, _q(rnd, hr, 4, 4, 3, 4), rnd, *t)
            svc.override_decision(s, coach.id, 0, "Беседа со спортсменкой: плохой сон из-за экзамена, жалоб нет. Тренировка по плану.")
        elif profile == "pain4":
            _pass(db, a, today, _q(rnd, hr, 3, 3, 2, 4, pain_level=4, pain_location="задняя поверхность бедра"), rnd, *t)
        elif profile == "fever":
            _pass(db, a, today, _q(rnd, hr + 6, 4, 4, 3, 3, temperature=37.8), rnd, *t)
    db.commit()


def main() -> None:
    db = SessionLocal()
    try:
        load_settings(db)
        coach = create_first_coach(db)
        if settings.demo_data:
            demo_data(db, coach)
    finally:
        db.close()


if __name__ == "__main__":
    main()
