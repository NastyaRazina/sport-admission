"""Статистика спортсмена и отчеты о допусках с экспортом в CSV и PDF."""
import csv
import io
import os
from collections import Counter
from datetime import date

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from app.core.errors import ValidationFailed
from app.models import Athlete
from app.repositories import AthleteRepository, LoadRepository, SessionRepository

FONT_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "fonts")
RULE_TITLES = {"П1": "мед. допуск", "П2": "заболевание", "П3": "боль", "П4": "индекс Хупера", "П5": "ЧСС покоя",
               "П6": "ACWR", "П7": "разминка"}


def check_period(date_from: date, date_to: date) -> None:
    if date_from > date_to:
        raise ValidationFailed("Дата начала не может быть позже даты окончания.", "date_from")


class ReportService:
    def __init__(self, db: Session):
        self.db = db
        self.sessions = SessionRepository(db)
        self.athletes = AthleteRepository(db)
        self.loads = LoadRepository(db)

    def build_report(self, coach_id: int, date_from: date, date_to: date, group: str | None = None,
                     athlete_id: int | None = None) -> dict:
        check_period(date_from, date_to)
        athletes = [a for a in self.athletes.list(coach_id, group) if athlete_id in (None, a.id)]
        sessions = [s for s in self.sessions.journal([a.id for a in athletes], date_from, date_to)
                    if s.status == "finished" and s.final_decision is not None]
        rows, causes = [], Counter()
        for a in athletes:
            own = [s for s in sessions if s.athlete_id == a.id]
            c = Counter(s.final_decision for s in own)
            n = len(own)
            rows.append({"athlete_id": a.id, "full_name": a.user.full_name, "group": a.group_name, "sessions": n,
                         "admitted": c[0], "limited": c[1], "denied": c[2],
                         "share": round(c[0] / n * 100, 1) if n else None})
            for s in own:
                for r in s.reasons:
                    if r.outcome in ("warn", "deny"):
                        causes[r.rule_code] += 1
        return {"date_from": date_from.isoformat(), "date_to": date_to.isoformat(), "rows": rows,
                "causes": [{"rule_code": k, "title": RULE_TITLES.get(k, k), "count": v} for k, v in sorted(causes.items(), key=lambda x: -x[1])]}

    @staticmethod
    def to_csv(report: dict) -> bytes:
        buf = io.StringIO()
        w = csv.writer(buf, delimiter=";")
        w.writerow(["Спортсмен", "Группа", "Сеансов", "Допущен", "С ограничением", "Не допущен", "Доля полного допуска, %"])
        for r in report["rows"]:
            w.writerow([r["full_name"], r["group"], r["sessions"], r["admitted"], r["limited"], r["denied"],
                        "" if r["share"] is None else str(r["share"]).replace(".", ",")])
        return ("﻿" + buf.getvalue()).encode("utf-8")

    @staticmethod
    def to_pdf(report: dict) -> bytes:
        if "DejaVu" not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont("DejaVu", os.path.join(FONT_DIR, "DejaVuSans.ttf")))
            pdfmetrics.registerFont(TTFont("DejaVu-Bold", os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf")))
        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=36, rightMargin=36, topMargin=36, bottomMargin=36)
        h = ParagraphStyle("h", fontName="DejaVu-Bold", fontSize=14, spaceAfter=8)
        p = ParagraphStyle("p", fontName="DejaVu", fontSize=10)
        d1, d2 = date.fromisoformat(report["date_from"]), date.fromisoformat(report["date_to"])
        data = [["Спортсмен", "Группа", "Сеансов", "Допущен", "С ограничением", "Не допущен", "Доля полного допуска"]]
        for r in report["rows"]:
            data.append([r["full_name"], r["group"], r["sessions"], r["admitted"], r["limited"], r["denied"],
                         "—" if r["share"] is None else f"{r['share']:.1f} %".replace(".", ",")])
        t = Table(data, repeatRows=1)
        t.setStyle(TableStyle([("FONT", (0, 0), (-1, -1), "DejaVu", 9), ("FONT", (0, 0), (-1, 0), "DejaVu-Bold", 9),
                               ("GRID", (0, 0), (-1, -1), 0.5, colors.grey), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EDF2FE"))]))
        causes = ", ".join(f"{c['rule_code']} ({c['title']}) – {c['count']}" for c in report["causes"]) or "нет"
        doc.build([Paragraph(f"Отчет о допусках за период {d1:%d.%m.%Y}–{d2:%d.%m.%Y}", h), t, Spacer(1, 10),
                   Paragraph(f"Причины ограничений и отказов: {causes}", p)])
        return buf.getvalue()

    def athlete_statistics(self, a: Athlete, date_from: date, date_to: date) -> dict:
        check_period(date_from, date_to)
        sessions = [s for s in self.sessions.journal([a.id], date_from, date_to) if s.status == "finished"]
        sessions.sort(key=lambda s: s.started_at)
        c = Counter(s.final_decision for s in sessions)
        hist = self.sessions.hr_history(a.id, before_session=-1)
        r_values = [float(s.readiness_index) for s in sessions if s.readiness_index is not None]
        return {
            "sessions": len(sessions), "admitted": c[0], "limited": c[1], "denied": c[2],
            "avg_readiness": round(sum(r_values) / len(r_values), 1) if r_values else None,
            "hr_norm": round(sum(hist[:7]) / len(hist[:7]), 1) if len(hist) >= 3 else None,
            "readiness": [{"date": s.started_at.date().isoformat(), "value": float(s.readiness_index)} for s in sessions if s.readiness_index is not None],
            "acwr": [{"date": s.started_at.date().isoformat(), "value": float(s.acwr)} for s in sessions if s.acwr is not None],
        }
