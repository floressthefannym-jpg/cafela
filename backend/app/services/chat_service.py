"""Chatbot de Cafela (C9). El modelo de lenguaje NO inventa números:
elige una función, Python la ejecuta con los datos reales y el modelo redacta la respuesta.

Contrato: POST /api/chat {message, history} -> {answer, data, chart}

Datos de entrada (mismos nombres que las tablas de la base):
  orders:   order_id, sale_date, hour, total_amount, payment_method   (una fila por pedido completado)
  products: period_start, category, product, units                    (productos por MES)
La clave de Gemini va en la variable de entorno LLM_API_KEY (archivo .env, nunca en GitHub)."""
import os
import pandas as pd

MODELO = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")  # confirma el nombre vigente en aistudio.google.com

INSTRUCCIONES = (
    "Eres el asistente de ventas de Cafela, un puesto de comida en un estadio de Bolivia. "
    "Responde siempre en español, de forma breve y clara. "
    "Usa SOLO los datos que devuelven tus funciones; nunca inventes ni calcules cifras por tu cuenta. "
    "Los montos están en bolivianos (Bs). "
    "Si una función dice que no hay datos, o te preguntan por algo que ninguna función puede responder "
    "(por ejemplo productos de un día u hora concretos, o predicciones), responde: "
    "'No tengo ese dato' y explica en una frase qué sí puedes consultar."
)


class ChatService:
    COLS_ORDERS = ["sale_date", "hour", "total_amount", "payment_method"]   # order_id es opcional
    COLS_PRODUCTS = ["period_start", "category", "product", "units"]        # otras columnas se ignoran

    def __init__(self, orders: pd.DataFrame, products: pd.DataFrame):
        faltan_o = [c for c in self.COLS_ORDERS if c not in orders.columns]
        faltan_p = [c for c in self.COLS_PRODUCTS if c not in products.columns]
        if faltan_o or faltan_p:
            raise ValueError(f"Faltan columnas. orders: {faltan_o} | products: {faltan_p}")
        self.o = orders.copy()
        if "order_id" not in self.o.columns:           # si no viene, se numeran las filas
            self.o["order_id"] = range(len(self.o))
        self.o["sale_date"] = pd.to_datetime(self.o["sale_date"])
        self.o["hour"] = pd.to_numeric(self.o["hour"])
        self.o["total_amount"] = pd.to_numeric(self.o["total_amount"].astype(float))   # acepta Decimal o texto
        self.p = products.copy()
        self.p["period_start"] = pd.to_datetime(self.p["period_start"])
        self.p["units"] = pd.to_numeric(self.p["units"])
        self._ultimo = {"data": None, "chart": None}

    # ---------- funciones que puede elegir el modelo ----------
    def mejor_dia(self) -> dict:
        """Día con mayores ingresos en todo el historial: fecha, ingresos (Bs) y número de pedidos."""
        if self.o.empty:
            return {"hay_datos": False}
        d = self.o.groupby("sale_date").agg(ingresos=("total_amount", "sum"), pedidos=("order_id", "count"))
        f = d["ingresos"].idxmax()
        r = {"hay_datos": True, "fecha": f.strftime("%Y-%m-%d"), "ingresos_bs": float(d.loc[f, "ingresos"]),
             "pedidos": int(d.loc[f, "pedidos"])}
        self._ultimo = {"data": [r], "chart": None}
        return r

    def hora_pico(self) -> dict:
        """Hora del día en que más se vende (por ingresos), con el detalle de todas las horas."""
        if self.o.empty:
            return {"hay_datos": False}
        h = self.o.groupby("hour").agg(ingresos=("total_amount", "sum"), pedidos=("order_id", "count")).reset_index()
        top = h.loc[h["ingresos"].idxmax()]
        rows = [{"hour": int(a.hour), "ingresos_bs": float(a.ingresos), "pedidos": int(a.pedidos)} for a in h.itertuples()]
        self._ultimo = {"data": rows, "chart": {"type": "bar", "x": "hour", "y": "ingresos_bs"}}
        return {"hay_datos": True, "hora_pico": int(top["hour"]), "ingresos_bs": float(top["ingresos"]),
                "pedidos": int(top["pedidos"])}

    def medio_pago_dominante(self) -> dict:
        """Medio de pago más usado (por número de pedidos), con el porcentaje de cada uno."""
        if self.o.empty:
            return {"hay_datos": False}
        m = self.o.groupby("payment_method").agg(pedidos=("order_id", "count"), ingresos=("total_amount", "sum")).reset_index()
        m["porcentaje"] = (m["pedidos"] / m["pedidos"].sum() * 100).round(1)
        m = m.sort_values("pedidos", ascending=False)
        rows = [{"medio": a.payment_method, "pedidos": int(a.pedidos), "porcentaje": float(a.porcentaje),
                 "ingresos_bs": float(a.ingresos)} for a in m.itertuples()]
        self._ultimo = {"data": rows, "chart": {"type": "bar", "x": "medio", "y": "pedidos"}}
        return {"hay_datos": True, "dominante": rows[0]["medio"], "detalle": rows}

    def resumen_ingresos(self, desde: str, hasta: str) -> dict:
        """Ingresos (Bs), pedidos y ticket promedio entre dos fechas inclusive. Formato de fecha: AAAA-MM-DD."""
        try:
            a, b = pd.Timestamp(desde), pd.Timestamp(hasta)
        except Exception:
            return {"hay_datos": False, "motivo": "fecha inválida, usa AAAA-MM-DD"}
        s = self.o[(self.o["sale_date"] >= a) & (self.o["sale_date"] <= b)]
        if s.empty:
            return {"hay_datos": False, "motivo": "no hay pedidos en ese rango"}
        r = {"hay_datos": True, "desde": desde, "hasta": hasta, "ingresos_bs": float(s["total_amount"].sum()),
             "pedidos": int(len(s)), "dias_con_ventas": int(s["sale_date"].nunique()),
             "ticket_promedio_bs": round(float(s["total_amount"].mean()), 2)}
        self._ultimo = {"data": [r], "chart": None}
        return r

    def producto_mas_vendido_mes(self, anio: int, mes: int) -> dict:
        """Producto más vendido (unidades) de un mes concreto, con el top 5. Solo existe por mes, no por día."""
        s = self.p[(self.p["period_start"].dt.year == anio) & (self.p["period_start"].dt.month == mes)]
        if s.empty:
            return {"hay_datos": False, "motivo": f"no hay productos cargados para {mes}/{anio}"}
        t = s.groupby(["category", "product"], as_index=False)["units"].sum().sort_values("units", ascending=False).head(5)
        rows = [{"categoria": a.category, "producto": a.product, "unidades": int(a.units)} for a in t.itertuples()]
        self._ultimo = {"data": rows, "chart": {"type": "bar", "x": "producto", "y": "unidades"}}
        return {"hay_datos": True, "anio": anio, "mes": mes, "mas_vendido": rows[0], "top5": rows}

    # ---------- conexión con Gemini ----------
    def responder(self, message: str, history: list | None = None) -> dict:
        from google import genai
        from google.genai import types
        self._ultimo = {"data": None, "chart": None}
        contents = []
        for h in (history or []):
            rol = "user" if h.get("role") == "user" else "model"
            contents.append(types.Content(role=rol, parts=[types.Part.from_text(text=h.get("content", ""))]))
        contents.append(types.Content(role="user", parts=[types.Part.from_text(text=message)]))
        config = types.GenerateContentConfig(
            system_instruction=INSTRUCCIONES,
            tools=[self.mejor_dia, self.hora_pico, self.medio_pago_dominante,
                   self.resumen_ingresos, self.producto_mas_vendido_mes],
            temperature=0.2,
        )
        try:
            client = genai.Client(
                api_key=os.getenv("LLM_API_KEY"),
                http_options=types.HttpOptions(timeout=30000,  # máximo 30 s por llamada
                                               retry_options=types.HttpRetryOptions(attempts=2)))
            resp = client.models.generate_content(model=MODELO, contents=contents, config=config)
            texto = (resp.text or "").strip() or "No tengo ese dato."
        except Exception as e:  # límite gratuito, clave inválida, sin internet...
            return {"answer": "El asistente no está disponible en este momento. Intenta de nuevo en un minuto.",
                    "data": None, "chart": None, "error": type(e).__name__}
        return {"answer": texto, "data": self._ultimo["data"], "chart": self._ultimo["chart"]}
