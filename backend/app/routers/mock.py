from fastapi import APIRouter, File, Form, UploadFile
from pydantic import BaseModel

# TEMPORAL: todo lo de este archivo son datos inventados con la forma del contrato v2.
router = APIRouter(prefix="/api")

PRODUCTOS = [
    {"product": "Pipocas de pollo", "category": "Pipocas", "units": 274},
    {"product": "Panini", "category": "Masas", "units": 260},
    {"product": "Salchipapa", "category": "Papas Empapate", "units": 180},
    {"product": "Vaso de refresco", "category": "Refresco", "units": 152},
    {"product": "Presa de pollo", "category": "Acompañamientos", "units": 145},
    {"product": "Frappe Oreo", "category": "Frappe", "units": 119},
    {"product": "Capuchino", "category": "Caliente", "units": 40},
    {"product": "Batido de fresa", "category": "Batidos", "units": 22},
]


@router.get("/filters")
def filters():
    return {
        "products": [p["product"] for p in PRODUCTOS],
        "categories": sorted({p["category"] for p in PRODUCTOS}),
        "min_date": "2025-04-11",
        "max_date": "2026-12-15",
        "has_synthetic": False,
    }


@router.get("/kpis")
def kpis(start: str | None = None, end: str | None = None,
         category: str | None = None, product: str | None = None):
    return {
        "total_revenue": 34470,
        "total_sales": 1551,
        "avg_ticket": 22.2,
        "units_sold": 2028,
        "compare": {"revenue_change_pct": 12.5},
    }


@router.get("/top-products")
def top_products(order: str = "desc", limit: int = 10,
                 start: str | None = None, end: str | None = None,
                 category: str | None = None, product: str | None = None):
    datos = sorted(PRODUCTOS, key=lambda p: p["units"], reverse=(order == "desc"))
    return datos[:limit]


@router.get("/timeseries")
def timeseries(granularity: str = "day", start: str | None = None,
               end: str | None = None, category: str | None = None,
               product: str | None = None):
    if granularity == "month":
        periodos = ["2026-06", "2026-07", "2026-08", "2026-09", "2026-10", "2026-12"]
        ingresos = [1800, 13600, 3250, 3700, 800, 1789]
        pedidos = [80, 560, 140, 160, 30, 68]
    elif granularity == "week":
        periodos = ["2026-W36", "2026-W37", "2026-W38", "2026-W39", "2026-W40"]
        ingresos = [300, 1100, 900, 650, 400]
        pedidos = [14, 48, 40, 29, 17]
    else:
        periodos = [f"2026-07-{d:02d}" for d in range(7, 14)]
        ingresos = [1146, 2893, 2079, 2158, 2036, 0, 0]
        pedidos = [53, 100, 90, 95, 88, 0, 0]
    return [
        {"period": p, "revenue": r, "orders": o}
        for p, r, o in zip(periodos, ingresos, pedidos)
    ]


@router.get("/demand-heatmap")
def demand_heatmap(start: str | None = None, end: str | None = None,
                   category: str | None = None, product: str | None = None):
    filas = []
    for weekday in range(7):            # 0 = lunes ... 6 = domingo
        for hour in range(10, 19):
            peso_hora = max(1, 5 - abs(hour - 14))      # más fuerte a las 14:00
            peso_dia = 2 if weekday in (5, 6) else 1    # sábado y domingo
            pedidos = peso_hora * peso_dia
            filas.append({"weekday": weekday, "hour": hour,
                          "revenue": round(pedidos * 22.2, 1), "orders": pedidos})
    return filas


class ChatRequest(BaseModel):
    message: str
    history: list = []


@router.post("/chat")
def chat(req: ChatRequest):
    return {
        "answer": "(Respuesta de prueba) Todavía no estoy conectado a los datos reales.",
        "data": None,
        "chart": None,
    }


@router.get("/ml/results")
def ml_results():
    return {
        "data_note": "DATOS DE PRUEBA: estos números son inventados.",
        "target": "daily_revenue_bs",
        "metrics": {
            "baseline": {"mae": 120.0, "rmse": 180.0, "r2": 0.0},
            "random_forest": {"mae": 80.0, "rmse": 120.0, "r2": 0.55},
            "mlp": {"mae": 95.0, "rmse": 140.0, "r2": 0.42},
        },
        "feature_importance": [
            {"feature": "hour", "importance": 0.5},
            {"feature": "weekday", "importance": 0.3},
            {"feature": "is_event_day", "importance": 0.2},
        ],
        "loss_curve": {"epochs": [1, 2, 3, 4, 5],
                       "train": [0.9, 0.6, 0.45, 0.4, 0.38],
                       "val": [0.95, 0.7, 0.55, 0.5, 0.49]},
        "real_vs_predicted": [
            {"date": "2026-09-19", "real": 651, "rf": 600, "mlp": 580},
            {"date": "2026-09-20", "real": 807, "rf": 760, "mlp": 700},
        ],
        "winner": "random_forest",
    }


@router.get("/ml/forecast")
def ml_forecast(date: str = "2026-12-20", is_event_day: bool = False):
    return {"rf_prediction": 420.5, "mlp_prediction": 398.2}


@router.post("/upload")
async def upload(file: UploadFile = File(...), kind: str = Form("orders")):
    return {
        "upload_id": "mock-0001",
        "rows_received": 100,
        "rows_valid": 98,
        "rows_rejected": 2,
        "errors": ["Fila 15: monto vacío (prueba)", "Fila 60: fecha inválida (prueba)"],
    }