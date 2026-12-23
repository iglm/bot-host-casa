<p align="center"><a href="README.md">Español</a> · <a href="README.en.md">English</a> · <a href="README.zh-CN.md">中文简体</a> · <a href="README.pt.md">Português</a> · <a href="README.fr.md">Français</a> · <a href="README.de.md">Deutsch</a> · <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a> · <a href="README.ru.md">Русский</a> · <a href="README.hi.md">हिन्दी</a></p>

# BotHost Casa — Guía para montar tu propio hosting de bots de Telegram

**Montá tu propio servicio de "hosting de bots" en tu VPS: tus usuarios suben sus bots de Telegram (Python o JavaScript), tu servidor corre cada uno dentro de su propio contenedor Docker aislado, y cada usuario controla sus bots desde tu bot-mostrador de Telegram.**

Esta guía te enseña a construirlo **de forma segura**. La mayoría de los bots de hosting de Telegram que vas a encontrar ejecutan el código de los usuarios directamente en el host con los permisos del dueño — una sola subida maliciosa y se van tu servidor, tus llaves SSH y tus datos. El punto entero de esta guía es la capa de aislamiento: el código del usuario nunca toca tu host.

### Qué necesitás

- Un VPS Linux (Debian/Ubuntu) con al menos 2 GB de RAM libre (los bots son chicos; el límite es cuántos quieras alojar).
- Docker + Docker Compose instalados.
- Una cuenta de Telegram para crear **dos** bots con @BotFather: el **bot-mostrador** (el que la gente usa) y un bot de prueba para validar tu instalación.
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

El bot de cada usuario corre en su propio contenedor: usuario no-root, sistema de archivos read-only, límites de CPU/memoria/procesos, su propia red y volumen. El bot-mostrador es el único puente, y nunca pasa los secretos de tu host a ningún contenedor.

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
- Los contenedores de usuarios no tienen acceso al filesystem del host, llaves SSH, socket de Docker (más allá del proxy acotado del mostrador), ni datos de otros usuarios.
- Límites de recursos por contenedor (cpus/memory/pids). Un bot hambriento no tumba el servidor.
- El bot-mostrador habla con Docker a través de un **proxy de socket acotado**, no del socket crudo de Docker.
- Los secretos (tokens de bots de usuarios) se cifran en reposo y se inyectan como variables de entorno del contenedor.
- Backups diarios; restauración probada mensualmente. Un backup que nunca restauraste no es un backup.
- Lista blanca de salida: los contenedores de clientes solo alcanzan api.telegram.org (nftables).
- Watchdog v2: estado antiflapping, log JSONL, aviso por webhook, modo dry-run.
- Panel web: gestiona tus bots desde el navegador (login por chat_id + clave web, CSRF, rate limiting, contraseñas PBKDF2). Opcional: ponelo detrás de TLS.
- Allowlist: `BH_ALLOWLIST_IDS` / `BH_ALLOWLIST_FILE` admite solo chat_id de clientes dados de alta (agentes gestionados para clientes); el dueno siempre pasa.
- Cuota de disco por plan verificada antes de desplegar; cap-drop ALL, no-new-privileges y rotacion de logs en cada contenedor de cliente.
- Respaldo diario con manifiesto SHA-256 (`operacion/respaldo-diario.sh`, rotacion 14 dias) y monitoreo de solo lectura (`operacion/monitoreo.py`).
- Notas enlazadas de operacion con auditoria e indice generado (`notas/`).
- Pruebas + CI sin Docker ni Telegram: `python3 -m unittest discover -s tests`.

### Estado

Guía y código de referencia activos, mantenidos con pruebas y CI. Los ejemplos son ficticios; en este repositorio no viven clientes reales, credenciales ni datos privados.

### Licencia

MIT — usala, modificala, corré tu servicio con ella. Atribución apreciada, no requerida.

---

## Estado y privacidad

Guia y codigo de referencia en uso para agentes gestionados para clientes. Sin credenciales, sin datos privados y sin clientes reales en este repo: los ejemplos son ficticios y los secretos viven fuera, en el servidor. Autor: Lucas Mateo Tabares Franco.


---

<!-- m374-mapa-visual -->
## 🗺️ Mapa visual del repositorio

[![Last commit](https://img.shields.io/github/last-commit/iglm/bot-host-casa?style=flat-square)](https://github.com/iglm/bot-host-casa/commits) [![Repo size](https://img.shields.io/github/repo-size/iglm/bot-host-casa?style=flat-square)](https://github.com/iglm/bot-host-casa) [![Top language](https://img.shields.io/github/languages/top/iglm/bot-host-casa?style=flat-square)](https://github.com/iglm/bot-host-casa) [![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg?style=flat-square)](LICENSE) [![CI](https://github.com/iglm/bot-host-casa/actions/workflows/ci.yml/badge.svg)](https://github.com/iglm/bot-host-casa/actions/workflows/ci.yml)

Este mapa resume solo lo que el repositorio contiene de verdad hoy: 70 archivos en el árbol, lenguaje principal Python y licencia MIT. Los distintivos de arriba son dinámicos de GitHub (último commit, tamaño y lenguaje), no cifras escritas a mano; si algo cambia en el repo, el distintivo cambia solo.

### Arquitectura y flujo, de un vistazo

```mermaid
flowchart LR
  U["Usuario"]
  B["Bot de Telegram"]
  D["Contenedor Docker aislado"]
  P["Panel y operación"]
  V["Verificación y evidencia"]
  U --> B
  B --> D
  D --> P
  P --> V
```

| Qué quieres | Dónde está | Cómo se usa / cómo entrar |
|---|---|---|
| Contenedor Docker aislado | [`docker/`](docker/) | Abrir la carpeta o archivo enlazado y seguir su propio README o guía. |
| Documentación (docs/) | [`docs/`](docs/) | Abrir la carpeta o archivo enlazado y seguir su propio README o guía. |
| Ejemplos | [`ejemplos/`](ejemplos/) | Abrir la carpeta o archivo enlazado y seguir su propio README o guía. |
| Panel y operación | [`mostrador/`](mostrador/) | Abrir la carpeta o archivo enlazado y seguir su propio README o guía. |
| Documentación (docs/) | [`notas/`](notas/) | Abrir la carpeta o archivo enlazado y seguir su propio README o guía. |
| Panel y operación | [`operacion/`](operacion/) | Abrir la carpeta o archivo enlazado y seguir su propio README o guía. |
| Panel y operación | [`panel/`](panel/) | Abrir la carpeta o archivo enlazado y seguir su propio README o guía. |
| Bot de Telegram | [`runner/`](runner/) | Abrir la carpeta o archivo enlazado y seguir su propio README o guía. |
| Verificación y evidencia | [`tests/`](tests/) | Abrir la carpeta o archivo enlazado y seguir su propio README o guía. |

### Formas, plataformas y versiones reales

| Forma / plataforma | Dónde está | Nota honesta |
|---|---|---|
| Docker aislado | [docker/](docker/) | Detalle paso a paso en las secciones de arriba de este README. |
| Ejemplos | [ejemplos/](ejemplos/) | Detalle paso a paso en las secciones de arriba de este README. |

Autor: **Lucas Mateo Tabares Franco** · Licencia MIT · Repositorio: [`iglm/bot-host-casa`](https://github.com/iglm/bot-host-casa)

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
