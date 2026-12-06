"""Точка входа серверной части: приложение FastAPI с роутерами REST API."""
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api.routes import athletes, auth, events, loads, protocols, reports, rules, sessions
from app.core.db import SessionLocal
from app.core.errors import AppError
from app.repositories import EventLogRepository

app = FastAPI(title="СпортДопуск API", root_path="/api")

for module in (auth, sessions, loads, athletes, protocols, rules, reports, events):
    app.include_router(module.router)


@app.exception_handler(AppError)
async def app_error(_: Request, exc: AppError):
    return JSONResponse({"detail": exc.message, "field": exc.field}, status_code=exc.status_code)


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, exc: RequestValidationError):
    field = str(exc.errors()[0]["loc"][-1]) if exc.errors() else None
    return JSONResponse({"detail": "Проверьте правильность введенных значений.", "field": field}, status_code=422)


@app.exception_handler(Exception)
async def server_error(_: Request, exc: Exception):
    db = SessionLocal()
    try:
        EventLogRepository(db).write("Ошибка сервера", f"{type(exc).__name__}; транзакция отменена", "error")
        db.commit()
    finally:
        db.close()
    return JSONResponse({"detail": "Внутренняя ошибка сервера. Повторите попытку."}, status_code=500)


@app.get("/health")
def health():
    return {"status": "ok"}
