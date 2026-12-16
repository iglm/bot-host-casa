# BotHost Casa — Self-hosted Telegram Bot Hosting Guide
# BotHost Casa — Guía para montar tu propio hosting de bots de Telegram

[English](#english) · [Español](#español)

---

<a id="english"></a>
## English

**Run your own "bot hosting" service on your VPS: your users upload their Telegram
bots (Python or JavaScript), your server runs each one inside its own isolated Docker
container, and every user controls their bots from your Telegram front-desk bot.**

This guide teaches you to build it **safely**. Most Telegram bot-hosting bots you will
find run user code directly on the host with the owner's permissions — one malicious
upload and your server, your SSH keys and your data are gone. The whole point of this
guide is the isolation layer: user code never touches your host.

### What you need

- A Linux VPS (Debian/Ubuntu) with at least 2 GB RAM free (bots are small; the limit
  is how many you want to host).
- Docker + Docker Compose installed.
- A Telegram account to create **two** bots with @BotFather: the **front-desk bot**
  (the one users talk to) and one test bot to validate your setup.
- Basic terminal knowledge.

### Quick architecture

```
Telegram user ──▶ Front-desk bot (your VPS)
                     │  reads/writes state (SQLite)
                     │  talks to Docker daemon (unix socket, scoped)
                     ▼
        ┌─────────────────────────────┐
        │  per-user container         │  no host network, read-only root,
        │  python:3.12-slim / node:20 │  cpu/mem/pids limits, own volume
        │  runs the user's bot code   │  speaks only with api.telegram.org
        └─────────────────────────────┘
```

Each user's bot runs in its own container: non-root user, read-only filesystem,
CPU/memory/process limits, its own network and volume. The front-desk bot is the only
bridge, and it never passes your host's secrets to any container.

### The guide (step by step)

1. [Security model — why each barrier exists](docs/security-model.md)
2. [Prepare the server — Docker, networks, users](docs/01-preparar-servidor.md)
3. [Container templates for user bots](docker/README.md)
4. [The runner — create/start/stop/delete user bot containers](runner/README.md)
5. [The front-desk bot — full code](mostrador/README.md)
6. [Plans, limits and billing (optional)](docs/planes.md)
7. [Watchdog, backups and maintenance](docs/operacion.md)
8. [Acceptance tests — verify YOUR install is safe](docs/pruebas-aceptacion.md)
9. [Egress allowlist with nftables](docs/egress-allowlist.md)
10. [Threat model](docs/amenazas-y-practicas.md)
11. [Applied improvements & changelog](docs/mejoras-aplicadas.md)
12. [Web panel for clients and owner](panel/README.md)
13. [Linked operations notes](notas/README.md)
14. [Runnable examples: compose + sample clients](ejemplos/docker-compose.yml)

### Safety rules (non-negotiable)

- User code runs as non-root inside its container. Never as your user.
- User containers have no access to your host filesystem, SSH keys, Docker socket
  (beyond the scoped front-desk), or other users' data.
- Resource limits per container (cpus/memory/pids). One greedy bot must not take the
  server down.
- The front-desk bot talks to Docker through a **scoped** socket proxy, not the raw
  Docker socket.
- Secrets (user bot tokens) are encrypted at rest and injected as container env vars.
- Backups daily; restore tested monthly. A backup you never restored is not a backup.
- Egress allowlist: client containers reach only api.telegram.org (nftables).
- v2 watchdog: anti-flapping state, JSONL log, Telegram alert webhook, dry-run mode.
- Web panel: manage your bots from the browser (login by chat_id + web password,
  CSRF, rate limiting, PBKDF2 passwords). Optional: front it with TLS reverse proxy.
- Allowlist: set `BH_ALLOWLIST_IDS` / `BH_ALLOWLIST_FILE` to admit only listed
  client chat_ids (managed agents for clients); the owner always passes.
- Disk quota per plan, checked before deploy; cap-drop ALL, no-new-privileges
  and log rotation on every client container.
- Daily backup with SHA-256 manifest (`operacion/respaldo-diario.sh`, 14-day
  rotation) and read-only monitoring (`operacion/monitoreo.py`).
- Linked operations notes with audit and generated index (`notas/`).
- Tests + CI without Docker or Telegram: `python3 -m unittest discover -s tests`.

### Status

Active guide and reference code, maintained with tests and CI. Examples are fictitious; no real clients, credentials or private data live in this repository.

### License

MIT — use it, modify it, run your service with it. Attribution appreciated, not required.

---

<a id="español"></a>
## Español

**Montá tu propio servicio de "hosting de bots" en tu VPS: tus usuarios suben sus bots
de Telegram (Python o JavaScript), tu servidor corre cada uno dentro de su propio
contenedor Docker aislado, y cada usuario controla sus bots desde tu bot-mostrador de
Telegram.**

Esta guía te enseña a construirlo **de forma segura**. La mayoría de los bots de
hosting de Telegram que vas a encontrar ejecutan el código de los usuarios directamente
en el host con los permisos del dueño — una sola subida maliciosa y se van tu servidor,
tus llaves SSH y tus datos. El punto entero de esta guía es la capa de aislamiento:
el código del usuario nunca toca tu host.

### Qué necesitás

- Un VPS Linux (Debian/Ubuntu) con al menos 2 GB de RAM libre (los bots son chicos;
  el límite es cuántos quieras alojar).
- Docker + Docker Compose instalados.
- Una cuenta de Telegram para crear **dos** bots con @BotFather: el **bot-mostrador**
  (el que la gente usa) y un bot de prueba para validar tu instalación.
- Conocimientos básicos de terminal.

### Arquitectura rápida

```
Usuario de Telegram ──▶ Bot-mostrador (tu VPS)
                          │  lee/escribe estado (SQLite)
                          │  habla con el daemon de Docker (socket unix acotado)
                          ▼
        ┌─────────────────────────────┐
        │  contenedor por usuario     │  sin red del host, raíz read-only,
        │  python:3.12-slim / node:20 │  límites cpu/mem/pids, volumen propio
        │  corre el bot del usuario   │  habla solo con api.telegram.org
        └─────────────────────────────┘
```

El bot de cada usuario corre en su propio contenedor: usuario no-root, sistema de
archivos read-only, límites de CPU/memoria/procesos, su propia red y volumen. El
bot-mostrador es el único puente, y nunca pasa los secretos de tu host a ningún
contenedor.

### La guía (paso a paso)

1. [Modelo de seguridad — por qué existe cada barrera](docs/security-model.md)
2. [Preparar el servidor — Docker, redes, usuarios](docs/01-preparar-servidor.md)
3. [Plantillas de contenedor para bots de usuarios](docker/README.md)
4. [El runner — crear/arrancar/parar/borrar contenedores de usuarios](runner/README.md)
5. [El bot-mostrador — código completo](mostrador/README.md)
6. [Planes, límites y cobros (opcional)](docs/planes.md)
7. [Watchdog, backups y mantenimiento](docs/operacion.md)
8. [Pruebas de aceptación — verificá que TU instalación es segura](docs/pruebas-aceptacion.md)
9. [Lista blanca de salida con nftables](docs/egress-allowlist.md)
10. [Modelo de amenazas](docs/amenazas-y-practicas.md)
11. [Mejoras aplicadas y changelog](docs/mejoras-aplicadas.md)
12. [Panel web para clientes y dueño](panel/README.md)
13. [Notas enlazadas de operacion](notas/README.md)
14. [Ejemplos ejecutables: compose + clientes de muestra](ejemplos/docker-compose.yml)

### Reglas de seguridad (negociables no)

- El código de usuarios corre como no-root dentro de su contenedor. Nunca como tu usuario.
- Los contenedores de usuarios no tienen acceso al filesystem del host, llaves SSH,
  socket de Docker (más allá del proxy acotado del mostrador), ni datos de otros usuarios.
- Límites de recursos por contenedor (cpus/memory/pids). Un bot hambriento no tumba el
  servidor.
- El bot-mostrador habla con Docker a través de un **proxy de socket acotado**, no del
  socket crudo de Docker.
- Los secretos (tokens de bots de usuarios) se cifran en reposo y se inyectan como
  variables de entorno del contenedor.
- Backups diarios; restauración probada mensualmente. Un backup que nunca restauraste
  no es un backup.
- Lista blanca de salida: los contenedores de clientes solo alcanzan api.telegram.org (nftables).
- Watchdog v2: estado antiflapping, log JSONL, aviso por webhook, modo dry-run.
- Panel web: gestiona tus bots desde el navegador (login por chat_id + clave web,
  CSRF, rate limiting, contraseñas PBKDF2). Opcional: ponelo detrás de TLS.
- Allowlist: `BH_ALLOWLIST_IDS` / `BH_ALLOWLIST_FILE` admite solo chat_id de
  clientes dados de alta (agentes gestionados para clientes); el dueno siempre pasa.
- Cuota de disco por plan verificada antes de desplegar; cap-drop ALL,
  no-new-privileges y rotacion de logs en cada contenedor de cliente.
- Respaldo diario con manifiesto SHA-256 (`operacion/respaldo-diario.sh`,
  rotacion 14 dias) y monitoreo de solo lectura (`operacion/monitoreo.py`).
- Notas enlazadas de operacion con auditoria e indice generado (`notas/`).
- Pruebas + CI sin Docker ni Telegram: `python3 -m unittest discover -s tests`.

### Estado

Guía y código de referencia activos, mantenidos con pruebas y CI. Los ejemplos son ficticios; en este repositorio no viven clientes reales, credenciales ni datos privados.

### Licencia

MIT — usala, modificala, corré tu servicio con ella. Atribución apreciada, no requerida.

---

## Estado y privacidad / Status and privacy

Guia y codigo de referencia en uso para agentes gestionados para clientes.
Sin credenciales, sin datos privados y sin clientes reales en este repo:
los ejemplos son ficticios y los secretos viven fuera, en el servidor.
Reference guide and code for managed agents for clients. No credentials, no
private data, no real clients in this repo: examples are fictitious and
secrets live outside it, on the server. Autor / Author: Lucas Mateo Tabares Franco.

<!-- donaciones-lucas-mateo -->
## Apoya este proyecto

Este proyecto es gratuito y de código abierto bajo su licencia, y seguirá siéndolo. Si te resulta útil y quieres apoyar el trabajo de Lucas Mateo Tabares Franco, puedes hacer una donación voluntaria. Donar no es requisito para usarlo, no compra funciones ni soporte, y no cambia la licencia.

- **Binance Pay ID (UID de Binance):** `73300140`

<details>
<summary>Donación con criptomonedas</summary>

- **USDT (red BEP20 / BNB Smart Chain):** `0x21a82b85832c9bd69f09481ade36322aff25d125`
- **BTC (red Bitcoin):** `16QGQmpUQBnkSLtwcQQk8oYvLP9Er6EJQT`
- **TRX (red Tron / TRC20; depósito mínimo >0,99 TRX):** `TT3zts896npdPcZgv8wTtJRQV7TJzSxaxv`

Usa únicamente la red indicada para cada activo; enviar por otra red puede causar la pérdida de los fondos.
</details>

<!-- donaciones-lucas-mateo -->
## Support this project

This project is free and open source under its license, and it will stay that way. If you find it useful and want to support the work of Lucas Mateo Tabares Franco, you may make a voluntary donation. Donating is not required to use it, does not buy features or support, and does not change the license.

- **Binance Pay ID (Binance UID):** `73300140`

<details>
<summary>Cryptocurrency donation</summary>

- **USDT (BEP20 / BNB Smart Chain network):** `0x21a82b85832c9bd69f09481ade36322aff25d125`
- **BTC (Bitcoin network):** `16QGQmpUQBnkSLtwcQQk8oYvLP9Er6EJQT`
- **TRX (Tron / TRC20 network; minimum deposit >0.99 TRX):** `TT3zts896npdPcZgv8wTtJRQV7TJzSxaxv`

Use only the network shown for each asset; sending on another network may cause loss of funds.
</details>
