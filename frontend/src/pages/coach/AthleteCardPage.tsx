// UI-07 «Карточка спортсмена» (модуль статистики и отчетов).
import React, { useEffect, useState } from "react";
import { athletesApi } from "../../api";
import type { Statistics } from "../../api/types";
import { Alert, LineChart, Loading, dmy, num, shiftIso, todayIso } from "../../components/ui";

function age(birth: string) {
  const b = new Date(birth + "T00:00:00"), n = new Date();
  return n.getFullYear() - b.getFullYear() - (n < new Date(n.getFullYear(), b.getMonth(), b.getDate()) ? 1 : 0);
}

export default function AthleteCardPage({ id }: { id: number }) {
  const [from, setFrom] = useState(shiftIso(todayIso(), -29));
  const [to, setTo] = useState(todayIso());
  const [st, setSt] = useState<Statistics | null>(null);
  const [error, setError] = useState<string | null>(null);
  const load = () => { setError(null); athletesApi.statistics(id, from, to).then(setSt).catch((e) => setError(e.message)); };
  useEffect(load, [id]);
  if (!st) return error ? <Alert>{error}</Alert> : <Loading />;
  const a = st.athlete;
  const lastAcwr = st.acwr.length ? st.acwr[st.acwr.length - 1].value : null;
  return (
    <>
      <h1>{a.full_name}</h1>
      <div className="subtitle">Группа {a.group_name} · {a.sport} · {age(a.birth_date)} лет · мед. допуск до {dmy(a.medical_valid_until)} · <a href="#/athletes">← к списку спортсменов</a></div>
      {error && <Alert>{error}</Alert>}
      <div className="kpis">
        <div className="card"><div className="kpi-l">Сеансов за период</div><div className="kpi-v">{st.sessions}</div></div>
        <div className="card"><div className="kpi-l">Допуск / огранич. / отказ</div><div className="kpi-v">{st.admitted} / {st.limited} / {st.denied}</div></div>
        <div className="card"><div className="kpi-l">Средний индекс R</div><div className="kpi-v">{num(st.avg_readiness)} %</div></div>
        <div className="card"><div className="kpi-l">Норма ЧСС покоя</div><div className="kpi-v">{num(st.hr_norm)}</div></div>
        <div className="card"><div className="kpi-l">Последний ACWR</div><div className={"kpi-v" + (lastAcwr !== null && lastAcwr > 1.5 ? " warn-text" : "")}>{num(lastAcwr, 2)}</div></div>
      </div>
      <div className="grid2 top">
        <div className="card"><h3>Индекс готовности R, %</h3><LineChart points={st.readiness} min={0} max={100} /></div>
        <div className="card"><h3>ACWR (зеленая зона 0,8–1,3)</h3><LineChart points={st.acwr} min={0.6} max={1.8} band={[0.8, 1.3]} threshold={1.5} /></div>
      </div>
      <div className="filters">
        <div><label>Период с</label><input type="date" value={from} onChange={(e) => setFrom(e.target.value)} /></div>
        <div><label>по</label><input type="date" value={to} onChange={(e) => setTo(e.target.value)} /></div>
        <div className="end"><button className="btn secondary" onClick={load}>Показать</button></div>
      </div>
    </>
  );
}
