import json
from datetime import date as Fecha
from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import JSONResponse

router = APIRouter(prefix="/api")

# backend/app/routers/ml.py  ->  subimos 3 niveles hasta la carpeta raíz "cafela"
RESULTADOS = Path(__file__).resolve().parents[3] / "ml" / "reports" / "results.json"
PRONOSTICOS = RESULTADOS.with_name("forecast.json")


@router.get("/ml/forecast")
def ml_forecast(date: Fecha, is_event_day: bool = False):
    """Lee el pronóstico diario ya calculado por ml/src/generate_forecast.py."""
    if not PRONOSTICOS.exists():
        return JSONResponse(status_code=404, content={
            "error": "Todavía no existe ml/reports/forecast.json"})
    datos = json.loads(PRONOSTICOS.read_text(encoding="utf-8"))
    dia = datos["forecasts"].get(date.isoformat())
    if dia is None:
        return JSONResponse(status_code=404, content={
            "error": f"Solo hay pronósticos del {datos['desde']} al {datos['hasta']}"})
    return dia["true" if is_event_day else "false"]


@router.get("/ml/results")
def ml_results():
    """Devuelve tal cual el archivo results.json que genera Persona C."""
    if not RESULTADOS.exists():
        return JSONResponse(status_code=404, content={
            "error": "Todavía no existe ml/reports/results.json"})
    return json.loads(RESULTADOS.read_text(encoding="utf-8"))