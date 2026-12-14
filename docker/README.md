# Plantillas de contenedor / Container templates
# docker/README.md

Un contenedor por bot de usuario, construido a partir de imágenes oficiales slim.
Aquí está el comando exacto que el runner ejecuta por cada bot.
One container per user bot, built from official slim images. This is the exact
command the runner executes per bot.

## Python (bots escritos en Python)

```bash
docker run -d \
  --name bh-<chatid>-<botname> \
  --user 1000:1000 \
  --cpus=<CPU_SEGUN_PLAN> \
  --memory=<RAM_SEGUN_PLAN> \
  --pids-limit=50 \
  --read-only \
  --tmpfs /tmp:size=32m,noexec,nosuid \
  --volume /srv/bot-host/volumes/<chatid>/<botname>:/app:rw \
  --network bothost-egress \
  --env TELEGRAM_BOT_TOKEN=<token_del_cliente> \
  --restart no \
  -w /app \
  python:3.12-slim \
  python /app/main.py
```

## Node.js (bots escritos en JavaScript)

```bash
docker run -d \
  --name bh-<chatid>-<botname> \
  --user 1000:1000 \
  --cpus=<CPU_SEGUN_PLAN> \
  --memory=<RAM_SEGUN_PLAN> \
  --pids-limit=50 \
  --read-only \
  --tmpfs /tmp:size=32m,noexec,nosuid \
  --volume /srv/bot-host/volumes/<chatid>/<botname>:/app:rw \
  --network bothost-egress \
  --env TELEGRAM_BOT_TOKEN=<token_del_cliente> \
  --restart no \
  -w /app \
  node:20-slim \
  node /app/main.js
```

## Por qué cada flag / Why each flag

| Flag | Por qué / Why |
|---|---|
| `--user 1000:1000` | No-root dentro del contenedor / non-root inside |
| `--cpus --memory --pids-limit` | Un bot hambriento no tumba el host / one greedy bot can't kill the host |
| `--read-only` | El código no puede alterar la imagen ni instalar puertas traseras / code can't tamper the image or install backdoors |
| `--tmpfs /tmp:size=32m,noexec,nosuid` | /tmp temporal y sin ejecución / disposable, non-executable /tmp |
| `--volume .../volumes/<chatid>/<bot>:/app` | Su código y datos, aislados por usuario / their code and data, isolated per user |
| `--network bothost-egress` | Solo salida a internet; sin red del host / internet egress only; no host network |
| `--env TELEGRAM_BOT_TOKEN=...` | El token entra por entorno del CONTENEDOR, no por archivo / token via container env, not files |
| `--restart no` | El auto-restart se controla por plan (Gratis no reinicia) / auto-restart controlled by plan |

## Dependencias del bot del usuario / User bot dependencies

Los bots de usuarios necesitan librerías (python-telegram-bot, telegraf, etc.). Dos
opciones:

1. **requirements.txt / package.json en el ZIP del usuario** (recomendado): el runner
   construye una imagen derivada por usuario con sus dependencias fijadas, y luego
   arranca el contenedor desde esa imagen. Reproducible y con dependencias congeladas.
2. Instalación en caliente en el volumen: más simple, pero el contenedor es read-only;
   se requiere un paso de build. Preferimos la opción 1 y el runner lo hace
   automáticamente.

El runner (ver `runner/README.md`) implementa la opción 1: detecta si el ZIP trae
`requirements.txt` o `package.json`, construye la imagen derivada (`bh-user-<hash>`)
y arranca el contenedor desde ella.
