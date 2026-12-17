import traceback
from datetime import date

from fastapi import APIRouter
from pydantic import BaseModel

from app.services import queries

router = APIRouter(prefix="/api")


class ChatRequest(BaseModel):
    message: str
    history: list = []


@router.post("/chat")
def chat(req: ChatRequest):
    try:
        from app.services.chat_service import ChatService  # el archivo de Persona C

        pedidos = queries.get_orders_df()
        pedidos = pedidos[pedidos["sale_date"] != date(2026, 12, 15)]  # día incompleto
        servicio = ChatService(pedidos, queries.get_products_df())
        resultado = servicio.responder(req.message, req.history)
    except Exception:
        traceback.print_exc()  # el detalle del error aparece en la terminal
        return {"answer": "El chatbot no pudo responder ahora. Revisa la terminal del backend.",
                "data": None, "chart": None}

    if isinstance(resultado, dict):
        return {"answer": resultado.get("answer", ""),
                "data": resultado.get("data"),
                "chart": resultado.get("chart")}
    return {"answer": str(resultado), "data": None, "chart": None}