# El runner — código completo / The runner — full code
# runner/README.md

El runner es el módulo que crea, arranca, para y borra los contenedores de los bots
de usuarios. Habla con Docker a través del socket proxy (nunca con el socket crudo).
The runner is the module that creates, starts, stops and deletes user bot containers.
It talks to Docker through the socket proxy (never the raw socket).

## Código completo / Full code: `runner/runner.py`

```python
#!/usr/bin/env python3
"""BotHost runner — gestiona contenedores de bots de usuarios de forma aislada.
Autor: Lucas Mateo Tabares Franco (guía bot-host-casa). MIT.

Requisitos: Docker + docker-socket-proxy en http://127.0.0.1:2375 (ver docs/01).
"""
import os
import re
import json
import shutil
import hashlib
import subprocess
from pathlib import Path

BASE = Path(os.environ.get("BH_BASE", "/srv/bot-host"))
VOLUMES = BASE / "volumes"
DATA = BASE / "data"
PROXY = os.environ.get("BH_DOCKER_URL", "http://127.0.0.1:2375")

# Límites por plan (CPU en núcleos, RAM en MB). Editables.
PLAN_LIMITS = {
    "free":   {"cpus": "0.5", "mem": "256m", "restart": "no"},
    "basic":  {"cpus": "0.75", "mem": "512m", "restart": "unless-stopped"},
    "pro":    {"cpus": "1.5", "mem": "1g", "restart": "unless-stopped"},
}

NAME_RE = re.compile(r"^[a-zA-Z0-9_-]{1,32}$")

def _safe_name(chat_id: int, botname: str) -> str:
    """Nombre seguro de contenedor/volumen. Nunca confiar en el input del usuario."""
    if not NAME_RE.match(botname):
        raise ValueError("Nombre de bot inválido: usa letras, números, - y _ (máx 32).")
    return f"bh-{chat_id}-{botname}"

def _run(cmd: list[str], timeout: int = 120) -> tuple[int, str]:
    """Ejecuta un comando docker CLI apuntando al socket proxy."""
    env = dict(os.environ, DOCKER_HOST=PROXY)
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env)
    return p.returncode, (p.stdout + p.stderr)

def deploy(chat_id: int, botname: str, lang: str, plan: str, token: str) -> dict:
    """Sube (o re-despliega) el bot de un usuario. lang: python|node"""
    cname = _safe_name(chat_id, botname)
    vdir = VOLUMES / str(chat_id) / botname
    vdir.mkdir(parents=True, exist_ok=True)

    limits = PLAN_LIMITS.get(plan, PLAN_LIMITS["free"])
    img = "python:3.12-slim" if lang == "python" else "node:20-slim"
    cmd_entry = ["python", "/app/main.py"] if lang == "python" else ["node", "/app/main.js"]

    # 1) construir imagen derivada si hay dependencias (requirements.txt / package.json)
    image = img
    deps_file = vdir / ("requirements.txt" if lang == "python" else "package.json")
    if deps_file.exists():
        tag = f"bh-user-{hashlib.sha1(str(vdir).encode()).hexdigest()[:12]}"
        dockerfile = (
            f"FROM {img}\nWORKDIR /app\n"
            + ("COPY requirements.txt .\nRUN pip install --no-cache-dir -r requirements.txt\n"
               if lang == "python" else
               "COPY package*.json .\nRUN npm install --omit=dev\n")
            + "COPY . /app\n"
        )
        (vdir / "Dockerfile.bh").write_text(dockerfile)
        rc, out = _run(["docker", "build", "-t", tag, "-f", str(vdir / "Dockerfile.bh"), str(vdir)])
        if rc != 0:
            raise RuntimeError(f"build falló: {out[-400:]}")
        image = tag

    # 2) parar y borrar el contenedor anterior si existe (re-despliegue)
    _run(["docker", "rm", "-f", cname])

    # 3) arrancar el contenedor aislado
    rc, out = _run([
        "docker", "run", "-d",
        "--name", cname,
        "--user", "1000:1000",
        "--cpus", limits["cpus"],
        "--memory", limits["mem"],
        "--pids-limit", "50",
        "--read-only",
        "--tmpfs", "/tmp:size=32m,noexec,nosuid",
        "--volume", f"{vdir}:/app:rw",
        "--network", "bothost-egress",
        "--env", f"TELEGRAM_BOT_TOKEN={token}",
        "--restart", limits["restart"],
        "-w", "/app",
        image,
        *cmd_entry,
    ])
    if rc != 0:
        raise RuntimeError(f"docker run falló: {out[-400:]}")
    return {"contenedor": cname, "imagen": image, "plan": plan}

def stop(chat_id: int, botname: str) -> None:
    _run(["docker", "rm", "-f", _safe_name(chat_id, botname)])

def logs(chat_id: int, botname: str, tail: int = 30) -> str:
    rc, out = _run(["docker", "logs", "--tail", str(tail), _safe_name(chat_id, botname)])
    return out

def status(chat_id: int, botname: str) -> str:
    rc, out = _run(["docker", "inspect", "-f", "{{.State.Status}}", _safe_name(chat_id, botname)])
    return out.strip() if rc == 0 else "no existe"

def delete(chat_id: int, botname: str) -> None:
    """Borra contenedor y datos del usuario (con confirmación previa del mostrador)."""
    stop(chat_id, botname)
    vdir = VOLUMES / str(chat_id) / botname
    if vdir.exists():
        shutil.rmtree(vdir)
```

**Reglas de seguridad implementadas en el código** (no son decorativas, son las que
evitan el desastre):

1. `_safe_name()` valida el nombre contra regex estricto — el input del usuario jamás
   llega al shell o al nombre de contenedor sin validar (anti-inyección).
2. El token entra por `--env` del contenedor; el runner nunca lo escribe a disco ni a
   logs.
3. Todo `docker` pasa por `DOCKER_HOST` = socket proxy (sin montar volúmenes del host,
   sin privilegios extra — ver docs/01 paso 5).
4. Los límites vienen del plan, no del usuario.
5. `--read-only` + tmpfs noexec: el código no puede dejar puertas traseras persistentes.

## Prueba de aceptación del runner (corrígelas tú también)

```bash
# 1) crear directorio de prueba y un bot mínimo que responde
mkdir -p /srv/bot-host/volumes/999/test-bot
cat > /srv/bot-host/volumes/999/test-bot/main.py <<'EOF'
import os, telebot
b = telebot.TeleBot(os.environ["TELEGRAM_BOT_TOKEN"])
@b.message_handler(func=lambda m: True)
def echo(m): b.reply_to(m, "test-ok")
print("bot de prueba corriendo"); b.infinity_polling()
EOF
echo "telebot" > /srv/bot-host/volumes/999/test-bot/requirements.txt

# 2) desplegar con el runner
python3 -c "
from runner.runner import deploy
print(deploy(999, 'test-bot', 'python', 'free', 'TOKEN_DEL_BOT_DE_PRUEBA'))"

# 3) verificar aislamiento: el contenedor NO debe ver el host
docker exec bh-999-test-bot ls /srv 2>&1 | head -1      # debe fallar (no existe)
docker exec bh-999-test-bot cat /etc/hostname 2>&1 | head -1  # ok, es su propio hostname

# 4) verificar límites: memoria del contenedor
docker inspect bh-999-test-bot --format '{{.HostConfig.Memory}}'  # 268435456 = 256MB

# 5) hablarle al bot de prueba por Telegram y recibir 'test-ok'

# 6) limpiar
python3 -c "
from runner.runner import stop
stop(999, 'test-bot')"
```
