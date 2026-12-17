import json
from datetime import date, timedelta

import pandas as pd
from sqlalchemy import text

from app.db import get_engine


# Días con datos incompletos: no cuentan en el dashboard ni en el chatbot.
DIA_INCOMPLETO = date(2026, 12, 15)


def a_json(df):
    """Convierte una tabla de Pandas en una lista de diccionarios que JSON entiende."""
    return json.loads(df.to_json(orient="records"))


def _leer(sql, params=None):
    with get_engine().connect() as conn:
        return pd.read_sql(text(sql), conn, params=params or {})


def get_orders_df(start=None, end=None, solo_completados=True):
    """Pedidos reales. Por defecto solo los 'Completado' (los que cuentan como venta)."""
    sql = ("select order_id, ordered_at, sale_date, hour, status, total_amount, discount, "
           "amount_paid, payment_method, branch, is_synthetic from orders where sale_date <> :incompleto")
    params = {"incompleto": DIA_INCOMPLETO}
    if solo_completados:
        sql += " and status = 'Completado'"
    if start:
        sql += " and sale_date >= :start"
        params["start"] = start
    if end:
        sql += " and sale_date <= :end"
        params["end"] = end
    df = _leer(sql, params)
    for c in ["total_amount", "discount", "amount_paid"]:
        df[c] = df[c].astype(float)
    df["ordered_at"] = pd.to_datetime(df["ordered_at"])
    return df


def get_products_df(start=None, end=None, category=None, product=None):
    """Unidades vendidas por producto y por mes (no hay datos por día)."""
    sql = "select period_start, category, product, units from product_monthly where 1=1"
    params = {}
    if start:
        sql += " and period_start >= date_trunc('month', cast(:start as date))"
        params["start"] = start
    if end:
        sql += " and period_start <= :end"
        params["end"] = end
    if category:
        sql += " and category = :category"
        params["category"] = category
    if product:
        sql += " and product = :product"
        params["product"] = product
    return _leer(sql, params)


def filters():
    with get_engine().connect() as conn:
        productos = [r[0] for r in conn.execute(
            text("select distinct product from product_monthly order by 1"))]
        categorias = [r[0] for r in conn.execute(
            text("select distinct category from product_monthly order by 1"))]
        fmin, fmax, sintetico = conn.execute(text(
            "select min(sale_date), max(sale_date), coalesce(bool_or(is_synthetic), false) "
            "from orders where sale_date <> :incompleto"),
            {"incompleto": DIA_INCOMPLETO}).one()
    return {
        "products": productos,
        "categories": categorias,
        "min_date": str(fmin) if fmin else None,
        "max_date": str(fmax) if fmax else None,
        "has_synthetic": bool(sintetico),
    }


def kpis(start=None, end=None, category=None, product=None):
    pedidos = get_orders_df(start, end)
    ingresos = float(pedidos["total_amount"].sum())
    n = len(pedidos)

    productos = get_products_df(start, end, category, product)
    unidades = int(productos["units"].sum()) if len(productos) else None

    cambio = None  # solo se puede comparar si el usuario eligió un período completo
    if start and end:
        largo = (end - start).days + 1
        fin_ant = start - timedelta(days=1)
        ini_ant = fin_ant - timedelta(days=largo - 1)
        anterior = float(get_orders_df(ini_ant, fin_ant)["total_amount"].sum())
        if anterior > 0:
            cambio = round((ingresos - anterior) / anterior * 100, 1)

    return {
        "total_revenue": round(ingresos, 2),
        "total_sales": n,
        "avg_ticket": round(ingresos / n, 1) if n else 0,
        "units_sold": unidades,
        "compare": {"revenue_change_pct": cambio},
    }


def top_products(order="desc", limit=10, start=None, end=None, category=None, product=None):
    df = get_products_df(start, end, category, product)
    if df.empty:
        return []
    g = df.groupby(["product", "category"], as_index=False)["units"].sum()
    g = g.sort_values("units", ascending=(order == "asc")).head(limit)
    return a_json(g)


def timeseries(granularity="day", start=None, end=None):
    df = get_orders_df(start, end)
    if df.empty:
        return []
    fecha = pd.to_datetime(df["sale_date"])
    if granularity == "month":
        periodo = fecha.dt.strftime("%Y-%m")
    elif granularity == "week":
        iso = fecha.dt.isocalendar()
        periodo = iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)
    else:
        periodo = fecha.dt.strftime("%Y-%m-%d")
    g = (df.assign(period=periodo).groupby("period")
           .agg(revenue=("total_amount", "sum"), orders=("order_id", "count"))
           .reset_index().sort_values("period"))
    g["revenue"] = g["revenue"].round(1)
    return a_json(g)


def demand_heatmap(start=None, end=None):
    df = get_orders_df(start, end)
    if df.empty:
        return []
    df["weekday"] = df["ordered_at"].dt.dayofweek  # 0 = lunes ... 6 = domingo
    g = (df.groupby(["weekday", "hour"])
           .agg(revenue=("total_amount", "sum"), orders=("order_id", "count"))
           .reset_index())
    g["revenue"] = g["revenue"].round(1)
    return a_json(g)