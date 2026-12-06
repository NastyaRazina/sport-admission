// UI-10 «Отчеты» (модуль статистики и отчетов).
import React, { useEffect, useState } from "react";
import { athletesApi, reportsApi } from "../../api";
import type { Athlete, Report } from "../../api/types";
import { Alert, FieldError, dmy, num, shiftIso, todayIso } from "../../components/ui";

export default function ReportsPage() {
  const [p, setP] = useState({ date_from: shiftIso(todayIso(), -27), date_to: todayIso(), group: "", athlete_id: "" });
  const [athletes, setAthletes] = useState<Athlete[]>([]);
  const [groups, setGroups] = useState<string[]>([]);
  const [report, setReport] = useState<Report | null>(null);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => { athletesApi.list().then((d) => { setAthletes(d.items); setGroups(d.groups); }).catch(() => {}); }, []);
  const params = () => ({ date_from: p.date_from, date_to: p.date_to, group: p.group, athlete_id: p.athlete_id ? Number(p.athlete_id) : null });
  const check = () => {
    if (!p.date_from || !p.date_to) return setErr("Укажите период отчета."), false;
    if (p.date_from > p.date_to) return setErr("Дата начала не может быть позже даты окончания."), false;
    setErr(null);
    return true;
  };
  const build = async () => {
    if (!check()) return;
    try { setReport(await reportsApi.build(params())); } catch (e) { setErr((e as Error).message); }
  };
  const exp = async (format: string) => {
    if (!check()) return;
    try {
      const { blob, filename } = await reportsApi.export({ ...params(), format });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = filename;
      a.click();
      URL.revokeObjectURL(a.href);
    } catch (e) { setErr((e as Error).message); }
  };
  return (
    <>
      <h1>Отчеты</h1>
      <div className="subtitle">Сводный отчет о допусках за период</div>
      <div className="card">
        <div className="row-end">
          <div><label>Период с</label><input type="date" value={p.date_from} onChange={(e) => setP({ ...p, date_from: e.target.value })} /></div>
          <div><label>по</label><input type="date" value={p.date_to} onChange={(e) => setP({ ...p, date_to: e.target.value })} /></div>
          <div style={{ width: 200 }}><label>Группа</label><select value={p.group} onChange={(e) => setP({ ...p, group: e.target.value })}><option value="">Все</option>{groups.map((g) => <option key={g}>{g}</option>)}</select></div>
          <div style={{ width: 260 }}><label>Спортсмен</label><select value={p.athlete_id} onChange={(e) => setP({ ...p, athlete_id: e.target.value })}><option value="">Все</option>{athletes.map((a) => <option key={a.id} value={a.id}>{a.full_name}</option>)}</select></div>
          <button className="btn primary" onClick={build}>Сформировать</button>
        </div>
        <FieldError text={err} />
      </div>
      {report && (
        <div className="card">
          <div className="row-between"><h3>Сводка по спортсменам · {dmy(report.date_from)}–{dmy(report.date_to)}</h3>
            <div><button className="btn secondary" onClick={() => exp("csv")}>Экспорт CSV</button> <button className="btn secondary" onClick={() => exp("pdf")}>Экспорт PDF</button></div></div>
          <table>
            <thead><tr><th>Спортсмен</th><th>Группа</th><th>Сеансов</th><th>Допущен</th><th>С ограничением</th><th>Не допущен</th><th>Доля полного допуска</th></tr></thead>
            <tbody>{report.rows.map((r) => <tr key={r.athlete_id}><td><b>{r.full_name}</b></td><td>{r.group}</td><td>{r.sessions}</td><td>{r.admitted}</td><td>{r.limited}</td><td>{r.denied}</td><td>{r.share === null ? "—" : num(r.share) + " %"}</td></tr>)}</tbody>
          </table>
          <div className="hint">Причины ограничений и отказов: {report.causes.length ? report.causes.map((c) => `${c.rule_code} (${c.title}) — ${c.count}`).join(", ") : "нет"}.</div>
        </div>
      )}
    </>
  );
}
