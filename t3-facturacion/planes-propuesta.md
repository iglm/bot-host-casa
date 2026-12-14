# T3 — Planes y facturación (propuesta, decide Lucas)

## Planes propuestos

| Plan | Bots | RAM/bot | CPU/bot | Auto-restart | Precio sugerido |
|---|---|---|---|---|---|
| Gratis | 1 | 256 MB | 0.5 | No | $0 (limitado a 7 días de prueba) |
| Básico | 2 | 512 MB | 0.75 | Sí | COP 15.000/mes (~USD 4) |
| Pro | 5 | 1 GB | 1.5 | Sí + prioridad watchdog | COP 35.000/mes (~USD 9) |

Decisión final de precios, moneda y cobro: Lucas Mateo Tabares Franco (puerta roja).

## Flujo de cobro manual (sin pasarela hasta que Lucas decida)

1. Cliente pide upgrade con `/plan`.
2. El mostrador le da los datos de pago (Nequi/transferencia/PayPal definidos por Lucas).
3. Lucas confirma el pago recibido → comando `/activar <chatid> <plan> <meses>` en el
   bot mostrador → SQLite registra `plan_vence`.
4. Aviso automático 3 días antes del vencimiento; al vencer, los bots pasan a estado
   `pausado-plan` (el código NO se borra; el cliente conserva sus archivos 30 días).
5. Al renovar, se reanudan automáticamente.
