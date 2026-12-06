// UI-00 «Вход в систему».
import React, { useState } from "react";
import { useAuth } from "../hooks/useAuth";
import { go } from "../hooks/useRoute";
import { Alert } from "../components/ui";

export default function LoginPage() {
  const { login } = useAuth();
  const [form, setForm] = useState({ login: "", password: "" });
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.login.trim() || !form.password) {
      setError("Введите логин и пароль.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const user = await login(form.login.trim(), form.password);
      go(user.role === "athlete" ? "/admission" : "/journal");
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="login-page">
      <form className="login-card" onSubmit={submit}>
        <div className="logo big"><span className="logo-mark">С</span>СпортДопуск</div>
        <div className="muted-text">Вход в систему контроля допуска спортсменов к тренировочному процессу</div>
        <label>Логин</label>
        <input value={form.login} onChange={(e) => setForm({ ...form, login: e.target.value })} autoComplete="username" />
        <label>Пароль</label>
        <input type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} autoComplete="current-password" />
        {error && <Alert>{error}</Alert>}
        <button className="btn primary wide" disabled={busy}>{busy ? "Вход…" : "Войти"}</button>
        <div className="hint">Учетные записи спортсменов создает тренер. После 5 неудачных попыток вход блокируется на 10 минут.</div>
      </form>
    </div>
  );
}
