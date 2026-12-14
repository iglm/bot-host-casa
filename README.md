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

### Licencia

MIT — usala, modificala, corré tu servicio con ella. Atribución apreciada, no requerida.
