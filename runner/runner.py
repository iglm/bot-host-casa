#!/usr/bin/env python3
"""BotHost runner - gestiona contenedores de bots de usuarios de forma aislada.
Autor: Lucas Mateo Tabares Franco (guia bot-host-casa). MIT.

Requisitos: Docker + docker-socket-proxy en http://127.0.0.1:2375 (ver docs/01).
"""
import os
import re
import shutil
import hashlib
import subprocess
from pathlib import Path

BASE = Path(os.environ.get("BH_BASE", "/srv/bot-host"))
VOLUMES = BASE / "volumes"
DATA = BASE / "data"
PROXY = os.environ.get("BH_DOCKER_URL", "http://127.0.0.1:2375")

PLAN_LIMITS = {
    "free":   {"cpus": "0.5", "mem": "256m", "disk_mb": 256, "pids": "50", "restart": "no"},
    "basic":  {"cpus": "0.75", "mem": "512m", "disk_mb": 512, "pids": "50", "restart": "unless-stopped"},
    "pro":    {"cpus": "1.5", "mem": "1g", "disk_mb": 1024, "pids": "100", "restart": "unless-stopped"},
}
LANGS = ("python", "node")

NAME_RE = re.compile(r"^[a-zA-Z0-9_-]{1,32}$")

def dir_mb(path) -> int:
    total = 0
    for f in Path(path).rglob("*"):
        if f.is_file() and not f.is_symlink():
            try:
                total += f.stat().st_size
            except OSError:
                pass
    return total // (1024 * 1024)

def _safe_name(chat_id: int, botname: str) -> str:
    if not isinstance(chat_id, int) or chat_id <= 0:
        raise ValueError("chat_id invalido.")
    if not NAME_RE.match(botname or ""):
        raise ValueError("Nombre de bot invalido: usa letras, numeros, - y _ (max 32).")
    return f"bh-{chat_id}-{botname}"

def _run(cmd: list, timeout: int = 120):
    env = dict(os.environ, DOCKER_HOST=PROXY)
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env)
    return p.returncode, (p.stdout + p.stderr)

def deploy(chat_id: int, botname: str, lang: str, plan: str, token: str) -> dict:
    if lang not in LANGS:
        raise ValueError("lenguaje invalido: python|node")
    if plan not in PLAN_LIMITS:
        raise ValueError("plan invalido: free|basic|pro")
    cname = _safe_name(chat_id, botname)
    vdir = VOLUMES / str(chat_id) / botname
    vdir.mkdir(parents=True, exist_ok=True)
    limits = PLAN_LIMITS[plan]
    usado = dir_mb(vdir)
    if usado > limits["disk_mb"]:
        raise ValueError(f"cuota de disco superada: {usado}MB > {limits['disk_mb']}MB del plan {plan}")
    img = "python:3.12-slim" if lang == "python" else "node:20-slim"
    cmd_entry = ["python", "/app/main.py"] if lang == "python" else ["node", "/app/main.js"]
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
        (vdir / "Dockerfile.bh").write_text(dockerfile.replace("\\n", "\n"))
        rc, out = _run(["docker", "build", "-t", tag, "-f", str(vdir / "Dockerfile.bh"), str(vdir)])
        if rc != 0:
            raise RuntimeError(f"build fallo: {out[-400:]}")
        image = tag
    _run(["docker", "rm", "-f", cname])
    rc, out = _run([
        "docker", "run", "-d",
        "--name", cname,
        "--user", "1000:1000",
        "--cpus", limits["cpus"],
        "--memory", limits["mem"],
        "--pids-limit", limits["pids"],
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges:true",
        "--log-opt", "max-size=10m", "--log-opt", "max-file=3",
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
        raise RuntimeError(f"docker run fallo: {out[-400:]}")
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
    stop(chat_id, botname)
    vdir = VOLUMES / str(chat_id) / botname
    if vdir.exists():
        shutil.rmtree(vdir)
