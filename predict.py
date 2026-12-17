"""Pronóstico de ingresos de Cafela (Bs) para una fecha. Usa los modelos entrenados en ml/notebooks/cafela_ml.ipynb.
Variables: weekday_num, hour, month. (is_event_day se añadirá cuando Isa entregue el calendario.)
Los modelos predicen Bs POR HORA, dado que hubo ventas esa hora. Para el total del día se pondera cada
hora por la proporción de días en que sí hubo ventas a esa hora (valor esperado)."""
from pathlib import Path
import joblib, keras, pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
_rf = joblib.load(RAIZ / "ml/models/rf_model.pkl")
_scaler = joblib.load(RAIZ / "ml/models/scaler.pkl")
_mlp = keras.models.load_model(RAIZ / "ml/models/mlp_model.keras")

_h = pd.read_csv(RAIZ / "data/clean/hourly_real.csv")
_dias = _h["sale_date"].nunique()
_peso = _h.groupby("hour")["sale_date"].nunique() / _dias   # prob. de tener ventas a cada hora

def forecast(date: str, is_event_day: bool | None = None) -> dict:
    """Devuelve {"rf_prediction", "mlp_prediction"} en Bs para el día. is_event_day aún no se usa."""
    d = pd.Timestamp(date)
    X = pd.DataFrame({"weekday_num": d.dayofweek, "hour": list(_peso.index), "month": d.month})
    w = _peso.values
    rf = float((_rf.predict(X) * w).sum())
    mlp = float((_mlp.predict(_scaler.transform(X), verbose=0).ravel() * w).sum())
    return {"rf_prediction": round(rf, 2), "mlp_prediction": round(mlp, 2)}
