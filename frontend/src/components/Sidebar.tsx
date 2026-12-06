// Боковое меню: пункты для обеих ролей, в конце — группа «Администрирование» (только тренер).
import React from "react";
import { useAuth } from "../hooks/useAuth";

interface Item { title: string; path: string }

export default function Sidebar({ route }: { route: string }) {
  const { user, logout } = useAuth();
  const common: Item[] = [{ title: "Журнал допусков", path: "/journal" }, { title: "Справка", path: "/help" }];
  const athlete: Item[] = [{ title: "Пройти допуск", path: "/admission" }];
  const admin: Item[] = [
    { title: "Спортсмены", path: "/athletes" },
    { title: "Протоколы разминки", path: "/protocols" },
    { title: "Правила допуска", path: "/rules" },
    { title: "Отчеты", path: "/reports" },
    { title: "Журнал событий", path: "/events" },
  ];
  const active = (p: string) => (route === p || route.startsWith(p + "/") ? "on" : "");
  const link = (i: Item) => <a key={i.path} href={"#" + i.path} className={active(i.path)}>{i.title}</a>;
  return (
    <aside className="sidebar">
      <nav>
        {common.map(link)}
        {user?.role === "athlete" && athlete.map(link)}
        {user?.role === "coach" && (
          <>
            <div className="nav-group">Администрирование</div>
            {admin.map(link)}
          </>
        )}
      </nav>
      <div className="sidebar-user">
        <div className="name">{user?.full_name}</div>
        <div className="role">{user?.role === "coach" ? "тренер" : `спортсмен, группа ${user?.group_name ?? ""}`}</div>
        <button className="link" onClick={logout}>Выйти</button>
      </div>
    </aside>
  );
}
