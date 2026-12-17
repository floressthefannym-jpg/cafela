import re
import unicodedata
from io import BytesIO

import pandas as pd

MESES = {"Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
         "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12}

CATEGORIAS = {
    "ACOMPANAMIENTOS": "Acompañamientos",
    "BATIDOS": "Batidos",
    "CAFE FRIO": "Café frío",
    "CALIENTE": "Caliente",
    "FRAPPE": "Frappé",
    "MASAS": "Masas",
    "PAPAS EMPAPATE": "Papas Empápate",
    "PIPOCAS": "Pipocas",
    "REFRESCO": "Refresco",
}

MAX_ERRORES = 20  # no mostramos más de 20 mensajes de error


def _sin_tildes(texto):
    t = unicodedata.normalize("NFKD", str(texto))
    return "".join(c for c in t if not unicodedata.combining(c))


def _a_fecha(texto):
    """Convierte '15/Dec/2026 - 17:30' (mes en inglés) en una fecha."""
    m = re.match(r"\s*(\d+)/(\w+)/(\d+) - (\d+):(\d+)", str(texto))
    if not m or m.group(2) not in MESES:
        return pd.NaT
    d, mes, y, h, mi = m.groups()
    try:
        return pd.Timestamp(int(y), MESES[mes], int(d), int(h), int(mi))
    except ValueError:
        return pd.NaT


def _columna(df, nombre):
    """Devuelve la columna, o una columna vacía si el Excel no la trae."""
    if nombre in df.columns:
        return df[nombre]
    return pd.Series([None] * len(df), index=df.index, dtype=object)


def _leer_excel(contenido, **kwargs):
    try:
        return pd.read_excel(BytesIO(contenido), **kwargs)
    except Exception as e:
        raise ValueError(f"No pude leer el archivo como Excel (.xlsx): {e}")


def limpiar_pedidos(contenido):
    """Reporte de Pedidos. Devuelve (tabla_limpia, errores, filas_recibidas)."""
    df = _leer_excel(contenido, header=1)  # la fila 1 es un título
    obligatorias = ["n_pedido", "fecha_de_creación", "estado", "monto_total"]
    faltan = [c for c in obligatorias if c not in df.columns]
    if faltan:
        raise ValueError("Faltan columnas: " + ", ".join(faltan)
                         + ". ¿Es el Reporte de Pedidos?")

    recibidas = len(df)
    out = pd.DataFrame(index=df.index)
    out["order_id"] = pd.to_numeric(df["n_pedido"], errors="coerce")
    out["ordered_at"] = df["fecha_de_creación"].map(_a_fecha)
    out["status"] = df["estado"].astype(str).str.strip()
    out["total_amount"] = pd.to_numeric(df["monto_total"], errors="coerce")
    out["discount"] = pd.to_numeric(_columna(df, "total_descuento"), errors="coerce").fillna(0)
    out["amount_paid"] = pd.to_numeric(_columna(df, "total_pagado"), errors="coerce")
    out["payment_method"] = _columna(df, "medio_de_pago").astype(object)
    out["branch"] = _columna(df, "sucursal").astype(object)

    errores = []
    valido = pd.Series(True, index=df.index)
    reglas = [
        (out["order_id"].isna(), "número de pedido vacío o inválido"),
        (out["ordered_at"].isna(), "fecha inválida"),
        (out["total_amount"].isna() | (out["total_amount"] < 0), "monto vacío o negativo"),
    ]
    for malo, motivo in reglas:
        nuevos = malo & valido
        for i in out.index[nuevos]:
            if len(errores) < MAX_ERRORES:
                errores.append(f"Fila {i + 3}: {motivo}")  # +3 = fila real en Excel
        valido &= ~malo

    out = out[valido].drop_duplicates("order_id").copy()
    out["order_id"] = out["order_id"].astype(int)
    out["sale_date"] = out["ordered_at"].dt.date
    out["hour"] = out["ordered_at"].dt.hour.astype(int)
    for c in ["payment_method", "branch"]:
        out[c] = out[c].map(lambda x: str(x).strip() if pd.notna(x) else None)

    columnas = ["order_id", "ordered_at", "sale_date", "hour", "status", "total_amount",
                "discount", "amount_paid", "payment_method", "branch"]
    return out[columnas], errores, recibidas


def limpiar_productos(contenido):
    """Reporte de Ventas por producto de UN mes. Devuelve (tabla, errores, filas_recibidas)."""
    titulo = _leer_excel(contenido, header=None, nrows=1).iloc[0, 0]
    fechas = re.findall(r"\d{4}-\d{2}-\d{2}", str(titulo))
    if len(fechas) != 2:
        raise ValueError("No encuentro el período en el título del archivo. "
                         "¿Es el Reporte de Ventas por producto?")
    inicio, fin = pd.Timestamp(fechas[0]), pd.Timestamp(fechas[1])
    if inicio.day != 1 or (fin - inicio).days > 31:
        raise ValueError("Este reporte cubre más de un mes. Sube los reportes mensuales, "
                         "uno por uno, para no duplicar datos.")

    df = _leer_excel(contenido, header=1)
    faltan = [c for c in ["producto", "variante", "cantidad_vendida"] if c not in df.columns]
    if faltan:
        raise ValueError("Faltan columnas: " + ", ".join(faltan))

    recibidas = len(df)
    errores = []
    if recibidas == 0:
        errores.append("El archivo no tiene filas (¿mes sin datos?).")

    unidades = pd.to_numeric(df["cantidad_vendida"], errors="coerce")
    valido = unidades.notna() & (unidades >= 0) & df["variante"].notna()
    for i in df.index[~valido]:
        if len(errores) < MAX_ERRORES:
            errores.append(f"Fila {i + 3}: unidades o producto vacío o inválido")

    out = pd.DataFrame({
        "category": df["producto"].map(
            lambda x: CATEGORIAS.get(_sin_tildes(x).upper().strip(),
                                     str(x).strip().capitalize())),
        "product": df["variante"].astype(str).str.strip().str.replace(r"\s+", " ", regex=True)
                     .str.capitalize(),
        "units": unidades,
    })[valido]
    out = out.groupby(["category", "product"], as_index=False)["units"].sum()
    out["units"] = out["units"].astype(int)
    out.insert(0, "period_start", inicio.date())
    return out, errores, recibidas