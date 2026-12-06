// UI-04 «Журнал допусков» (модуль журнала допусков): спортсмену – своя история и ввод нагрузки,
// тренеру – допуски группы на дату и изменение решения.
import React, { useEffect, useState } from "react";
import { loadsApi, sessionsApi } from "../api";
import type { Journal, SessionState } from "../api/types";
import { Alert, DECISIONS, DecisionBadge, FieldError, Loading, MODE_LABELS, ScoreScale, dmy, hm, num, shiftIso, todayIso } from "../components/ui";
import { useAuth } from "../hooks/useAuth";

function LoadForm({ onSaved }: { onSaved: () => void }) {
  const [rpe, setRpe] = useState<number | null>(null);
  const [duration, setDuration] = useState("");
  const [date, setDate] = useState(todayIso());
  const [from, setFrom] = useState(shiftIso(todayIso(), -13));
  const [err, setErr] = useState<Record<string, string>>({});
  const [msg, setMsg] = useState<string | null>(null);
  const save = async () => {
    const e: Record<string, string> = {};
    const d = Number(duration);
    if (rpe === null) e.rpe = "Выберите оценку тяжести RPE.";
    if (!duration || !Number.isInteger(d) || d < 1 || d > 300) e.duration_min = "Длительность тренировки должна быть от 1 до 300 мин.";
    setErr(e);
    setMsg(null);
    if (Object.keys(e).length) return;
    try {
      const r = await loadsApi.add(date, rpe, d);
      setMsg(`Нагрузка сохранена: L = ${rpe} × ${d} = ${r.load_value} усл. ед.`);
      onSaved();
    } catch (ex) {
      setErr({ form: (ex as Error).message });
    }
  };
  const preview = rpe !== null && Number(duration) > 0 ? `L = RPE × t = ${rpe} × ${duration} = ${rpe * Number(duration)} усл. ед.` : "Нагрузка используется при расчете ACWR.";
  return (
    <div className="card">
      <h3>Нагрузка после тренировки</h3>
      <div className="row-end">
        <div style={{ flex: 1 }}><label>Оценка тяжести RPE (0 — совсем легко, 10 — максимально тяжело)</label><ScoreScale from={0} to={10} value={rpe} onChange={setRpe} /><FieldError text={err.rpe} /></div>
        <div style={{ width: 160 }}><label>Дата</label><input type="date" value={date} max={todayIso()} onChange={(e) => setDate(e.target.value)} /></div>
        <div style={{ width: 160 }}><label>Длительность, мин</label><input value={duration} onChange={(e) => setDuration(e.target.value)} inputMode="numeric" /></div>
        <button className="btn primary" onClick={save}>Сохранить</button>
      </div>
      <FieldError text={err.duration_min || err.form} />
      <div className="hint">{msg ?? preview}</div>
    </div>
  );
}

function OverridePanel({ s, onClose }: { s: SessionState; onClose: (changed: boolean) => void }) {
  const [decision, setDecision] = useState(s.final_decision === 0 ? 1 : 0);
  const [comment, setComment] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const save = async () => {
    if (comment.trim().length < 10) return setErr("Комментарий должен содержать не менее 10 символов.");
    try {
      await sessionsApi.override(s.id, decision, comment.trim());
      onClose(true);
    } catch (e) {
      setErr((e as Error).message);
    }
  };
  return (
    <div className="card highlight">
      <h3>Изменение решения о допуске: {s.athlete_name}</h3>
      <div className="subtitle">Сеанс № {s.id} · {dmy(s.started_at)} {hm(s.started_at)} · автоматическое решение: <DecisionBadge level={s.auto_decision} /> {s.main_reason}</div>
      <div className="row-end">
        <div style={{ width: 280 }}>
          <label>Новое решение</label>
          <select value={decision} onChange={(e) => setDecision(Number(e.target.value))}>
            {DECISIONS.map((d, i) => <option key={i} value={i}>{d}</option>)}
          </select>
        </div>
        <div style={{ flex: 1 }}>
          <label>Комментарий (обязательно, не менее 10 символов)</label>
          <input value={comment} onChange={(e) => setComment(e.target.value)} />
        </div>
        <button className="btn secondary" onClick={() => onClose(false)}>Отмена</button>
        <button className="btn primary" onClick={save}>Сохранить</button>
      </div>
      <FieldError text={err} />
    </div>
  );
}

export default function JournalPage() {
  const { user } = useAuth();
  const coach = user?.role === "coach";
  const [date, setDate] = useState(todayIso());
  const [from, setFrom] = useState(shiftIso(todayIso(), -13));
  const [group, setGroup] = useState("");
  const [filter, setFilter] = useState("all");
  const [data, setData] = useState<Journal | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [edit, setEdit] = useState<SessionState | null>(null);

  const load = () => {
    setError(null);
    const p = coach ? { date_from: date, date_to: date, group } : { date_from: from, date_to: date };
    sessionsApi.journal(p).then(setData).catch((e) => setError(e.message));
  };
  useEffect(load, [date, group, from]);

  if (!data) return error ? <><Alert>{error}</Alert><button className="btn secondary" onClick={load}>Повторить</button></> : <Loading />;
  const items = data.items.filter((s) => s.status === "finished" && (filter === "all" || String(s.final_decision) === filter));
  const count = (lvl: number) => data.items.filter((s) => s.status === "finished" && s.final_decision === lvl).length;

  return (
    <>
      <h1>Журнал допусков</h1>
      <div className="subtitle">{coach ? "Решения о допуске спортсменов на выбранную дату" : "История ваших допусков и нагрузок"}</div>
      {error && <Alert>{error}</Alert>}
      {!coach && <LoadForm onSaved={load} />}
      {!coach && (
        <div className="filters">
          <div><label>Период с</label><input type="date" value={from} onChange={(e) => setFrom(e.target.value)} /></div>
          <div><label>по</label><input type="date" value={date} onChange={(e) => setDate(e.target.value)} /></div>
        </div>
      )}
      {coach && (
        <>
          <div className="filters">
            <div><label>Дата</label><input type="date" value={date} onChange={(e) => setDate(e.target.value)} /></div>
            <div><label>Группа</label><select value={group} onChange={(e) => setGroup(e.target.value)}><option value="">Все</option>{data.groups.map((g) => <option key={g}>{g}</option>)}</select></div>
            <div><label>Решение</label><select value={filter} onChange={(e) => setFilter(e.target.value)}><option value="all">Все</option>{DECISIONS.map((d, i) => <option key={i} value={i}>{d}</option>)}</select></div>
          </div>
          <div className="kpis">
            <div className="card"><div className="kpi-l">Допущены</div><div className="kpi-v ok-text">{count(0)}</div></div>
            <div className="card"><div className="kpi-l">С ограничением</div><div className="kpi-v warn-text">{count(1)}</div></div>
            <div className="card"><div className="kpi-l">Не допущены</div><div className="kpi-v deny-text">{count(2)}</div></div>
            <div className="card"><div className="kpi-l">Не проходили</div><div className="kpi-v">{data.not_passed.length}</div></div>
          </div>
          {edit && <OverridePanel s={edit} onClose={(c) => { setEdit(null); if (c) load(); }} />}
        </>
      )}
      <div className="card">
        <table>
          <thead>
            <tr>{coach ? <th>Спортсмен</th> : <th>Дата</th>}<th>Время</th><th>Режим разминки</th><th>Индекс R</th><th>ACWR</th><th>Решение</th><th>Основная причина</th>{coach && <th></th>}</tr>
          </thead>
          <tbody>
            {items.map((s) => (
              <tr key={s.id}>
                <td>{coach ? <b>{s.athlete_name}</b> : dmy(s.started_at)}</td>
                <td>{s.finished_at ? hm(s.finished_at) : hm(s.started_at)}</td>
                <td>{s.protocol ? MODE_LABELS[s.protocol.mode] : "—"}</td>
                <td>{num(s.readiness_index)} %</td>
                <td>{s.acwr === null ? "нет данных" : num(s.acwr, 2)}</td>
                <td><DecisionBadge level={s.final_decision} star={s.overridden} /></td>
                <td>{s.overridden ? "Изменено тренером" : s.main_reason}</td>
                {coach && <td><button className="btn small secondary" onClick={() => setEdit(s)}>Изменить</button></td>}
              </tr>
            ))}
            {coach && data.not_passed.map((a) => (
              <tr key={"n" + a.athlete_id}><td><b>{a.athlete_name}</b></td><td>—</td><td>—</td><td>—</td><td>—</td><td><span className="badge muted">Не проходил</span></td><td>—</td><td></td></tr>
            ))}
            {!items.length && !(coach && data.not_passed.length) && <tr><td colSpan={8} className="muted-text">Записей нет</td></tr>}
          </tbody>
        </table>
        {coach && <div className="hint">* — решение изменено тренером вручную; исходное автоматическое решение сохраняется.</div>}
      </div>
    </>
  );
}
