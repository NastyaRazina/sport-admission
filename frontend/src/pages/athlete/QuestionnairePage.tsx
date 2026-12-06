// UI-01 «Анкета готовности» (модуль прохождения допуска).
import React, { useEffect, useState } from "react";
import { sessionsApi } from "../../api";
import { ApiError } from "../../api/client";
import type { SessionState } from "../../api/types";
import { Alert, FieldError, Loading, ScoreScale, dmy, num } from "../../components/ui";
import { go } from "../../hooks/useRoute";

const SCORES: [string, string][] = [["sleep_quality", "Качество сна"], ["fatigue", "Усталость"], ["stress", "Стресс"], ["soreness", "Мышечная болезненность"]];
const SCORE_MSG: Record<string, string> = { sleep_quality: "качества сна", fatigue: "усталости", stress: "стресса", soreness: "мышечной болезненности" };

type Form = Record<string, string | number | boolean | null>;

export function validateQuestionnaire(f: Form): Record<string, string> {
  const e: Record<string, string> = {};
  for (const [k] of SCORES) if (f[k] === null) e[k] = `Укажите оценку ${SCORE_MSG[k]}.`;
  const hr = Number(f.resting_hr);
  if (f.resting_hr === "" || !Number.isInteger(hr) || hr < 30 || hr > 120) e.resting_hr = "ЧСС покоя должна быть от 30 до 120 уд/мин.";
  const t = Number(String(f.temperature).replace(",", "."));
  if (f.temperature === "" || Number.isNaN(t) || t < 34 || t > 42) e.temperature = "Температура должна быть от 34,0 до 42,0 °C.";
  const p = Number(f.pain_level);
  if (f.pain_level === "" || !Number.isInteger(p) || p < 0 || p > 10) e.pain_level = "Уровень боли должен быть от 0 до 10.";
  return e;
}

export default function QuestionnairePage() {
  const [session, setSession] = useState<SessionState | null>(null);
  const [medical, setMedical] = useState<string>("");
  const [norm, setNorm] = useState<number | null>(null);
  const [form, setForm] = useState<Form>({ sleep_quality: null, fatigue: null, stress: null, soreness: null, resting_hr: "", temperature: "36,6", pain_level: "0", pain_location: "", illness_signs: false });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    (async () => {
      try {
        const cur = await sessionsApi.current();
        setMedical(cur.medical_valid_until);
        const h = cur.hr_history.slice(0, 7);
        setNorm(h.length >= 3 ? h.reduce((a, b) => a + b, 0) / h.length : null);
        if (cur.session && cur.session.status === "warmup") return go("/admission/warmup");
        setSession(cur.session ?? (await sessionsApi.start()));
      } catch (e) {
        setError((e as Error).message);
      }
    })();
  }, []);

  const set = (k: string, v: string | number | boolean) => {
    setForm({ ...form, [k]: v });
    if (errors[k]) setErrors(Object.fromEntries(Object.entries(errors).filter(([key]) => key !== k)));
  };

  const submit = async () => {
    const e = validateQuestionnaire(form);
    setErrors(e);
    if (Object.keys(e).length || !session) return;
    setBusy(true);
    setError(null);
    try {
      const s = await sessionsApi.submit(session.id, {
        sleep_quality: form.sleep_quality, fatigue: form.fatigue, stress: form.stress, soreness: form.soreness,
        resting_hr: Number(form.resting_hr), temperature: Number(String(form.temperature).replace(",", ".")),
        pain_level: Number(form.pain_level), pain_location: form.pain_location || null, illness_signs: form.illness_signs,
      });
      go(s.status === "finished" ? `/admission/result/${s.id}` : "/admission/warmup");
    } catch (err) {
      const ae = err as ApiError;
      if (ae.field) setErrors({ [ae.field]: ae.message });
      else setError(ae.message);
    } finally {
      setBusy(false);
    }
  };

  if (!session && !error) return <Loading />;
  const expired = medical && new Date(medical + "T23:59:59") < new Date();
  return (
    <>
      <h1>Анкета готовности</h1>
      <div className="subtitle">{new Date().toLocaleDateString("ru-RU", { weekday: "long", day: "2-digit", month: "2-digit", year: "numeric" })} · сеанс допуска № {session?.id}</div>
      {error && <Alert>{error}</Alert>}
      <div className="card row-between">
        <div><b>Медицинский допуск</b> действует до {medical ? dmy(medical) : "—"}</div>
        <span className={"badge " + (expired ? "deny" : "ok")}>{expired ? "срок истек" : "действует"}</span>
      </div>
      <div className="card">
        <h3>Самочувствие (1 — очень хорошо, 7 — очень плохо)</h3>
        <div className="grid2">
          {SCORES.map(([k, title]) => (
            <div key={k}>
              <label>{title}</label>
              <ScoreScale value={form[k] as number | null} onChange={(v) => set(k, v)} />
              <FieldError text={errors[k]} />
            </div>
          ))}
        </div>
      </div>
      <div className="card">
        <h3>Объективные показатели</h3>
        <div className="grid4">
          <div>
            <label>ЧСС покоя утром, уд/мин</label>
            <input value={String(form.resting_hr)} onChange={(e) => set("resting_hr", e.target.value)} inputMode="numeric" />
            <div className="hint">Допустимо 30–120{norm !== null ? `. Ваша норма за 7 анкет: ${num(norm)}` : ""}</div>
            <FieldError text={errors.resting_hr} />
          </div>
          <div>
            <label>Температура тела, °C</label>
            <input value={String(form.temperature)} onChange={(e) => set("temperature", e.target.value)} inputMode="decimal" />
            <div className="hint">Допустимо 34,0–42,0</div>
            <FieldError text={errors.temperature} />
          </div>
          <div>
            <label>Боль, баллы (0–10)</label>
            <input value={String(form.pain_level)} onChange={(e) => set("pain_level", e.target.value)} inputMode="numeric" />
            <div className="hint">0 — боли нет</div>
            <FieldError text={errors.pain_level} />
          </div>
          <div>
            <label>Локализация боли</label>
            <input value={String(form.pain_location)} onChange={(e) => set("pain_location", e.target.value)} maxLength={100} />
          </div>
        </div>
        <label className="check"><input type="checkbox" checked={Boolean(form.illness_signs)} onChange={(e) => set("illness_signs", e.target.checked)} /> Есть признаки заболевания (насморк, кашель, озноб)</label>
      </div>
      <div className="actions">
        <button className="btn primary big" onClick={submit} disabled={busy}>{busy ? "Отправка…" : "Отправить анкету"}</button>
      </div>
    </>
  );
}
