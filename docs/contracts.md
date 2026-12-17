Versión 2 (16 de diciembre de 2026). Cambió con los datos reales de 2025 y 2026: las tablas sales y daily_summary ya no existen y ahora hay orders (pedidos) y product_monthly (productos por mes); is_tournament_day pasó a llamarse is_event_day; /api/timeseries y /api/demand-heatmap devuelven orders en lugar de units; /api/top-products devuelve unidades por mes, sin ingresos; y la subida de Excel acepta dos tipos de archivo. Quien copió la versión anterior debe copiar esta de nuevo.
Reglas: nombres de columnas y claves JSON en inglés y snake_case. Textos para el usuario en español. Fechas en formato 2026-03-15. Moneda: Bs. Frontend en puerto 3000, backend en puerto 8000.
Tablas de Supabase
• orders (pedidos reales, una fila por pedido): order_id (número de pedido, único), ordered_at, sale_date, hour (0 a 23), status, total_amount, discount, amount_paid, payment_method, branch, is_synthetic (true/false), upload_id.
• product_monthly (productos por mes): period_start (primer día del mes), category, product, units, upload_id.
• uploads: upload_id, filename, kind, uploaded_at, rows_valid, rows_rejected.
• events (calendario de torneos y eventos): event_date, event_name, event_type, confirmed (true cuando Isa lo confirmó).
Equivalencias con los Excel: n_pedido → order_id, fecha_de_creación → ordered_at, monto_total → total_amount, total_descuento → discount (si falta, 0), total_pagado → amount_paid, medio_de_pago → payment_method, sucursal → branch. En los reportes de productos, producto (por ejemplo FRAPPE) → category y variante (por ejemplo Frappe Oreo) → product. No se guardan usuario ni cambio. Los ingresos cuentan solo pedidos con status = 'Completado'.
Endpoints del backend
Todos aceptan filtros opcionales: start, end, category, product. Los errores responden {"error": "mensaje"}.
Ruta
Responde
GET /api/health
{"status": "ok"}
POST /api/upload (archivo file y kind: orders o products_monthly)
{"upload_id", "rows_received", "rows_valid", "rows_rejected", "errors": []}
GET /api/filters
{"products": [], "categories": [], "min_date", "max_date", "has_synthetic": false}
GET /api/kpis
{"total_revenue", "total_sales", "avg_ticket", "units_sold", "compare": {"revenue_change_pct": 0}} (total_sales = cantidad de pedidos; units_sold sale de los productos por mes y es null si el rango no tiene ese dato)
GET /api/top-products?order=desc|asc&limit=10
[{"product", "category", "units"}] (unidades por mes, sin ingresos)
GET /api/timeseries?granularity=day|week|month
[{"period", "revenue", "orders"}]
GET /api/demand-heatmap
[{"weekday", "hour", "revenue", "orders"}]
POST /api/chat con {"message", "history": []}
{"answer", "data": [] o null, "chart": {"type", "x", "y"} o null}
GET /api/ml/results
el contenido de results.json
GET /api/ml/forecast?date=2026-03-15&is_event_day=true
{"rf_prediction", "mlp_prediction"}
Importante: todo dato simulado debe mostrarse en la interfaz con una insignia visible "Datos simulados".
Los productos existen solo por mes, no por día ni por hora: las pantallas de productos deben decirlo ("datos mensuales"). Los ingresos, el mapa de calor y la serie de tiempo salen de pedidos reales