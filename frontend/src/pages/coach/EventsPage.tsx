// UI-11 «Журнал событий» (модуль администрирования).
import React, { useEffect, useState } from "react";
import { eventsApi } from "../../api";
import type { EventItem } from "../../api/types";
import { Alert, Loading, shiftIso, todayIso } from "../../components/ui";

const LEVELS: Record<string, [string, string]> = { info: ["info", "инфо"], warning: ["warn", "предупр."], error: ["deny", "ошибка"] };

export default function EventsPage() {
  const [f, setF] = useState({ date_from: shiftIso(todayIso(), -1), date_to: todayIso(), level: "", event_type: "" });
  const [data, setData] = useState<{ items: EventItem[]; types: string[] } | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    if (f.date_from > f.date_to) return setError("Дата начала не может быть позже даты окончания.");
    setError(null);
    eventsApi.list(f).then(setData).catch((e) => setError(e.message));
  }, [f]);
  return (
    <>
      <h1>Журнал событий</h1>
      <div className="subtitle">Значимые действия пользователей и критические события системы</div>
      <div className="filters">
        <div><label>Период с</label><input type="date" value={f.date_from} onChange={(e) => setF({ ...f, date_from: e.target.value })} /></div>
        <div><label>по</label><input type="date" value={f.date_to} onChange={(e) => setF({ ...f, date_to: e.target.value })} /></div>
        <div><label>Уровень</label><select value={f.level} onChange={(e) => setF({ ...f, level: e.target.value })}><option value="">Все</option><option value="info">инфо</option><option value="warning">предупреждение</option><option value="error">ошибка</option></select></div>
        <div style={{ width: 240 }}><label>Тип события</label><select value={f.event_type} onChange={(e) => setF({ ...f, event_type: e.target.value })}><option value="">Все</option>{data?.types.map((t) => <option key={t}>{t}</option>)}</select></div>
      </div>
      {error && <Alert>{error}</Alert>}
      {!data ? <Loading /> : (
        <div className="card">
          <table>
            <thead><tr><th>Время</th><th>Пользователь</th><th>Событие</th><th>Уровень</th><th>Описание</th></tr></thead>
            <tbody>
              {data.items.slice(0, 200).map((e, i) => (
                <tr key={i}><td className="nowrap">{new Date(e.created_at).toLocaleString("ru-RU")}</td><td>{e.user ?? "—"}</td><td>{e.event_type}</td>
                  <td><span className={"badge " + LEVELS[e.level][0]}>{LEVELS[e.level][1]}</span></td><td>{e.message}</td></tr>
              ))}
              {!data.items.length && <tr><td colSpan={5} className="muted-text">Событий нет</td></tr>}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
