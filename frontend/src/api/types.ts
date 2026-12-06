export type Role = "athlete" | "coach";

export interface User {
  id: number;
  login: string;
  full_name: string;
  role: Role;
  athlete_id: number | null;
  group_name: string | null;
}

export interface Reason {
  rule_code: string;
  actual_value: string | null;
  outcome: "ok" | "warn" | "deny" | "nodata";
  message: string;
}

export interface Exercise {
  id?: number;
  order_no?: number;
  name: string;
  instruction: string;
  target_value: number;
  unit: "reps" | "sec";
  is_required: boolean;
  fact_value?: number | null;
}

export interface SessionState {
  id: number;
  status: "questionnaire" | "warmup" | "finished" | "aborted";
  athlete_id: number;
  athlete_name: string;
  group_name: string;
  medical_valid_until: string;
  started_at: string;
  finished_at: string | null;
  hooper_index: number | null;
  readiness_index: number | null;
  hr_delta: number | null;
  acwr: number | null;
  warmup_completion: number | null;
  auto_decision: number | null;
  final_decision: number | null;
  decision_label: string | null;
  overridden: boolean;
  main_reason: string;
  reasons: Reason[];
  overrides: { old_decision: number; new_decision: number; comment: string; created_at: string }[];
  questionnaire: Record<string, number | string | boolean | null> | null;
  protocol: { mode: string; name: string; mode_label: string; exercises: Exercise[] } | null;
  recommended_mode: string | null;
  completion: number | null;
}

export interface Journal {
  items: SessionState[];
  not_passed: { athlete_id: number; athlete_name: string }[];
  groups: string[];
}

export interface Athlete {
  id: number;
  full_name: string;
  login: string;
  is_active: boolean;
  birth_date: string;
  sport: string;
  group_name: string;
  medical_valid_until: string;
  medical_expired: boolean;
}

export interface Protocol {
  id: number;
  mode: string;
  name: string;
  description: string | null;
  is_active: boolean;
  exercises: Exercise[];
}

export interface Rule {
  code: string;
  name: string;
  operator: string;
  warn_threshold: number | null;
  deny_threshold: number | null;
  is_enabled: boolean;
}

export interface Report {
  date_from: string;
  date_to: string;
  rows: { athlete_id: number; full_name: string; group: string; sessions: number; admitted: number; limited: number; denied: number; share: number | null }[];
  causes: { rule_code: string; title: string; count: number }[];
}

export interface Statistics {
  athlete: Athlete;
  sessions: number;
  admitted: number;
  limited: number;
  denied: number;
  avg_readiness: number | null;
  hr_norm: number | null;
  readiness: { date: string; value: number }[];
  acwr: { date: string; value: number }[];
  date_from: string;
  date_to: string;
}

export interface EventItem {
  created_at: string;
  user: string | null;
  event_type: string;
  level: "info" | "warning" | "error";
  message: string;
}
