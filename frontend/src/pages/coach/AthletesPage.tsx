// UI-06 «Спортсмены» (модуль администрирования): база спортсменов тренера.
import React, { useEffect, useState } from "react";
import { athletesApi } from "../../api";
import type { Athlete } from "../../api/types";
import { Alert, FieldError, Loading, dmy } from "../../components/ui";
import { go } from "../../hooks/useRoute";

const EMPTY = { full_name: "", login: "", birth_date: "", sport: "Волейбол", group_name: "Женская сборная", medical_valid_until: "", is_active: true };

function AthleteForm({ initial, onDone }: { initial?: Athlete; onDone: (msg?: string) => void }) {
  const [f, setF] = useState<typeof EMPTY>(initial ? { ...EMPTY, ...initial } : EMPTY);
  const [err, setErr] = useState<string | null>(null);
  const set = (k: string, v: string | boolean) => setF({ ...f, [k]: v });
  const save = async () => {
    if (!f.full_name.trim() || !f.login.trim() || !f.birth_date || !f.medical_valid_until) return setErr("Заполните все поля формы.");
    try {
      if (initial) {
        await athletesApi.update(initial.id, f);
        onDone("Изменения сохранены.");
      } else {
        const r = await athletesApi.create(f);
        onDone(`Спортсмен добавлен. Логин: ${r.athlete.login}, пароль: ${r.password} — передайте его спортсмену, повторно он не показывается.`);
      }
    } catch (e) {
      setErr((e as Error).message);
    }
  };
  return (
    <div className="card highlight">
      <h3>{initial ? "Изменение данных спортсмена" : "Новый спортсмен"}</h3>
      <div className="grid4">
        <div><label>ФИО</label><input value={f.full_name} onChange={(e) => set("full_name", e.target.value)} /></div>
        <div><label>Логин</label><input value={f.login} disabled={!!initial} onChange={(e) => set("login", e.target.value)} /></div>
        <div><label>Дата рождения</label><input type="date" value={f.birth_date} onChange={(e) => set("birth_date", e.target.value)} /></div>
        <div><label>Мед. допуск действует до</label><input type="date" value={f.medical_valid_until} onChange={(e) => set("medical_valid_until", e.target.value)} /></div>
        <div><label>Вид спорта</label><input value={f.sport} onChange={(e) => set("sport", e.target.value)} /></div>
        <div><label>Группа</label><input value={f.group_name} onChange={(e) => set("group_name", e.target.value)} /></div>
        {initial && <div><label>Учетная запись</label><select value={f.is_active ? "1" : "0"} onChange={(e) => set("is_active", e.target.value === "1")}><option value="1">активна</option><option value="0">заблокирована</option></select></div>}
      </div>
      <FieldError text={err} />
      <div className="actions"><button className="btn secondary" onClick={() => onDone()}>Отмена</button><button className="btn primary" onClick={save}>Сохранить</button></div>
    </div>
  );
}

export default function AthletesPage() {
  const [data, setData] = useState<{ items: Athlete[]; groups: string[] } | null>(null);
  const [group, setGroup] = useState("");
  const [search, setSearch] = useState("");
  const [form, setForm] = useState<Athlete | "new" | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const load = () => { athletesApi.list(group, search).then(setData).catch((e) => setError(e.message)); };
  useEffect(load, [group, search]);
  if (!data) return error ? <Alert>{error}</Alert> : <Loading />;
  return (
    <>
      <h1>Спортсмены</h1>
      <div className="subtitle">База спортсменов тренера · {data.items.length} чел.</div>
      <div className="filters">
        <div style={{ width: 320 }}><label>Поиск по ФИО</label><input value={search} placeholder="Введите часть фамилии" onChange={(e) => setSearch(e.target.value)} /></div>
        <div><label>Группа</label><select value={group} onChange={(e) => setGroup(e.target.value)}><option value="">Все</option>{data.groups.map((g) => <option key={g}>{g}</option>)}</select></div>
        <div className="grow right"><button className="btn primary" onClick={() => { setMsg(null); setForm("new"); }}>Добавить спортсмена</button></div>
      </div>
      {msg && <Alert kind="ok">{msg}</Alert>}
      {form && <AthleteForm initial={form === "new" ? undefined : form} onDone={(m) => { setForm(null); if (m) { setMsg(m); load(); } }} />}
      <div className="card">
        <table>
          <thead><tr><th>ФИО</th><th>Группа</th><th>Вид спорта</th><th>Медицинский допуск</th><th>Учетная запись</th><th></th></tr></thead>
          <tbody>
            {data.items.map((a) => (
              <tr key={a.id}>
                <td><b>{a.full_name}</b></td><td>{a.group_name}</td><td>{a.sport}</td>
                <td><span className={"badge " + (a.medical_expired ? "deny" : "ok")}>до {dmy(a.medical_valid_until)}</span></td>
                <td>{a.is_active ? "активна" : "заблокирована"}</td>
                <td className="nowrap"><button className="btn small secondary" onClick={() => go(`/athletes/${a.id}`)}>Карточка</button> <button className="btn small secondary" onClick={() => { setMsg(null); setForm(a); }}>Изменить</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
