#!/usr/bin/env python3
"""Monitoreo de agentes gestionados para clientes. MIT.

Autor: Lucas Mateo Tabares Franco. Solo lectura: nunca para ni borra nada
(eso es el watchdog). Revisa memoria libre del host, disco de volumenes por
cliente y contenedores bh-* via socket proxy. Salida JSONL + alerta webhook
opcional. Pensado para cron cada 5 minutos.

  BH_BASE=/srv/bot-host BH_DOCKER_URL=http://127.0.0.1:2375 \
  BH_MIN_FREE_MB=400 BH_DISK_WARN_MB=900 python3 operacion/monitoreo.py
"""
import json
import os
import subprocess
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(os.environ.get("BH_BASE", "/srv/bot-host"))
PROXY = os.environ.get("BH_DOCKER_URL", "http://127.0.0.1:2375")
MIN_FREE_MB = int(os.environ.get("BH_MIN_FREE_MB", "400"))
DISK_WARN_MB = int(os.environ.get("BH_DISK_WARN_MB", "900"))
ALERT_URL = os.environ.get("BH_ALERT_URL", "")


def host_free_mb():
    out = subprocess.run(["free", "-m"], capture_output=True, text=True).stdout
    for line in out.splitlines():
        if line.startswith("Mem:"):
            return int(line.split()[6])
    return 10 ** 9


def dir_mb(path):
    total = 0
    for p in Path(path).rglob("*"):
        if p.is_file() and not p.is_symlink():
            try:
                total += p.stat().st_size
            except OSError:
                pass
    return total // (1024 * 1024)


def contenedores_cliente(proxy=PROXY):
    """Solo bh-*; si el proxy no responde, lista vacia y error registrado."""
    try:
        with urllib.request.urlopen(proxy + "/containers/json?all=1", timeout=10) as r:
            conts = json.loads(r.read().decode() or "[]")
    except Exception as e:  # monitoreo no debe tumbar el cron
        return [], str(e)
    clientes = []
    for c in conts:
        nombre = (c.get("Names") or ["/"])[0].lstrip("/")
        if nombre.startswith("bh-"):
            clientes.append({"nombre": nombre, "estado": c.get("State", "?")})
    return clientes, ""


def evaluar(free_mb, volumenes_mb, min_free_mb=MIN_FREE_MB, disk_warn_mb=DISK_WARN_MB):
    alertas = []
    if free_mb < min_free_mb:
        alertas.append(f"memoria libre {free_mb}MB < {min_free_mb}MB")
    for nombre, mb in sorted(volumenes_mb.items()):
        if mb > disk_warn_mb:
            alertas.append(f"volumen {nombre} {mb}MB > {disk_warn_mb}MB")
    return alertas


def main():
    volumenes = {}
    raiz = BASE / "volumes"
    if raiz.exists():
        for chat in sorted(raiz.iterdir()):
            if chat.is_dir():
                for bot in sorted(chat.iterdir()):
                    if bot.is_dir():
                        volumenes[f"{chat.name}/{bot.name}"] = dir_mb(bot)
    clientes, error = contenedores_cliente()
    free = host_free_mb()
    alertas = evaluar(free, volumenes)
    if error:
        alertas.append(f"socket proxy no responde: {error}")
    evento = {"ts": datetime.now(timezone.utc).isoformat(), "free_mb": free,
              "contenedores": clientes, "volumenes_mb": volumenes,
              "alertas": alertas}
    data = BASE / "data"
    data.mkdir(parents=True, exist_ok=True)
    with open(data / "monitoreo.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(evento) + "\n")
    print(json.dumps(evento))
    if alertas and ALERT_URL:
        try:
            urllib.request.urlopen(urllib.request.Request(
                ALERT_URL, data=json.dumps({"text": "[BotHost] " + "; ".join(alertas)}).encode(),
                headers={"Content-Type": "application/json"}), timeout=10)
        except Exception:
            pass
    return 1 if alertas else 0


if __name__ == "__main__":
    raise SystemExit(main())
