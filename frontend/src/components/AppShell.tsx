// Каркас страницы: шапка, боковое меню (Sidebar) и область экранной формы.
import React from "react";
import Sidebar from "./Sidebar";

export default function AppShell({ route, children }: { route: string; children: React.ReactNode }) {
  return (
    <div className="app">
      <header className="topbar">
        <div className="logo"><span className="logo-mark">С</span>СпортДопуск</div>
        <div className="topbar-sub">Контроль допуска спортсменов к тренировочному процессу</div>
      </header>
      <div className="body">
        <Sidebar route={route} />
        <main className="content">{children}</main>
      </div>
    </div>
  );
}
