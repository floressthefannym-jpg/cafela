"""Genera ml/reports/forecast.json: pronósticos diarios ya calculados (Bs), por fecha y por is_event_day.
Así el servidor solo lee el JSON y NO necesita TensorFlow ni scikit-learn.

Uso (desde la raíz del repo, en un entorno con tensorflow/keras, scikit-learn, joblib y pandas):
    python ml/src/generate_forecast.py                      # 2026-01-01 a 2027-12-31
    python ml/src/generate_forecast.py --desde 2027-01-01 --hasta 2028-12-31

Cada pronóstico del día = suma de las predicciones por hora, ponderada por la proporción de días
en que hubo ventas a esa hora (valor esperado). Es REFERENCIAL: no supera a la línea base.
Mientras no exista el calendario de eventos, is_event_day no cambia el número (el modelo no lo usa)."""
import argparse, json
from datetime import date, timedelta
from pathlib import Path
import joblib, keras, pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
rf = joblib.load(RAIZ / "ml/models/rf_model.pkl")
scaler = joblib.load(RAIZ / "ml/models/scaler.pkl")
mlp = keras.models.load_model(RAIZ / "ml/models/mlp_model.keras")

h = pd.read_csv(RAIZ / "data/clean/hourly_real.csv")
peso = h.groupby("hour")["sale_date"].nunique() / h["sale_date"].nunique()   # prob. de vender a cada hora
horas = list(peso.index)

def pronostico(d: date) -> dict:
    X = pd.DataFrame({"weekday_num": d.weekday(), "hour": horas, "month": d.month})
    return {"rf_prediction": round(float((rf.predict(X) * peso.values).sum()), 2),
            "mlp_prediction": round(float((mlp.predict(scaler.transform(X), verbose=0).ravel() * peso.values).sum()), 2)}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--desde", default="2026-01-01"); ap.add_argument("--hasta", default="2027-12-31")
    a = ap.parse_args()
    d0, d1 = date.fromisoformat(a.desde), date.fromisoformat(a.hasta)
    forecasts, d = {}, d0
    while d <= d1:
        p = pronostico(d)                                   # is_event_day aún no cambia el valor
        forecasts[d.isoformat()] = {"false": p, "true": dict(p)}
        d += timedelta(days=1)
    salida = {"note": "Pronóstico diario en Bs, referencial. Se calcula sumando predicciones por hora ponderadas; "
                      "no supera a la línea base. is_event_day se acepta pero aún no cambia el valor "
                      "(falta el calendario de eventos).",
              "target": "daily_revenue_bs_expected", "desde": a.desde, "hasta": a.hasta,
              "features": ["weekday_num", "hour", "month"], "forecasts": forecasts}
    out = RAIZ / "ml/reports/forecast.json"
    out.write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    print("OK", len(forecasts), "fechas ->", out)
