import pandas as pd
from fastapi import APIRouter, File, Form, UploadFile
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.db import get_engine
from app.services.cleaning import limpiar_pedidos, limpiar_productos

router = APIRouter(prefix="/api")


@router.post("/upload")
async def upload(file: UploadFile = File(...), kind: str = Form("orders")):
    if kind not in ("orders", "products_monthly"):
        return JSONResponse(status_code=400,
                            content={"error": "kind debe ser 'orders' o 'products_monthly'"})

    contenido = await file.read()
    try:
        if kind == "orders":
            df, errores, recibidas = limpiar_pedidos(contenido)
        else:
            df, errores, recibidas = limpiar_productos(contenido)
    except ValueError as e:
        return JSONResponse(status_code=400, content={"error": str(e)})

    # Python puro (sin NaN ni tipos de numpy) para que la base de datos los acepte
    registros = df.astype(object).where(pd.notna(df), None).to_dict("records")
    tabla = "orders" if kind == "orders" else "product_monthly"

    with get_engine().begin() as conn:  # begin() = todo o nada
        upload_id = str(conn.execute(
            text("insert into uploads (filename, kind, rows_valid, rows_rejected) "
                 "values (:f, :k, :v, :r) returning upload_id"),
            {"f": file.filename, "k": kind, "v": len(registros),
             "r": recibidas - len(registros)},
        ).scalar())

        for r in registros:
            r["upload_id"] = upload_id

        antes = conn.execute(text(f"select count(*) from {tabla}")).scalar()
        if registros and kind == "orders":
            for r in registros:
                r["ordered_at"] = r["ordered_at"].to_pydatetime()
            conn.execute(text(
                "insert into orders (order_id, ordered_at, sale_date, hour, status, "
                "total_amount, discount, amount_paid, payment_method, branch, upload_id) "
                "values (:order_id, :ordered_at, :sale_date, :hour, :status, :total_amount, "
                ":discount, :amount_paid, :payment_method, :branch, cast(:upload_id as uuid)) "
                "on conflict (order_id) do nothing"), registros)
        elif registros:
            # Si ese mes ya estaba cargado, se reemplaza para no duplicar
            conn.execute(text("delete from product_monthly where period_start = :p"),
                         {"p": registros[0]["period_start"]})
            conn.execute(text(
                "insert into product_monthly (period_start, category, product, units, upload_id) "
                "values (:period_start, :category, :product, :units, cast(:upload_id as uuid))"),
                registros)
        despues = conn.execute(text(f"select count(*) from {tabla}")).scalar()

    return {
        "upload_id": upload_id,
        "rows_received": recibidas,
        "rows_valid": len(registros),
        "rows_rejected": recibidas - len(registros),
        "rows_inserted": despues - antes if kind == "orders" else len(registros),
        "errors": errores,
    }