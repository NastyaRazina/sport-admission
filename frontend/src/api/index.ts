// Модули обращения к ресурсам серверной части (auth, sessions, loads, athletes, protocols, rules, reports, events).
import { qs, request, requestBinary } from "./client";
import type { Athlete, EventItem, Journal, Protocol, Report, Rule, SessionState, Statistics, User } from "./types";

export const authApi = {
  login: (login: string, password: string) => request<{ token: string; user: User }>("POST", "/auth/login", { login, password }),
  me: () => request<User>("GET", "/auth/me"),
};

export const sessionsApi = {
  current: () => request<{ session: SessionState | null; medical_valid_until: string; hr_history: number[] }>("GET", "/sessions/current"),
  start: () => request<SessionState>("POST", "/sessions"),
  get: (id: number) => request<SessionState>("GET", `/sessions/${id}`),
  submit: (id: number, q: Record<string, unknown>) => request<SessionState>("POST", `/sessions/${id}/questionnaire`, q),
  mode: (id: number, mode: string) => request<SessionState>("POST", `/sessions/${id}/mode`, { mode }),
  result: (id: number, exerciseId: number, fact: number) => request<SessionState>("PUT", `/sessions/${id}/exercises/${exerciseId}`, { fact_value: fact }),
  complete: (id: number) => request<SessionState>("POST", `/sessions/${id}/complete`),
  abort: (id: number) => request<SessionState>("POST", `/sessions/${id}/abort`),
  override: (id: number, new_decision: number, comment: string) => request<SessionState>("POST", `/sessions/${id}/override`, { new_decision, comment }),
  journal: (p: { date_from?: string; date_to?: string; group?: string }) => request<Journal>("GET", "/sessions" + qs(p)),
};

export const loadsApi = {
  add: (train_date: string, rpe: number | null, duration_min: number | null) =>
    request<{ id: number; load_value: number }>("POST", "/loads", { train_date, rpe, duration_min }),
  list: () => request<{ train_date: string; rpe: number; duration_min: number; load_value: number }[]>("GET", "/loads"),
};

export const athletesApi = {
  list: (group?: string, search?: string) => request<{ items: Athlete[]; groups: string[] }>("GET", "/athletes" + qs({ group, search })),
  create: (a: Partial<Athlete>) => request<{ athlete: Athlete; password: string }>("POST", "/athletes", a),
  update: (id: number, a: Partial<Athlete>) => request<Athlete>("PUT", `/athletes/${id}`, a),
  statistics: (id: number, date_from?: string, date_to?: string) =>
    request<Statistics>("GET", `/athletes/${id}/statistics` + qs({ date_from, date_to })),
};

export const protocolsApi = {
  list: () => request<Protocol[]>("GET", "/protocols"),
  save: (mode: string, p: { name: string; exercises: Protocol["exercises"] }) => request<Protocol>("PUT", `/protocols/${mode}`, p),
};

export const rulesApi = {
  list: () => request<Rule[]>("GET", "/rules"),
  save: (rules: Rule[]) => request<Rule[]>("PUT", "/rules", rules),
};

export const reportsApi = {
  build: (p: { date_from: string; date_to: string; group?: string; athlete_id?: number | null }) => request<Report>("GET", "/reports" + qs(p)),
  export: (p: { date_from: string; date_to: string; group?: string; athlete_id?: number | null; format: string }) =>
    requestBinary("/reports/export" + qs(p)),
};

export const eventsApi = {
  list: (p: { date_from: string; date_to: string; level?: string; event_type?: string }) =>
    request<{ items: EventItem[]; types: string[] }>("GET", "/events" + qs(p)),
};
