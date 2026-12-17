# ☕ Cafela: análisis y predicción de ventas

Proyecto integrador · Ciencia de Datos II · UPB

Cafela es un puesto de comida en un estadio de Bolivia. Este proyecto toma sus reportes de ventas, los limpia, los guarda en Supabase, entrena modelos para estimar ingresos y expone todo en una API con un asistente de IA (Gemini) que responde preguntas en español.

## Índice

1. [Problema y pregunta de negocio](#1-problema-y-pregunta-de-negocio)
2. [Los datos](#2-los-datos)
3. [Modelo y línea base](#3-modelo-y-línea-base)
4. [Resultados](#4-resultados)
5. [Interpretación y recomendación](#5-interpretación-y-recomendación)
6. [Dónde falla el modelo](#6-dónde-falla-el-modelo)
7. [Backend](#7-backend)
8. [Asistente de IA](#8-asistente-de-ia)
9. [Frontend](#9-frontend)
10. [Cómo ejecutar el proyecto](#10-cómo-ejecutar-el-proyecto)
11. [Riesgos y controles](#11-riesgos-y-controles)
12. [Declaración de uso de IA](#12-declaración-de-uso-de-ia)
13. [Equipo](#13-equipo)

---

## 1. Problema y pregunta de negocio

La encargada de Cafela tiene que decidir cuánto personal poner y cuánto producto preparar, y las ventas cambian mucho según el día y la hora.

**Pregunta:** ¿cuántos bolivianos se van a vender en una hora determinada, según el día de la semana, la hora y el mes?

- **Quién decide:** la persona que administra el puesto.
- **Qué decisión cambia:** turnos del personal y preparación de productos por franja horaria.
- **Cómo se mide:** error absoluto medio (MAE) en Bs por hora, comparado con una línea base.

## 2. Los datos

**Origen:** reportes reales de Cafela exportados en Excel (pedidos de junio a diciembre de 2025 y de julio a diceimbre 2026 -sin contar las de noviembre de 2026, ya que no se realizaron registros-, y ventas por producto por mes). No se usaron datos sintéticos para entrenar.

| Conjunto | Tamaño | Ubicación |
|---|---|---|
| Ventas por día | 83 días con ventas | `data/daily_real.csv` |
| Ventas por día y hora | 381 registros | `data/hourly_real.csv` |
| Pedidos incluidos en el análisis | 1.551 pedidos, Bs 34.470 | resumidos en los CSV anteriores |

**Limpieza:**

- Solo cuentan como venta los pedidos con estado `Completado`.
- Se eliminaron las columnas `usuario` (nombres de personas) y `cambio` (valores con errores).
- Se excluyó el 15 de diciembre de 2026 por ser un día incompleto.
- En la carga por la API se validan número de pedido, fecha y monto, y se eliminan pedidos duplicados.
- En productos se normalizan categorías y nombres.

**Revisión de fuga de datos:**

- Las variables predictoras (`weekday_num`, `hour`, `month`) se conocen antes de que ocurra la venta. No se usan pedidos ni montos del mismo periodo como entrada.
- La separación es cronológica y por fechas: 80 % de fechas antiguas para entrenar (281 registros) y 20 % más recientes para probar (100 registros). Ninguna fecha aparece en ambos conjuntos.
- El escalador del MLP se ajustó solo con los datos de entrenamiento.

## 3. Modelo y línea base

Es un problema de **regresión**. Variable objetivo: ingresos por hora en Bs, en horas donde hubo ventas.

| Modelo | Descripción |
|---|---|
| Línea base | Predice siempre el promedio de ingresos por hora del entrenamiento |
| Random Forest | 300 árboles, `max_depth=8`, `min_samples_leaf=2` |
| Red neuronal (MLP) | Capas de 32 y 16 neuronas (ReLU), Adam, *early stopping* |

## 4. Resultados

Evaluación sobre el conjunto de prueba (22 de agosto a 12 de octubre de 2026), que los modelos no usaron para entrenar.

| Modelo | MAE (Bs) ↓ | RMSE (Bs) ↓ | R² ↑ |
|---|---:|---:|---:|
| Línea base | 51,12 | 61,11 | -0,234 |
| **Random Forest** | **45,54** | 59,29 | -0,162 |
| MLP | 47,10 | **59,06** | -0,153 |

Elegimos **Random Forest** por tener el menor MAE, que es el error más fácil de entender para el negocio.

Importancia de variables: hora (41,6 %), mes (29,5 %), día de la semana (28,9 %).

## 5. Interpretación y recomendación

**Qué significan los números**

- En promedio, Random Forest se equivoca por unos **Bs 45,5 por hora**. La línea base se equivoca por Bs 51,1. Es una mejora de **Bs 5,6 (cerca del 11 %)**.
- La mejora en RMSE es pequeña (3 %) y el R² es negativo en los tres modelos. **El modelo orienta, pero todavía no es lo bastante preciso para decidir por sí solo.**

**Qué muestran los datos históricos**

- Entre las **12:00 y las 16:59** se genera el **64 % de los ingresos**. La hora más fuerte es las 14:00.
- **Sábado y domingo** concentran el **52 % de los ingresos** acumulados (también son de los días con más fechas registradas).

**Recomendación**

1. Asegurar personal completo y producto preparado de 12:00 a 17:00, sobre todo los fines de semana.
2. Usar la predicción como referencia junto con el criterio de la encargada, no como orden automática de compra.
3. Empezar a registrar qué días hay torneos o eventos en el estadio. Es la variable que falta y probablemente la que más podría mejorar el modelo.

## 6. Dónde falla el modelo

- **No sabe si hay evento en el estadio.** La columna `is_event_day` está vacía.
- **Falla en días atípicos.** Por ejemplo, el 23 de septiembre de 2026 se registraron Bs 8 y Random Forest estimó Bs 126.
- **Tiene pocos datos:** 83 días con ventas, repartidos de forma desigual entre días y meses.
- **El MLP puede desviarse mucho.** El 11 de octubre de 2026 estimó Bs 798 cuando lo real fue Bs 369.
- **Predice condicionado a que haya ventas en esa hora**, porque las horas sin pedidos no están en el entrenamiento.
- **No predice por producto**, porque los productos solo están disponibles por mes.

## 7. Backend

API REST que recibe los Excel, limpia los datos, los guarda en Supabase y sirve la información al dashboard y al asistente.

### Tecnologías

- **Python + FastAPI** (servidor Uvicorn)
- **Supabase** (PostgreSQL), conectado con SQLAlchemy
- **pandas** y **openpyxl** para leer y limpiar los Excel
- **google-genai** para el asistente con Gemini

### Arquitectura

```text
Excel ──> POST /api/upload ──> limpieza ──> Supabase (PostgreSQL)
                                                 │
                         ┌───────────────────────┼──────────────────┐
                         ▼                       ▼                  ▼
                   Endpoints del            POST /api/chat       Frontend
                     dashboard                (Gemini)          (pendiente)
```

### Estructura

```text
backend/
├── requirements.txt
└── app/
    ├── main.py               # App FastAPI, CORS y registro de rutas
    ├── db.py                 # Conexión a Supabase
    ├── routers/
    │   ├── upload.py         # Carga de Excel
    │   ├── dashboard.py      # KPIs, filtros, series, mapa de calor
    │   ├── ml.py             # Resultados de los modelos
    │   └── chat.py           # Asistente de IA
    └── services/
        ├── cleaning.py       # Limpieza de pedidos y productos
        ├── queries.py        # Consultas y cálculos
        └── chat_service.py   # Funciones del asistente + Gemini
supabase/
└── schema.sql                # Definición de las tablas
```

### Base de datos

| Tabla | Contenido |
|---|---|
| `orders` | Un registro por pedido: fecha, hora, estado, montos, medio de pago, sucursal |
| `product_monthly` | Unidades vendidas por categoría, producto y mes |
| `uploads` | Historial de archivos subidos, con filas válidas y rechazadas |
| `events` | Calendario de torneos y eventos (preparada, aún sin usar) |

### Endpoints

| Método | Ruta | Descripción | Parámetros |
|---|---|---|---|
| `GET` | `/api/health` | Estado del servidor | |
| `GET` | `/api/health/db` | Conexión a la base y cantidad de pedidos | |
| `POST` | `/api/upload` | Sube y limpia un Excel | `file`, `kind` = `orders` o `products_monthly` |
| `GET` | `/api/filters` | Productos, categorías y rango de fechas | |
| `GET` | `/api/kpis` | Ingresos, pedidos, ticket promedio, unidades | `start`, `end`, `category`, `product` |
| `GET` | `/api/top-products` | Productos más o menos vendidos | `order`, `limit`, `start`, `end`, `category`, `product` |
| `GET` | `/api/timeseries` | Ingresos y pedidos en el tiempo | `granularity` = `day`, `week` o `month`; `start`, `end` |
| `GET` | `/api/demand-heatmap` | Demanda por día de semana y hora | `start`, `end` |
| `GET` | `/api/ml/results` | Métricas y resultados de los modelos | |
| `GET` | `/api/ml/forecast` | Pronóstico diario referencial en Bs (2026 y 2027), leído de `ml/reports/forecast.json` | `date`, `is_event_day` |
| `POST` | `/api/chat` | Pregunta al asistente | JSON: `message`, `history` |

En las rutas basadas en pedidos, `category` y `product` no filtran, porque los pedidos no traen el detalle de productos. Solo se cuentan pedidos `Completado`, y se excluye el 15 de diciembre de 2026 por estar incompleto.

### Ejemplos

Consultar indicadores de septiembre:

```bash
curl "http://localhost:8000/api/kpis?start=2026-09-01&end=2026-09-30"
```

Forma de la respuesta:

```json
{
  "total_revenue": 0.0,
  "total_sales": 0,
  "avg_ticket": 0.0,
  "units_sold": 0,
  "compare": { "revenue_change_pct": 0.0 }
}
```

Subir un reporte de pedidos:

```bash
curl -X POST http://localhost:8000/api/upload \
  -F "file=@pedidos.xlsx" \
  -F "kind=orders"
```

El contrato entre backend y frontend está en [`docs/contracts.md`](docs/contracts.md).

## 8. Asistente de IA

El asistente usa **Gemini con llamado a funciones** (*function calling*): el modelo elige qué función usar, Python calcula el resultado con los datos de Supabase y Gemini redacta la respuesta.

| Pregunta de ejemplo | Función |
|---|---|
| ¿Qué día tuvimos mayores ingresos? | `mejor_dia` |
| ¿A qué hora se vende más? | `hora_pico` |
| ¿Qué medio de pago domina? | `medio_pago_dominante` |
| ¿Cuánto vendimos en octubre de 2026? | `resumen_ingresos` |
| ¿Cuál fue el producto más vendido en julio de 2026? | `producto_mas_vendido_mes` |

Si la pregunta no se puede responder con esas funciones, tiene la instrucción de contestar *"No tengo ese dato"*.

## 9. Frontend

> 🚧 **Sección pendiente.** La responsable del frontend completará esta parte cuando suba su trabajo.

- **Tecnologías:** _por completar_
- **Pantallas y funcionalidades:** _por completar_
- **Cómo ejecutarlo:** _por completar_
- **Enlace o capturas del producto:** _por completar_

## 10. Cómo ejecutar el proyecto

### Requisitos

- Python 3.12 o superior
- Un proyecto en [Supabase](https://supabase.com)
- Una clave de API de Gemini desde [Google AI Studio](https://aistudio.google.com)

### Pasos

1. **Clonar el repositorio**

   ```bash
   git clone https://github.com/floressthefannym-jpg/cafela.git
   cd cafela
   ```

2. **Crear y activar el entorno virtual**

   ```bash
   python -m venv .venv

   # Windows (PowerShell)
   .venv\Scripts\Activate.ps1

   # macOS / Linux
   source .venv/bin/activate
   ```

3. **Instalar dependencias**

   ```bash
   pip install -r backend/requirements.txt
   ```

4. **Configurar variables de entorno.** Copiar `.env.example` como `.env` en la raíz y completarlo:

   ```env
   DATABASE_URL=cadena_de_conexion_de_supabase
   LLM_API_KEY=tu_clave_de_gemini
   # Opcional, para cambiar el modelo:
   # GEMINI_MODEL=nombre_del_modelo
   ```

   > 🔒 El archivo `.env` está en `.gitignore`. **Nunca subir claves al repositorio.**

5. **Crear las tablas.** Ejecutar el contenido de `supabase/schema.sql` en el *SQL Editor* de Supabase.

6. **Levantar el servidor**

   ```bash
   cd backend
   uvicorn app.main:app --reload --port 8000
   ```

7. **Probar la API** en la documentación interactiva: http://localhost:8000/docs

### Notebooks

- `ml/notebooks/cafela_ml.ipynb`: preparación de datos, entrenamiento y evaluación.
- `ml/notebooks/cafela_chatbot.ipynb`: desarrollo y pruebas del asistente.

Ambos se ejecutan en Google Colab y necesitan los Excel originales de Cafela, que no están incluidos en el repositorio.

## 11. Riesgos y controles

| Riesgo | Control |
|---|---|
| **Alucinación:** que el asistente invente cifras | Los números los calcula Python con funciones definidas; el modelo tiene la instrucción de no inventar y temperatura baja (0,2) |
| **Privacidad:** datos de personas en los reportes | La columna `usuario` se elimina y no se guarda en la base de datos |
| **Exposición de claves** | Claves en `.env`, excluido con `.gitignore` |
| **Mal uso de la predicción:** confiar demasiado en ella | Se reportan las métricas, la línea base y las limitaciones; se recomienda usarla solo como referencia |
| **Caída del servicio de IA** | Tiempo máximo de espera de 30 s y mensaje de error controlado |
| **Acceso no autorizado** | _Pendiente:_ la API no tiene autenticación. Por ahora es para uso local y debe agregarse antes de publicarla |

## 12. Declaración de uso de IA

- **Dentro del producto:** Google Gemini, para interpretar preguntas y redactar las respuestas del asistente.
- **Durante el desarrollo:** Uso de Claude (modelo Sonnet 3.5) como asistente para la programación del backend, limpieza, transformación de datos, y modelacion de predicción y asistencia de IA, optimización de consultas a la base de datos y autocompletado de código en Jupyter Notebooks.

## 13. Equipo

| Integrante | Responsabilidad |
|---|---|
| Sthefanny | Backend: API, Supabase e integración |
| Alessandra | Limpieza de datos, modelos de predicción y asistente de IA |
| Surimana | Frontend |
