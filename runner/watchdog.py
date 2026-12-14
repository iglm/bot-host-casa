#!/usr/bin/env python3
"""BotHost watchdog v2 - proteccion del host y del stack del dueño.
Autor: Lucas Mateo Tabares Franco (guia bot-host-casa). MIT.

Mejoras sobre v1:
- Umbrales configurables por env.
- Solo toca contenedores cuyo nombre empieza con bh- (jamás contenedores del dueño).
- Consulta Docker por socket proxy (no socket crudo).
- Log estructurado JSON en data/watchdog.jsonl + aviso opcional por Telegram.
- Estado antiflapping: no re-pausa el mismo contenedor en < 15 minutos.
"""
import os
import json
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(os.environ.get("BH_BASE", "/srv/bot-host"))
DATA = BASE / "data"
PROXY = os.environ.get("BH_DOCKER_URL", "http://127.0.0.1:2375")
MIN_FREE_MB = int(os.environ.get("BH_MIN_FREE_MB", "400"))
FLAP_SECONDS = int(os.environ.get("BH_FLAP_SECONDS", "900"))
ALERT_URL = os.environ.get("BH_ALERT_URL", "")  # webhook opcional (ej: tu mostrador)
DRY_RUN = os.environ.get("BH_DRY_RUN", "0") == "1"

def docker_http(method: str, path: str):
    req = urllib.request.Request(PROXY + path, method=method)
    with urllib.request.urlopen(req, timeout=15) as r:
        body = r.read().decode()
        return json.loads(body) if body.strip() else {}

def host_free_mb() -> int:
    import subprocess
    out = subprocess.run(["free", "-m"], capture_output=True, text=True).stdout
    for line in out.splitlines():
        if line.startswith("Mem:"):
            # free -m: available es la columna 7
            return int(line.split()[6])
    return 10**9

def cliente_contenedores():
    """Solo contenedores bh-* (clientes). Nunca los del dueño."""
    conts = docker_http("GET", "/containers/json")
    return [c for c in conts if c["Names"][0].lstrip("/").startswith("bh-")]

def pausar(nombre: str):
    if DRY_RUN:
        return f"[dry-run] pausaria {nombre}"
    docker_http("POST", f"/containers/{nombre}/pause")
    return f"pausado {nombre}"

def main():
    DATA.mkdir(parents=True, exist_ok=True)
    flap_file = DATA / "watchdog_state.json"
    estado = {}
    if flap_file.exists():
        estado = json.loads(flap_file.read_text())

    free = host_free_mb()
    clientes = cliente_contenedores()
    if not clientes:
        return

    # contenedor de cliente mas grande por memoria
    stats = {}
    ids = ",".join(c["Id"] for c in clientes)
    try:
        stats = docker_http("GET", f"/containers/{ids}/stats?stream=false&one-shot=true")
        if isinstance(stats, dict) and "Id" in stats:
            stats = [stats]
    except Exception:
        stats = []

    mayor, mayor_mem = None, 0
    for s in stats:
        mem = s.get("memory_stats", {}).get("usage", 0)
        if mem > mayor_mem:
            mayor_mem = mem
            mayor = docker_http("GET", f"/containers/{s['Id']}/json")["Name"].lstrip("/")

    eventos = []
    if free < MIN_FREE_MB and mayor:
        now = time.time()
        last = estado.get(mayor, 0)
        if now - last > FLAP_SECONDS:
            if not DRY_RUN:
                try:
                    pausar(mayor)
                    eventos.append({
                        "tipo": "watchdog_pause",
                        "contenedor": mayor,
                        "mem_mb": mayor_mem // (1024*1024),
                        "free_mb": free,
                        "ts": datetime.now(timezone.utc).isoformat(),
                    })
                except Exception as e:
                    eventos.append({"tipo": "watchdog_error", "error": str(e),
                                    "ts": datetime.now(timezone.utc).isoformat()})
            estado[mayor] = now
            if ALERT_URL:
                try:
                    msg = f"[BotHost watchdog] free={free}MB < {MIN_FREE_MB}MB: pausado {mayor}"
                    urllib.request.urlopen(urllib.request.Request(
                        ALERT_URL, data=json.dumps({"text": msg}).encode(),
                        headers={"Content-Type": "application/json"}), timeout=10)
                except Exception:
                    pass

    if eventos:
        with open(DATA / "watchdog.jsonl", "a") as f:
            for ev in eventos:
                f.write(json.dumps(ev) + "\n")
    flap_file.write_text(json.dumps(estado))

if __name__ == "__main__":
    main()
