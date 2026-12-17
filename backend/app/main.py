from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.db import get_engine
from app.routers import mock, upload

app = FastAPI(title="Cafela API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# El router real va ANTES del de prueba: si hay dos rutas iguales, gana la primera.
app.include_router(upload.router)
app.include_router(mock.router)  # TEMPORAL: se quita cuando haya endpoints reales


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/health/db")
def health_db():
    with get_engine().connect() as conn:
        n = conn.execute(text("select count(*) from orders")).scalar()
    return {"status": "ok", "orders_rows": n}