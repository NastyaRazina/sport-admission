// Повторно используемые элементы интерфейса: бейдж решения, шкала оценок, сообщения, график.
import React from "react";

export const DECISIONS = ["Допущен", "Допущен с ограничением", "Не допущен"];
export const DECISION_CLASS = ["ok", "warn", "deny"];
export const MODE_LABELS: Record<string, string> = { standard: "Стандартная", short: "Сокращенная", rehab: "Реабилитационная" };
export const UNIT: Record<string, string> = { reps: "повт.", sec: "с" };

export const num = (v: number | null | undefined, d = 1) => (v === null || v === undefined ? "—" : v.toFixed(d).replace(".", ","));
export const dmy = (iso: string) => {
  const d = new Date(iso.length === 10 ? iso + "T00:00:00" : iso);
  return d.toLocaleDateString("ru-RU");
};
export const hm = (iso: string) => new Date(iso).toLocaleTimeString("ru-RU", { hour: "2-digit", minute: "2-digit" });
export const todayIso = () => {
  const d = new Date();
  return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
};
export const shiftIso = (iso: string, days: number) => {
  const d = new Date(iso + "T12:00:00");
  d.setDate(d.getDate() + days);
  return d.toISOString().slice(0, 10);
};

export function DecisionBadge({ level, star }: { level: number | null; star?: boolean }) {
  if (level === null || level === undefined) return <span className="badge muted">Не завершен</span>;
  return <span className={"badge " + DECISION_CLASS[level]}>{DECISIONS[level]}{star ? "*" : ""}</span>;
}

export function OutcomeBadge({ outcome }: { outcome: string }) {
  const map: Record<string, [string, string]> = { ok: ["ok", "норма"], warn: ["warn", "ограничение"], deny: ["deny", "запрет"], nodata: ["muted", "нет данных"] };
  const [c, t] = map[outcome] || ["muted", outcome];
  return <span className={"badge " + c}>{t}</span>;
}

export function ScoreScale({ value, onChange, from = 1, to = 7 }: { value: number | null; onChange: (v: number) => void; from?: number; to?: number }) {
  const items = [];
  for (let i = from; i <= to; i++) items.push(i);
  return (
    <div className="scale">
      {items.map((i) => (
        <button type="button" key={i} className={value === i ? "on" : ""} onClick={() => onChange(i)}>{i}</button>
      ))}
    </div>
  );
}

export function FieldError({ text }: { text?: string | null }) {
  return text ? <div className="field-error">{text}</div> : null;
}

export function Alert({ kind = "error", children }: { kind?: "error" | "info" | "warn" | "ok"; children: React.ReactNode }) {
  return <div className={"alert " + kind}>{children}</div>;
}

export function Loading() {
  return <div className="loading">Загрузка…</div>;
}

export function LineChart({ points, min, max, band, threshold, height = 200 }: {
  points: { date: string; value: number }[]; min: number; max: number; band?: [number, number]; threshold?: number; height?: number;
}) {
  const w = 560, h = height, l = 44, r = 12, t = 12, b = 26;
  if (!points.length) return <div className="muted-text">Нет данных за период</div>;
  const x = (i: number) => l + (points.length === 1 ? 0 : (i * (w - l - r)) / (points.length - 1));
  const y = (v: number) => t + ((max - v) / (max - min)) * (h - t - b);
  const ticks = [min, (min + max) / 2, max];
  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="chart">
      {band && <rect x={l} y={y(band[1])} width={w - l - r} height={y(band[0]) - y(band[1])} fill="#E6F7EE" />}
      {ticks.map((v) => (
        <g key={v}>
          <line x1={l} x2={w - r} y1={y(v)} y2={y(v)} stroke="#E3E8EE" />
          <text x={l - 6} y={y(v) + 4} textAnchor="end" fontSize="11" fill="#66727F">{num(v, v % 1 ? 1 : 0)}</text>
        </g>
      ))}
      {threshold !== undefined && (
        <g>
          <line x1={l} x2={w - r} y1={y(threshold)} y2={y(threshold)} stroke="#EE3F58" strokeDasharray="5 4" />
          <text x={l + 6} y={y(threshold) - 5} fontSize="11" fill="#EE3F58">порог {num(threshold, 2)}</text>
        </g>
      )}
      <polyline fill="none" stroke="#0D4CD3" strokeWidth="2.2" points={points.map((p, i) => `${x(i)},${y(p.value)}`).join(" ")} />
      {points.map((p, i) => <circle key={i} cx={x(i)} cy={y(p.value)} r="2.8" fill="#0D4CD3" />)}
      <text x={l} y={h - 6} fontSize="11" fill="#66727F">{dmy(points[0].date).slice(0, 5)}</text>
      <text x={w - r} y={h - 6} fontSize="11" fill="#66727F" textAnchor="end">{dmy(points[points.length - 1].date).slice(0, 5)}</text>
    </svg>
  );
}
