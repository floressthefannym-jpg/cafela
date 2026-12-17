from datetime import date

from fastapi import APIRouter

from app.services import queries

router = APIRouter(prefix="/api")

# Nota: los ingresos, el mapa de calor y la serie de tiempo salen de pedidos, que no
# traen producto. Por eso category y product solo afectan a los datos de productos.


@router.get("/filters")
def filters():
    return queries.filters()


@router.get("/kpis")
def kpis(start: date | None = None, end: date | None = None,
         category: str | None = None, product: str | None = None):
    return queries.kpis(start, end, category, product)


@router.get("/top-products")
def top_products(order: str = "desc", limit: int = 10,
                 start: date | None = None, end: date | None = None,
                 category: str | None = None, product: str | None = None):
    return queries.top_products(order, limit, start, end, category, product)


@router.get("/timeseries")
def timeseries(granularity: str = "day", start: date | None = None,
               end: date | None = None, category: str | None = None,
               product: str | None = None):
    return queries.timeseries(granularity, start, end)


@router.get("/demand-heatmap")
def demand_heatmap(start: date | None = None, end: date | None = None,
                   category: str | None = None, product: str | None = None):
    return queries.demand_heatmap(start, end)