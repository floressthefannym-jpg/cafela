from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.db import get_engine
from app.routers import chat, dashboard, ml, upload

app = FastAPI(title="Cafela API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload.router)
app.include_router(dashboard.router)
app.include_router(ml.router)
app.include_router(chat.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/health/db")
def health_db():
    with get_engine().connect() as conn:
        n = conn.execute(text("select count(*) from orders")).scalar()
    return {"status": "ok", "orders_rows": n}