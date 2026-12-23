<p align="center"><a href="README.md">Español</a> · <a href="README.en.md">English</a> · <a href="README.zh-CN.md">中文简体</a> · <a href="README.pt.md">Português</a> · <a href="README.fr.md">Français</a> · <a href="README.de.md">Deutsch</a> · <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a> · <a href="README.ru.md">Русский</a> · <a href="README.hi.md">हिन्दी</a></p>

# BotHost Casa — Self-hosted Telegram Bot Hosting Guide

**Run your own "bot hosting" service on your VPS: your users upload their Telegram bots (Python or JavaScript), your server runs each one inside its own isolated Docker container, and every user controls their bots from your Telegram front-desk bot.**

This guide teaches you to build it **safely**. Most Telegram bot-hosting bots you will find run user code directly on the host with the owner's permissions — one malicious upload and your server, your SSH keys and your data are gone. The whole point of this guide is the isolation layer: user code never touches your host.

### What you need

- A Linux VPS (Debian/Ubuntu) with at least 2 GB RAM free (bots are small; the limit is how many you want to host).
- Docker + Docker Compose installed.
- A Telegram account to create **two** bots with @BotFather: the **front-desk bot** (the one users talk to) and one test bot to validate your setup.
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

Each user's bot runs in its own container: non-root user, read-only filesystem, CPU/memory/process limits, its own network and volume. The front-desk bot is the only bridge, and it never passes your host's secrets to any container.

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
- User containers have no access to your host filesystem, SSH keys, Docker socket (beyond the scoped front-desk), or other users' data.
- Resource limits per container (cpus/memory/pids). One greedy bot must not take the server down.
- The front-desk bot talks to Docker through a **scoped** socket proxy, not the raw Docker socket.
- Secrets (user bot tokens) are encrypted at rest and injected as container env vars.
- Backups daily; restore tested monthly. A backup you never restored is not a backup.
- Egress allowlist: client containers reach only api.telegram.org (nftables).
- v2 watchdog: anti-flapping state, JSONL log, Telegram alert webhook, dry-run mode.
- Web panel: manage your bots from the browser (login by chat_id + web password, CSRF, rate limiting, PBKDF2 passwords). Optional: front it with TLS reverse proxy.
- Allowlist: set `BH_ALLOWLIST_IDS` / `BH_ALLOWLIST_FILE` to admit only listed client chat_ids (managed agents for clients); the owner always passes.
- Disk quota per plan, checked before deploy; cap-drop ALL, no-new-privileges and log rotation on every client container.
- Daily backup with SHA-256 manifest (`operacion/respaldo-diario.sh`, 14-day rotation) and read-only monitoring (`operacion/monitoreo.py`).
- Linked operations notes with audit and generated index (`notas/`).
- Tests + CI without Docker or Telegram: `python3 -m unittest discover -s tests`.

### Status

Active guide and reference code, maintained with tests and CI. Examples are fictitious; no real clients, credentials or private data live in this repository.

### License

MIT — use it, modify it, run your service with it. Attribution appreciated, not required.

---

## Status and privacy

Reference guide and code for managed agents for clients. No credentials, no private data, no real clients in this repo: examples are fictitious and secrets live outside it, on the server. Author: Lucas Mateo Tabares Franco.


---

<!-- m374-mapa-visual -->
## 🗺️ Visual map of the repository

[![Last commit](https://img.shields.io/github/last-commit/iglm/bot-host-casa?style=flat-square)](https://github.com/iglm/bot-host-casa/commits) [![Repo size](https://img.shields.io/github/repo-size/iglm/bot-host-casa?style=flat-square)](https://github.com/iglm/bot-host-casa) [![Top language](https://img.shields.io/github/languages/top/iglm/bot-host-casa?style=flat-square)](https://github.com/iglm/bot-host-casa) [![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg?style=flat-square)](LICENSE) [![CI](https://github.com/iglm/bot-host-casa/actions/workflows/ci.yml/badge.svg)](https://github.com/iglm/bot-host-casa/actions/workflows/ci.yml)

This map summarises only what the repository really contains today: 70 files in the tree, main language Python and MIT licence. The badges above are dynamic GitHub badges (last commit, size and language), not hand-written figures; if the repo changes, the badge changes by itself.

### Architecture and flow at a glance

```mermaid
flowchart LR
  U["User"]
  B["Telegram bot"]
  D["Isolated Docker container"]
  P["Panel and operations"]
  V["Verification and evidence"]
  U --> B
  B --> D
  D --> P
  P --> V
```

| What you want | Where it is | How to use it / get in |
|---|---|---|
| Isolated Docker container | [`docker/`](docker/) | Open the linked folder or file and follow its own README or guide. |
| Documentation (docs/) | [`docs/`](docs/) | Open the linked folder or file and follow its own README or guide. |
| Examples | [`ejemplos/`](ejemplos/) | Open the linked folder or file and follow its own README or guide. |
| Panel and operations | [`mostrador/`](mostrador/) | Open the linked folder or file and follow its own README or guide. |
| Documentation (docs/) | [`notas/`](notas/) | Open the linked folder or file and follow its own README or guide. |
| Panel and operations | [`operacion/`](operacion/) | Open the linked folder or file and follow its own README or guide. |
| Panel and operations | [`panel/`](panel/) | Open the linked folder or file and follow its own README or guide. |
| Telegram bot | [`runner/`](runner/) | Open the linked folder or file and follow its own README or guide. |
| Verification and evidence | [`tests/`](tests/) | Open the linked folder or file and follow its own README or guide. |

### Real forms, platforms and versions

| Form / platform | Where it is | Honest note |
|---|---|---|
| Docker aislado | [docker/](docker/) | Step-by-step detail in the sections above in this README. |
| Ejemplos | [ejemplos/](ejemplos/) | Step-by-step detail in the sections above in this README. |

Author: **Lucas Mateo Tabares Franco** · MIT licence · Repository: [`iglm/bot-host-casa`](https://github.com/iglm/bot-host-casa)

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
