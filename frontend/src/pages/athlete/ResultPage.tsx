// UI-03 «Результат допуска» (модуль прохождения допуска).
import React, { useEffect, useState } from "react";
import { sessionsApi } from "../../api";
import type { SessionState } from "../../api/types";
import { Alert, DECISION_CLASS, Loading, MODE_LABELS, OutcomeBadge, dmy, hm, num } from "../../components/ui";

const TITLES = ["ДОПУСК РАЗРЕШЕН", "ДОПУСК РАЗРЕШЕН С ОГРАНИЧЕНИЕМ НАГРУЗКИ", "ДОПУСК ЗАПРЕЩЕН"];
const HINTS = ["Можно приступать к тренировке по плану.", "Рекомендуется снизить объем высокоинтенсивной работы. Решение передано тренеру.",
  "К тренировке приступать нельзя. Обратитесь к тренеру или врачу."];
const RULE_NAMES: Record<string, string> = { П1: "Медицинский допуск", П2: "Признаки заболевания", П3: "Боль", П4: "Индекс Хупера", П5: "Отклонение ЧСС покоя", П6: "ACWR", П7: "Выполнение разминки" };

function duration(a: string, b: string | null) {
  if (!b) return "—";
  const s = Math.round((new Date(b).getTime() - new Date(a).getTime()) / 1000);
  const p = (n: number) => String(n).padStart(2, "0");
  return `${p(Math.floor(s / 3600))}:${p(Math.floor((s % 3600) / 60))}:${p(s % 60)}`;
}

export default function ResultPage({ id }: { id: number }) {
  const [s, setS] = useState<SessionState | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    sessionsApi.get(id).then(setS).catch((e) => setError(e.message));
  }, [id]);
  if (error) return <><Alert>{error}</Alert><a className="btn secondary" href="#/journal">К журналу допусков</a></>;
  if (!s) return <Loading />;
  const d = s.final_decision ?? 0;
  return (
    <>
      <h1>Результат допуска</h1>
      <div className="subtitle">Сеанс № {s.id} · {dmy(s.started_at)} · завершен в {s.finished_at ? hm(s.finished_at) : "—"}{s.protocol ? ` · режим «${MODE_LABELS[s.protocol.mode]}»` : ""}</div>
      <div className={"verdict " + DECISION_CLASS[d]}>
        <div className="verdict-title">{TITLES[d]}</div>
        <div>{HINTS[d]}</div>
        {s.overridden && <div className="hint">Решение изменено тренером: {s.overrides[s.overrides.length - 1].comment}</div>}
      </div>
      <div className="kpis">
        <div className="card"><div className="kpi-l">Индекс готовности R</div><div className="kpi-v">{num(s.readiness_index)} %</div></div>
        <div className="card"><div className="kpi-l">Индекс Хупера HI</div><div className="kpi-v">{s.hooper_index ?? "—"}</div></div>
        <div className="card"><div className="kpi-l">ACWR</div><div className="kpi-v">{num(s.acwr, 2)}</div></div>
        <div className="card"><div className="kpi-l">Выполнение разминки K</div><div className="kpi-v">{s.warmup_completion === null ? "—" : num(s.warmup_completion) + " %"}</div></div>
        <div className="card"><div className="kpi-l">Время допуска</div><div className="kpi-v">{duration(s.started_at, s.finished_at)}</div></div>
      </div>
      <div className="card">
        <h3>Обоснование решения</h3>
        <table>
          <thead><tr><th>Правило</th><th>Показатель</th><th>Значение</th><th>Пояснение</th><th>Результат</th></tr></thead>
          <tbody>
            {s.reasons.map((r) => (
              <tr key={r.rule_code}><td>{r.rule_code}</td><td>{RULE_NAMES[r.rule_code]}</td><td>{r.actual_value ?? "—"}</td><td>{r.message}</td><td><OutcomeBadge outcome={r.outcome} /></td></tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="actions"><a className="btn secondary" href="#/journal">Журнал допусков</a></div>
    </>
  );
}
