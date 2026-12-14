# Planes, limites y cuotas / Plans, limits and quotas

Limites duros por contenedor de cliente. Los aplica el runner
(`runner/runner.py`, `PLAN_LIMITS`), no el cliente: un bot hambriento no tumba
el servidor ni se come el disco de los demas.
Hard per-container limits, enforced by the runner, never by the client.

| Plan | CPU | RAM | Disco volumen | Procesos | Bots | Reinicio |
|---|---|---|---|---|---|---|
| free | 0.5 | 256m | 256 MB | 50 | 1 | no |
| basic | 0.75 | 512m | 512 MB | 50 | 2 | unless-stopped |
| pro | 1.5 | 1g | 1024 MB | 100 | 5 | unless-stopped |

Notas honestas / honest notes:

- CPU, RAM y procesos son limites del kernel (cgroups) via Docker:
  `--cpus`, `--memory`, `--pids-limit`, mas `--cap-drop ALL`,
  `--security-opt no-new-privileges`, raiz `--read-only` y logs con rotacion
  (`--log-opt max-size=10m --log-opt max-file=3`).
- La cuota de disco se verifica antes de desplegar midiendo el volumen del
  cliente; si supera su plan, el despliegue se rechaza con mensaje claro.
  Docker solo impone cuota de disco dura con `--storage-opt size=` sobre
  overlay2/xfs con pquota; si tu host lo soporta, activala como segunda capa.
- El acceso al mostrador puede cerrarse con allowlist de chat_id
  (`BH_ALLOWLIST_IDS` o `BH_ALLOWLIST_FILE`): recomendado para agentes
  gestionados para clientes, donde solo entran clientes dados de alta.
- Respaldo diario con manifiesto SHA-256 y rotacion de 14 dias:
  `operacion/respaldo-diario.sh`. Monitoreo de solo lectura cada 5 minutos:
  `operacion/monitoreo.py`. Watchdog que pausa clientes si el host se queda
  sin memoria: `runner/watchdog.py` (solo toca contenedores `bh-*`).
