"""Функциональные тесты из раздела 3 РПЗ (эквивалентное разбиение и граничные значения).
Запуск: приложение работает на http://localhost:8080 с демонстрационными данными (DEMO_DATA=true);
из каталога backend: DATABASE_URL=... python -m tests.functional_rpz. Тесты создают тестовых спортсменов в группе ТЕСТ."""
import json
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from app.core.db import SessionLocal
from app.core.security import hash_password
from app.models import AdmissionSession, Athlete, ReadinessQuestionnaire, TrainingLoad, User

B = "http://localhost:8080/api"
TODAY = date.today()
db = SessionLocal()
coach = db.query(User).filter(User.login == "coach").one()
OUT = []


def call(method, path, body=None, token=None):
    req = urllib.request.Request(B + path, method=method, data=json.dumps(body).encode() if body is not None else None)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req) as r:
            raw = r.read()
            ct = r.headers.get("Content-Type", "")
            return r.status, (json.loads(raw) if "json" in ct else {"bytes": len(raw), "ct": ct,
                                                                     "cd": r.headers.get("Content-Disposition")})
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def login(lg, pw="test12345"):
    st, r = call("POST", "/auth/login", {"login": lg, "password": pw})
    return r.get("token"), st, r


N = [0]


def athlete(hr=(57, 58, 56, 57, 58, 56, 60), loads=None, days=35, med=200):
    """Тестовый спортсмен: история ЧСС (последние анкеты первыми) и нагрузки по дням."""
    N[0] += 1
    u = User(login=f"t{N[0]}", password_hash=hash_password("test12345"), full_name=f"Тестовый {N[0]}", role="athlete")
    db.add(u); db.flush()
    a = Athlete(user_id=u.id, coach_id=coach.id, birth_date=date(2006, 1, 1), sport="Волейбол", group_name="ТЕСТ",
                medical_valid_until=TODAY + timedelta(days=med))
    db.add(a); db.flush()
    for i, h in enumerate(hr):
        day = TODAY - timedelta(days=i + 1)
        at = datetime.combine(day, time(16, 0)).astimezone()
        s = AdmissionSession(athlete_id=a.id, status="finished", started_at=at, finished_at=at, auto_decision=0, final_decision=0)
        db.add(s); db.flush()
        db.add(ReadinessQuestionnaire(session_id=s.id, sleep_quality=2, fatigue=2, stress=2, soreness=2, resting_hr=h,
                                      temperature=Decimal("36.6"), pain_level=0, illness_signs=False, created_at=at))
    if loads is None:
        loads = {d: 250 for d in range(1, days + 1)}
    for back, v in loads.items():
        db.add(TrainingLoad(athlete_id=a.id, train_date=TODAY - timedelta(days=back), rpe=5, duration_min=max(1, v // 5), load_value=v))
    db.commit()
    tok, _, _ = login(u.login)
    return a, tok


def Q(s=2, f=2, st=2, dms=3, hr=58, t=36.5, pain=0, ill=False, **kw):
    q = {"sleep_quality": s, "fatigue": f, "stress": st, "soreness": dms, "resting_hr": hr, "temperature": t,
         "pain_level": pain, "pain_location": None, "illness_signs": ill}
    q.update(kw)
    return q


def submit(tok, q):
    _, s = call("POST", "/sessions", {}, tok)
    st, r = call("POST", f"/sessions/{s['id']}/questionnaire", q, tok)
    return st, r, s["id"]


def reasons(r):
    return {x["rule_code"]: (x["outcome"], x["actual_value"]) for x in r.get("reasons", [])}


def warm(tok, sid, facts=None, mode=None):
    st, s = call("GET", f"/sessions/{sid}", None, tok)
    m = mode or s["recommended_mode"]
    st, s = call("POST", f"/sessions/{sid}/mode", {"mode": m}, tok)
    for i, e in enumerate(s["protocol"]["exercises"]):
        f = e["target_value"] if facts is None else facts[i]
        call("PUT", f"/sessions/{sid}/exercises/{e['id']}", {"fact_value": f}, tok)
    return call("POST", f"/sessions/{sid}/complete", {}, tok)


def log(table, no, what, result):
    OUT.append((table, no, what, result))
    print(table, no, what, "=>", result)


coach_tok, _, _ = login("coach", "coach12345")

# ======================= ЭКВИВАЛЕНТНОЕ РАЗБИЕНИЕ =======================
tok, st, r = login("belova.k", "sport12345")
log("eq", 1, "вход верный", (st, r["user"]["role"]))
st, r = call("POST", "/auth/login", {"login": "belova.k", "password": "12345678"})
log("eq", 2, "неверный пароль", (st, r))
a, t = athlete()
for i in range(5):
    st, r = call("POST", "/auth/login", {"login": a.user.login, "password": "wrong"})
log("eq", 3, "5-я неудачная попытка", (st, r))
st, r = call("GET", "/rules", None, tok)
log("eq", 4, "спортсмен GET /rules", (st, r))

# 5: норма — средняя ЧСС 57,4; нагрузки 250/день → ACWR ≈ 1,0
a5, t5 = athlete(loads={d: (275 if d <= 7 else 250) for d in range(1, 36)})
st, r, sid5 = submit(t5, Q())
log("eq", 5, "анкета в норме", (st, r["hooper_index"], r["readiness_index"], r["hr_delta"], r["acwr"], r["auto_decision"], r["recommended_mode"]))
q = Q(); del q["sleep_quality"]
a6, t6 = athlete()
st, r, _ = submit(t6, q)
log("eq", 6, "нет оценки сна", (st, r))
st, r, _ = submit(t6, Q(hr=130))
log("eq", 7, "ЧСС 130", (st, r))
a8, t8 = athlete(med=-1)
st, r, _ = submit(t8, Q())
log("eq", 8, "мед. допуск истек", (st, r["status"], r["final_decision"], reasons(r)["П1"]))
a9, t9 = athlete()
st, r, _ = submit(t9, Q(ill=True, t=36.9))
log("eq", 9, "симптомы", (st, r["status"], r["final_decision"], reasons(r)["П2"]))
# 10: пример Беловой выполнен на демо-данных — повтор на тестовом спортсмене с ΣL7=2730, ΣL28=7000
loads = {d: 390 for d in range(1, 8)}
loads.update({d: v for d, v in zip(range(8, 29), [205] * 14 + [200] * 7)})
loads.update({d: 250 for d in range(29, 36)})
a10, t10 = athlete(hr=(57, 58, 56, 57, 58, 56, 60), loads=loads)
st, r, sid10 = submit(t10, Q(s=3, f=4, st=2, dms=5, hr=62, t=36.6, pain=2))
st2, r2 = call("POST", f"/sessions/{sid10}/mode", {"mode": "standard"}, t10)
log("eq", 10, "ACWR > 1,5", (r["hooper_index"], r["readiness_index"], r["hr_delta"], r["acwr"], r["auto_decision"], r["recommended_mode"], st2, r2))
a11, t11 = athlete(hr=(58, 57), loads={d: 250 for d in range(1, 10)})
st, r, _ = submit(t11, Q(s=2, f=3, st=2, dms=3))
log("eq", 11, "мало истории", (r["hooper_index"], reasons(r)["П5"], reasons(r)["П6"], r["auto_decision"]))
st, r = warm(t10, sid10, facts=[180, 16, 6, 1])
log("eq", 12, "разминка K<90", (r["warmup_completion"], r["final_decision"], reasons(r)["П7"]))
st, r = warm(t5, sid5)
log("eq", 13, "полная разминка", (r["warmup_completion"], r["final_decision"]))
a14, t14 = athlete()
st, r, sid14 = submit(t14, Q())
_, s = call("POST", f"/sessions/{sid14}/mode", {"mode": "standard"}, t14)
for e in s["protocol"]["exercises"][:2]:
    call("PUT", f"/sessions/{sid14}/exercises/{e['id']}", {"fact_value": e["target_value"]}, t14)
t14b, _, _ = login(a14.user.login)
st, cur = call("GET", "/sessions/current", None, t14b)
done = [e["fact_value"] for e in cur["session"]["protocol"]["exercises"]]
log("eq", 14, "продолжение сеанса", (cur["session"]["status"], cur["session"]["id"] == sid14, done))
# 15–16: изменение решения
st, j = call("GET", "/sessions", None, coach_tok)
vor = next(x for x in j["items"] if x["athlete_name"].startswith("Воронцов"))
st, r = call("POST", f"/sessions/{vor['id']}/override", {"new_decision": 0, "comment": "ок"}, coach_tok)
log("eq", 15, "короткий комментарий", (st, r))
cm = "Индекс Хупера повышен после контрольной тренировки, лично проверил самочувствие; нагрузка по плану."
st, r = call("POST", f"/sessions/{vor['id']}/override", {"new_decision": 0, "comment": cm}, coach_tok)
st3, ev = call("GET", f"/events?date_from={TODAY}&date_to={TODAY}&event_type=" + urllib.parse.quote("Изменение решения"), None, coach_tok)
log("eq", 16, "изменение решения", (st, r["final_decision"], r["auto_decision"], r["overridden"], len(cm), ev["items"][0]["message"] if ev["items"] else None))
p1, p2 = TODAY - timedelta(days=27), TODAY
st, r = call("GET", f"/reports/export?date_from={p1}&date_to={p2}&format=csv", None, coach_tok)
st2, r2 = call("GET", f"/reports/export?date_from={p1}&date_to={p2}&format=pdf", None, coach_tok)
log("eq", 17, "экспорт", (st, r, st2, r2))
st, r = call("GET", f"/reports/export?date_from={p1}&date_to={p2}&format=docx", None, coach_tok)
log("eq", 18, "формат docx", (st, r))
st, r = call("GET", f"/reports?date_from={p2}&date_to={p1}", None, coach_tok)
log("eq", 19, "период наоборот", (st, r))

# ======================= ГРАНИЧНЫЕ ЗНАЧЕНИЯ =======================
def fresh_submit(q, **kw):
    a, t = athlete(**kw)
    st, r, sid = submit(t, q)
    return st, r, sid, t


for no, scores in [(1, (3, 4, 2, 5)), (2, (3, 4, 3, 5)), (3, (5, 5, 5, 5)), (4, (6, 5, 5, 5)), (5, (1, 1, 1, 1)), (5, (7, 7, 7, 7))]:
    st, r, _, _ = fresh_submit(Q(*scores, hr=58))
    log("bv", no, f"HI {scores}", (r["hooper_index"], r["readiness_index"], reasons(r)["П4"], r["auto_decision"]))
for pain in (2, 3, 5, 6):
    st, r, _, _ = fresh_submit(Q(pain=pain))
    log("bv", 6, f"боль {pain}", (reasons(r)["П3"], r["auto_decision"], r["recommended_mode"]))
for t in (37.4, 37.5):
    st, r, _, _ = fresh_submit(Q(t=t))
    log("bv", 7, f"T {t}", (reasons(r)["П2"], r["auto_decision"]))
for hr in (29, 30, 120, 121):
    st, r, _, _ = fresh_submit(Q(hr=hr))
    log("bv", 8, f"ЧСС {hr}", (st, r.get("detail") or r.get("status")))
for hr in (66, 67):
    st, r, _, _ = fresh_submit(Q(hr=hr), hr=(57,) * 7)
    log("bv", 9, f"ΔHR при ЧСС {hr}", (r["hr_delta"], reasons(r)["П5"], r["auto_decision"]))
for s7 in (2625, 2643):
    per7 = s7 / 7
    ld = {d: per7 for d in range(1, 8)}
    rest = 7000 - s7
    ld.update({d: rest / 21 for d in range(8, 29)})
    ld.update({d: 250 for d in range(29, 36)})
    ld = {k: int(round(v)) for k, v in ld.items()}
    # точная подгонка сумм
    ld[1] += s7 - sum(ld[d] for d in range(1, 8))
    ld[8] += rest - sum(ld[d] for d in range(8, 29))
    st, r, _, _ = fresh_submit(Q(), loads=ld)
    log("bv", 10, f"ΣL7={s7}", (r["acwr"], reasons(r)["П6"]))
for days in (27, 28):
    st, r, _, _ = fresh_submit(Q(), loads={d: 250 for d in range(1, days + 1)})
    log("bv", 11, f"история {days} дн.", (r["acwr"], reasons(r)["П6"]))
for hist in ((58, 57), (58, 57, 55)):
    st, r, _, _ = fresh_submit(Q(hr=58), hr=hist)
    log("bv", 12, f"история ЧСС {len(hist)}", (r["hr_delta"], reasons(r)["П5"]))
for run in (101, 108):
    st, r, sid, t = fresh_submit(Q(s=3, f=4, st=3, dms=5))   # HI = 15 -> ограничение, режим «сокращенная»
    st, r = warm(t, sid, facts=[run, 16, 15, 2])
    log("bv", 13, f"бег {run} с", (r["warmup_completion"], reasons(r)["П7"], r["final_decision"]))
for med in (0, -1):
    st, r, _, _ = fresh_submit(Q(), med=med)
    log("bv", 14, f"допуск до {TODAY + timedelta(days=med)}", (reasons(r)["П1"], r["final_decision"]))
st, j = call("GET", "/sessions", None, coach_tok)
kaz = next(x for x in j["items"] if x["athlete_name"].startswith("Казаков"))
for cm in ("Проверено.", "Проверено"):
    st, r = call("POST", f"/sessions/{kaz['id']}/override", {"new_decision": 1, "comment": cm}, coach_tok)
    log("bv", 15, f"комментарий {len(cm)}", (st, r.get("detail") or r.get("final_decision")))
for rpe, dur in ((0, 60), (10, 60), (11, 60), (5, 0), (5, 1), (5, 300), (5, 301)):
    st, r = call("POST", "/loads", {"train_date": str(TODAY), "rpe": rpe, "duration_min": dur}, t5)
    log("bv", 16, f"RPE {rpe}, t {dur}", (st, r.get("detail") or r.get("load_value")))

print("Выполнено тестов:", len(OUT))
