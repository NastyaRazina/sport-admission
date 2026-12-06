// UI-09 «Правила допуска» (модуль администрирования): база правил механизма логического вывода.
import React, { useEffect, useState } from "react";
import { rulesApi } from "../../api";
import type { Rule } from "../../api/types";
import { Alert, Loading } from "../../components/ui";

const PARAM: Record<string, string> = { П1: "Дата окончания действия", П2: "Температура, °C; симптомы", П3: "Боль, баллы 0–10", П4: "HI, 4–28", П5: "ΔЧСС, уд/мин", П6: "ACWR", П7: "K, %" };
const show = (v: number | null) => (v === null ? "" : String(v).replace(".", ","));
const parse = (s: string) => (s.trim() === "" ? null : Number(s.replace(",", ".")));

export default function RulesPage() {
  const [rules, setRules] = useState<Rule[] | null>(null);
  const [text, setText] = useState<Record<string, [string, string]>>({});
  const [msg, setMsg] = useState<{ kind: "ok" | "error"; text: string } | null>(null);
  const init = (r: Rule[]) => {
    setRules(r);
    setText(Object.fromEntries(r.map((x) => [x.code, [show(x.warn_threshold), show(x.deny_threshold)]])));
  };
  useEffect(() => { rulesApi.list().then(init).catch((e) => setMsg({ kind: "error", text: e.message })); }, []);
  if (!rules) return msg ? <Alert>{msg.text}</Alert> : <Loading />;
  const save = async () => {
    const payload = rules.map((r) => ({ ...r, warn_threshold: parse(text[r.code][0]), deny_threshold: parse(text[r.code][1]) }));
    if (payload.some((r) => Number.isNaN(r.warn_threshold) || Number.isNaN(r.deny_threshold)))
      return setMsg({ kind: "error", text: "Пороговые значения должны быть числами." });
    try {
      init(await rulesApi.save(payload));
      setMsg({ kind: "ok", text: "Правила сохранены. Изменения применяются к новым сеансам допуска." });
    } catch (e) {
      setMsg({ kind: "error", text: (e as Error).message });
    }
  };
  const op = (r: Rule) => (r.operator === "date" ? "дата" : r.operator);
  return (
    <>
      <h1>Правила допуска</h1>
      <div className="subtitle">База правил механизма логического вывода. Итоговое решение — наиболее строгий результат среди включенных правил.</div>
      {msg && <Alert kind={msg.kind}>{msg.text}</Alert>}
      <div className="card">
        <table className="edit">
          <thead><tr><th>Код</th><th>Правило</th><th>Показатель</th><th>Оператор</th><th>Порог ограничения</th><th>Порог запрета</th><th>Включено</th></tr></thead>
          <tbody>
            {rules.map((r) => (
              <tr key={r.code}>
                <td><b>{r.code}</b></td><td>{r.name}</td><td>{PARAM[r.code]}</td><td>{op(r)}</td>
                <td style={{ width: 150 }}>{r.operator === "date" || r.code === "П2" || r.code === "П7" ? <div className="static">—</div> :
                  <input value={text[r.code][0]} onChange={(e) => setText({ ...text, [r.code]: [e.target.value, text[r.code][1]] })} />}</td>
                <td style={{ width: 170 }}>{r.operator === "date" ? <div className="static">дата &lt; сегодня</div> : ["П5", "П6"].includes(r.code) ? <div className="static">—</div> :
                  <input value={text[r.code][1]} onChange={(e) => setText({ ...text, [r.code]: [text[r.code][0], e.target.value] })} />}</td>
                <td><label className="switch"><input type="checkbox" checked={r.is_enabled} onChange={(e) => setRules(rules.map((x) => (x.code === r.code ? { ...x, is_enabled: e.target.checked } : x)))} /><span /></label></td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="hint">Порог запрета должен быть строже порога ограничения. Для П2 запрет наступает также при отмеченных симптомах.</div>
        <div className="actions"><button className="btn primary" onClick={save}>Сохранить изменения</button></div>
      </div>
    </>
  );
}
