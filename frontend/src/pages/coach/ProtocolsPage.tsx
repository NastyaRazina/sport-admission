// UI-08 «Протоколы разминки» (модуль администрирования).
import React, { useEffect, useState } from "react";
import { protocolsApi } from "../../api";
import type { Exercise, Protocol } from "../../api/types";
import { Alert, Loading, MODE_LABELS } from "../../components/ui";

export default function ProtocolsPage() {
  const [list, setList] = useState<Protocol[] | null>(null);
  const [mode, setMode] = useState("short");
  const [draft, setDraft] = useState<{ name: string; exercises: Exercise[] } | null>(null);
  const [msg, setMsg] = useState<{ kind: "ok" | "error"; text: string } | null>(null);

  useEffect(() => { protocolsApi.list().then(setList).catch((e) => setMsg({ kind: "error", text: e.message })); }, []);
  useEffect(() => {
    const p = list?.find((x) => x.mode === mode);
    if (p) setDraft({ name: p.name, exercises: p.exercises.map((e) => ({ ...e })) });
  }, [list, mode]);

  if (!list || !draft) return msg ? <Alert>{msg.text}</Alert> : <Loading />;
  const upd = (i: number, k: keyof Exercise, v: string | number | boolean) =>
    setDraft({ ...draft, exercises: draft.exercises.map((e, j) => (j === i ? { ...e, [k]: v } : e)) });
  const save = async () => {
    try {
      const p = await protocolsApi.save(mode, draft);
      setList(list.map((x) => (x.mode === mode ? p : x)));
      setMsg({ kind: "ok", text: "Протокол сохранен. Изменения применяются к новым сеансам." });
    } catch (e) {
      setMsg({ kind: "error", text: (e as Error).message });
    }
  };
  return (
    <>
      <h1>Протоколы разминки</h1>
      <div className="subtitle">Наборы упражнений для режимов разминки</div>
      <div className="tabs">
        {list.map((p) => <button key={p.mode} className={p.mode === mode ? "on" : ""} onClick={() => { setMsg(null); setMode(p.mode); }}>{MODE_LABELS[p.mode]} · {p.exercises.length} упр.</button>)}
      </div>
      {msg && <Alert kind={msg.kind}>{msg.text}</Alert>}
      <div className="card">
        <div className="grid2"><div><label>Название протокола</label><input value={draft.name} onChange={(e) => setDraft({ ...draft, name: e.target.value })} /></div>
          <div><label>Минимальное выполнение обязательных упражнений</label><div className="static">задается правилом П7 в разделе «Правила допуска»</div></div></div>
        <table className="edit">
          <thead><tr><th>№</th><th>Упражнение</th><th>Инструкция по технике и темпу</th><th>Цель</th><th>Ед.</th><th>Обязательное</th><th></th></tr></thead>
          <tbody>
            {draft.exercises.map((e, i) => (
              <tr key={i}>
                <td>{i + 1}</td>
                <td><input value={e.name} onChange={(ev) => upd(i, "name", ev.target.value)} /></td>
                <td><input value={e.instruction} onChange={(ev) => upd(i, "instruction", ev.target.value)} /></td>
                <td style={{ width: 80 }}><input value={e.target_value} onChange={(ev) => upd(i, "target_value", Number(ev.target.value) || 0)} /></td>
                <td style={{ width: 90 }}><select value={e.unit} onChange={(ev) => upd(i, "unit", ev.target.value)}><option value="reps">повт.</option><option value="sec">с</option></select></td>
                <td style={{ width: 110 }}><input type="checkbox" checked={e.is_required} onChange={(ev) => upd(i, "is_required", ev.target.checked)} /></td>
                <td><button className="btn small secondary" onClick={() => setDraft({ ...draft, exercises: draft.exercises.filter((_, j) => j !== i) })}>Удалить</button></td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="actions between">
          <button className="btn secondary" onClick={() => setDraft({ ...draft, exercises: [...draft.exercises, { name: "", instruction: "", target_value: 10, unit: "reps", is_required: true }] })}>+ Добавить упражнение</button>
          <button className="btn primary" onClick={save}>Сохранить протокол</button>
        </div>
      </div>
    </>
  );
}
