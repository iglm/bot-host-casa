# Watchdog v2, imagen base pre-construida y otras mejoras aplicadas
# docs/mejoras-aplicadas.md

Este documento registra las mejoras que la guía recibió después de la primera
revisión (2026-12-14). Cada mejora: qué problema resuelve, qué cambió, y cómo se
verifica. This document records the improvements applied after the first review.
Each one: the problem it solves, what changed, how to verify.

## Mejora 1 — Watchdog v2 con estado antiflapping y aviso Telegram

**Problema de la v1 (bash):** si la memoria seguía baja, el watchdog pausaba
contenedores cada minuto (flapping) y solo escribía en un log de texto.
**v1 problem (bash):** if memory stayed low, the watchdog paused containers every
minute (flapping) and only wrote to a text log.

**v2 (`runner/watchdog.py`):**
- Estado JSON persistente con antiflapping: no re-pausa el mismo contenedor en menos
  de 15 minutos (configurable `BH_FLAP_SECONDS`).
- Solo toca contenedores `bh-*` (clientes): jamás los del dueño, por diseño.
- Habla con Docker por socket proxy HTTP (no socket crudo, no docker CLI).
- Log estructurado JSONL + aviso opcional a un webhook (para integrarlo con tu
  mostrador o con un bot de alertas).
- `BH_DRY_RUN=1` para probarlo sin efecto real.

**Verificación mecánica:** `BH_DRY_RUN=1 BH_MIN_FREE_MB=999999 python3 runner/watchdog.py`
→ debe reportar "[dry-run] pausaria bh-..." sin pausar nada real. Luego una corrida
real con umbral realista.

## Mejora 2 — Imagen base con dependencias comunes preinstaladas

**Problema:** cada cliente que sube un bot con `python-telegram-bot` o `telegraf`
disparaba un `pip install` de minutos, repetido por cliente.
**Problem:** every client uploading a bot with common libs triggered a minutes-long
install, repeated per client.

**Cambio:** `docker/Dockerfile.base-python` y `Dockerfile.base-node` preinstalan las
librerías típicas de bots de Telegram. El dueño las construye una vez:
**Change:** base Dockerfiles pre-install typical Telegram bot libs. Build them once:

```bash
docker build -t bothost-python-base -f docker/Dockerfile.base-python .
docker build -t bothost-node-base -f docker/Dockerfile.base-node .
```

El runner automáticamente usa `bothost-*-base` si existen como imagen, y solo hace
build de dependencias extra si el cliente trae librerías fuera de la base. Resultado:
deploy de un bot típico en segundos, no minutos.

**Verificación:** `docker images | grep bothost` debe mostrar las dos bases; el
deploy de un bot con solo `pyTelegramBotAPI` en requirements no debe disparar pip.

## Mejora 3 — Egress allowlist con nftables

**Problema:** los bots de clientes salían a internet completo; podían escanear redes,
atacar terceros desde tu IP o exfiltrar datos.
**Problem:** client bots had full internet egress; they could scan networks, attack
third parties from your IP, or exfiltrate data.

**Cambio:** `docs/egress-allowlist.md` — guía completa para restringir la salida a
`api.telegram.org` (y DNS) con nftables por interfaz de bridge, con set de IPs
refrescado por cron y pruebas de aceptación mecánicas (Telegram funciona, example.com
bloqueado, host intacto).

## Mejora 4 — Instrucciones post-instalación y UI de estado (T2)

El flujo `/subir` ahora informa al cliente exactamente qué pasó en cada paso, y
`/misbots` muestra estado real del contenedor (consultado al instante, no cacheado)
para que el cliente distinga "parado" de "crasheado". Implementado en el código del
mostrador (v2).
The `/subir` flow now reports each step, and `/misbots` shows live container status
so clients can tell "stopped" from "crashed". Implemented in the front-desk code.

## Roadmap v3 (pendiente, necesita decisión del dueño)

- gVisor/Kata para aislamiento de kernel (costo: complejidad).
- Rate limiting por cliente en el mostrador.
- Log shipping a almacén externo con rotación.
- Panel web (además de Telegram) para clientes con plan Pro.
- Pasarela de pagos automática.

## Mejora 5 — Fortalecimiento 2026-12-14 (allowlist, disco, respaldo, monitoreo, notas, CI)

**Problema:** el enlace a `docs/planes.md` estaba roto; no habia allowlist de
clientes, ni cuota de disco, ni respaldo/monitoreo como scripts, ni pruebas;
el ZIP de subida se extraia sin proteccion anti-traversal y el panel ejecutaba
acciones por GET sin CSRF y sin escapar HTML.
**Cambio:** planes con cuotas CPU/RAM/disco/procesos; allowlist por chat_id en
el mostrador; extraccion ZIP segura (traversal, symlinks, limites de tamano);
runner con cap-drop, no-new-privileges y rotacion de logs; panel con acciones
POST + CSRF, escape HTML y comparacion en tiempo constante;
`operacion/respaldo-diario.sh` (SQLite consistente, SHA-256, rotacion 14 dias);
`operacion/monitoreo.py` de solo lectura; notas enlazadas con auditoria e
indice generado; ejemplos compose y clientes Python/Node; pruebas unitarias
y CI en GitHub Actions sin Docker ni Telegram.
**Verificacion:** `python3 -m unittest discover -s tests` y
`python3 notas/notas.py audit notas/ejemplos` (0 rotos).
