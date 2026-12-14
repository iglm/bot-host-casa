# T4 — Watchdog, admin y backups (especificación)

## Watchdog de convivencia con el stack de la casa

El mismo host corre GemBridge, n8n, el cerebro y llaves de la casa. Regla dura:
**el stack de la casa tiene prioridad de recursos sobre los bots de clientes.**

- Chequeo cada 60 s: memoria libre del host, número de contenedores de clientes
  corriendo, y salud de GemBridge/n8n (health checks locales).
- Si memoria libre < umbral crítico: pausa el contenedor de cliente más grande,
  registra evento `watchdog` y avisa al dueño por Telegram. NO toca nunca el stack.
- Si GemBridge o n8n reportan mal: alerta inmediata al dueño; los bots de clientes no
  se tocan salvo orden del dueño.

## Backups

- Diario 03:00 Bogotá: tar de cada volumen de cliente + copia de la DB del mostrador.
- Retención: 7 días rodantes.
- Restauración de prueba: mensual, un volumen al azar se restaura en entorno de prueba
  y se compara hash. Sin restauración probada, el backup no cuenta.

## Escaneo de imagen base

- Mensual: rebuild de las imágenes (python:3.12-slim, node:20-slim) + trivy scan.
- Si trivy encuentra CVE crítico: rebuild y redeploy de contenedores afectados en
  ventana de mantenimiento avisada por el dueño.
