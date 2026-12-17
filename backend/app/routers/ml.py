import json
from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import JSONResponse

router = APIRouter(prefix="/api")

# backend/app/routers/ml.py  ->  subimos 3 niveles hasta la carpeta raíz "cafela"
RESULTADOS = Path(__file__).resolve().parents[3] / "ml" / "reports" / "results.json"


@router.get("/ml/results")
def ml_results():
    """Devuelve tal cual el archivo results.json que genera Persona C."""
    if not RESULTADOS.exists():
        return JSONResponse(status_code=404, content={
            "error": "Todavía no existe ml/reports/results.json"})
    return json.loads(RESULTADOS.read_text(encoding="utf-8"))