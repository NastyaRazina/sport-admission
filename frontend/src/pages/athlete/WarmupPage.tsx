// UI-02 «Разминка» (модуль прохождения допуска).
import React, { useEffect, useState } from "react";
import { sessionsApi } from "../../api";
import type { SessionState } from "../../api/types";
import { Alert, DECISIONS, Loading, MODE_LABELS, UNIT, num } from "../../components/ui";
import { go } from "../../hooks/useRoute";

function elapsed(fromIso: string): string {
  const s = Math.max(0, Math.floor((Date.now() - new Date(fromIso).getTime()) / 1000));
  const p = (n: number) => String(n).padStart(2, "0");
  return `${p(Math.floor(s / 3600))}:${p(Math.floor((s % 3600) / 60))}:${p(s % 60)}`;
}

export default function WarmupPage() {
  const [s, setS] = useState<SessionState | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [current, setCurrent] = useState<number | null>(null);
  const [value, setValue] = useState(0);
  const [, tick] = useState(0);

  const pickCurrent = (st: SessionState) => {
    const next = st.protocol?.exercises.find((e) => e.fact_value === null || e.fact_value === undefined);
    setCurrent(next ? next.id! : null);
    setValue(0);
  };

  useEffect(() => {
    (async () => {
      try {
        const cur = await sessionsApi.current();
        if (!cur.session || cur.session.status !== "warmup") return go("/admission");
        let st = cur.session;
        if (!st.protocol && st.recommended_mode) st = await sessionsApi.mode(st.id, st.recommended_mode);
        setS(st);
        pickCurrent(st);
      } catch (e) {
        setError((e as Error).message);
      }
    })();
    const t = setInterval(() => tick((x) => x + 1), 1000);
    return () => clearInterval(t);
  }, []);

  const run = async (fn: () => Promise<SessionState>, after?: (st: SessionState) => void) => {
    setError(null);
    try {
      const st = await fn();
      setS(st);
      after?.(st);
    } catch (e) {
      setError((e as Error).message);
    }
  };

  if (!s) return error ? <Alert>{error}</Alert> : <Loading />;
  const ex = s.protocol?.exercises ?? [];
  const done = ex.filter((e) => e.fact_value !== null && e.fact_value !== undefined).length;
  const k = s.completion ?? 0;
  const limited = (s.auto_decision ?? 0) >= 1;
  return (
    <>
      <h1>Разминка</h1>
      <div className="subtitle">Сеанс допуска № {s.id}</div>
      <div className={"alert " + (limited ? "warn" : "ok")}>
        <b>Предварительное решение: {DECISIONS[s.auto_decision ?? 0].toLowerCase()}.</b>{" "}
        {limited ? `Причина: ${s.main_reason}. ` : ""}Рекомендован режим «{MODE_LABELS[s.recommended_mode ?? "standard"]}».
      </div>
      {error && <Alert>{error}</Alert>}
      <div className="tabs">
        {["standard", "short", "rehab"].map((m) => {
          const disabled = m === "standard" && limited;
          return (
            <button key={m} className={s.protocol?.mode === m ? "on" : ""} disabled={disabled}
              onClick={() => run(() => sessionsApi.mode(s.id, m), pickCurrent)}>
              {MODE_LABELS[m]}{disabled ? " (недоступна)" : m === s.recommended_mode ? " · рекомендуется" : ""}
            </button>
          );
        })}
      </div>
      <div className="card">
        <div className="row-between"><b>Выполнено упражнений: {done} из {ex.length} · K = {num(k, 0)} %</b><b>Время: {elapsed(s.started_at)}</b></div>
        <div className="progress"><i style={{ width: `${Math.min(100, k)}%` }} /></div>
      </div>
      <div className="card">
        {ex.map((e, i) => {
          const isDone = e.fact_value !== null && e.fact_value !== undefined;
          const isCur = e.id === current;
          return (
            <div key={e.id} className={"exercise" + (isCur ? " current" : isDone ? " done" : "")} onClick={() => !isCur && (setCurrent(e.id!), setValue(e.fact_value ?? 0))}>
              <div className="ex-num">{isDone && !isCur ? "✓" : i + 1}</div>
              <div className="ex-text"><b>{e.name}{e.is_required ? "" : " (необязательное)"}</b><span>{e.instruction}</span></div>
              {isCur ? (
                <div className="stepper" onClick={(ev) => ev.stopPropagation()}>
                  <button onClick={() => setValue(Math.max(0, value - (e.unit === "sec" ? 10 : 1)))}>−</button>
                  <input value={value} onChange={(ev) => setValue(Math.max(0, Number(ev.target.value) || 0))} />
                  <button onClick={() => setValue(value + (e.unit === "sec" ? 10 : 1))}>+</button>
                  <span>из {e.target_value} {UNIT[e.unit]}</span>
                  <button className="btn green" onClick={() => run(() => sessionsApi.result(s.id, e.id!, value), pickCurrent)}>Выполнено</button>
                </div>
              ) : (
                <b className="ex-val">{e.fact_value ?? 0} / {e.target_value} {UNIT[e.unit]}</b>
              )}
            </div>
          );
        })}
      </div>
      <div className="actions">
        <button className="btn secondary" onClick={() => run(() => sessionsApi.abort(s.id), () => go("/journal"))}>Прервать</button>
        <button className="btn primary big" onClick={() => run(() => sessionsApi.complete(s.id), (st) => go(`/admission/result/${st.id}`))}>Завершить разминку</button>
      </div>
    </>
  );
}
