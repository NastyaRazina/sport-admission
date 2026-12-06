// Корневой компонент: проверка входа, выбор экранной формы по маршруту и роли пользователя.
import React from "react";
import AppShell from "./components/AppShell";
import { Loading } from "./components/ui";
import { useAuth } from "./hooks/useAuth";
import { go, useRoute } from "./hooks/useRoute";
import LoginPage from "./pages/LoginPage";
import JournalPage from "./pages/JournalPage";
import HelpPage from "./pages/HelpPage";
import QuestionnairePage from "./pages/athlete/QuestionnairePage";
import WarmupPage from "./pages/athlete/WarmupPage";
import ResultPage from "./pages/athlete/ResultPage";
import AthletesPage from "./pages/coach/AthletesPage";
import AthleteCardPage from "./pages/coach/AthleteCardPage";
import ProtocolsPage from "./pages/coach/ProtocolsPage";
import RulesPage from "./pages/coach/RulesPage";
import ReportsPage from "./pages/coach/ReportsPage";
import EventsPage from "./pages/coach/EventsPage";

type Page = { pattern: RegExp; role?: "athlete" | "coach"; render: (m: RegExpMatchArray) => React.ReactNode };

const PAGES: Page[] = [
  { pattern: /^\/admission$/, role: "athlete", render: () => <QuestionnairePage /> },
  { pattern: /^\/admission\/warmup$/, role: "athlete", render: () => <WarmupPage /> },
  { pattern: /^\/admission\/result\/(\d+)$/, render: (m) => <ResultPage id={Number(m[1])} /> },
  { pattern: /^\/journal$/, render: () => <JournalPage /> },
  { pattern: /^\/help$/, render: () => <HelpPage /> },
  { pattern: /^\/athletes$/, role: "coach", render: () => <AthletesPage /> },
  { pattern: /^\/athletes\/(\d+)$/, role: "coach", render: (m) => <AthleteCardPage id={Number(m[1])} /> },
  { pattern: /^\/protocols$/, role: "coach", render: () => <ProtocolsPage /> },
  { pattern: /^\/rules$/, role: "coach", render: () => <RulesPage /> },
  { pattern: /^\/reports$/, role: "coach", render: () => <ReportsPage /> },
  { pattern: /^\/events$/, role: "coach", render: () => <EventsPage /> },
];

export default function App() {
  const { user, ready } = useAuth();
  const route = useRoute();
  if (!ready) return <Loading />;
  if (!user) {
    if (route !== "/login") go("/login");
    return <LoginPage />;
  }
  const home = user.role === "athlete" ? "/admission" : "/journal";
  for (const p of PAGES) {
    const m = route.match(p.pattern);
    if (m && (!p.role || p.role === user.role)) {
      return <AppShell route={route}>{p.render(m)}</AppShell>;
    }
  }
  go(home);
  return <Loading />;
}
