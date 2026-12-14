#!/usr/bin/env python3
"""Helpers puros de seguridad del mostrador. MIT. Autor: Lucas Mateo Tabares Franco.

Sin dependencias externas: se pueden probar en CI sin Telegram ni Docker.
"""
import os
import zipfile
from pathlib import Path, PurePosixPath

MAX_ZIP_BYTES = 20 * 1024 * 1024      # 20 MiB comprimido
MAX_ZIP_FILES = 500
MAX_ZIP_UNCOMPRESSED = 100 * 1024 * 1024  # 100 MiB descomprimido


def parse_allowlist(raw: str) -> set:
    """'123, 456' -> {123, 456}. Ignora vacios; rechaza no numericos."""
    ids = set()
    for part in (raw or "").replace(";", ",").split(","):
        part = part.strip()
        if not part:
            continue
        if not part.lstrip("-").isdigit():
            raise ValueError(f"allowlist: id no numerico: {part!r}")
        ids.add(int(part))
    return ids


def load_allowlist(env=None) -> set:
    """BH_ALLOWLIST_IDS (coma) + BH_ALLOWLIST_FILE (un id por linea, # comenta)."""
    env = os.environ if env is None else env
    ids = parse_allowlist(env.get("BH_ALLOWLIST_IDS", ""))
    path = env.get("BH_ALLOWLIST_FILE", "")
    if path and Path(path).exists():
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            line = line.split("#", 1)[0].strip()
            if line:
                ids |= parse_allowlist(line)
    return ids


def autorizado(chat_id, allowlist, owner_id=0) -> bool:
    """El dueno siempre pasa. Sin allowlist configurada: abierto (guia publica).
    Con allowlist: solo ids listados (agentes gestionados para clientes)."""
    if owner_id and int(chat_id) == int(owner_id):
        return True
    if not allowlist:
        return True
    return int(chat_id) in allowlist


def extraccion_segura(zip_path, dest) -> list:
    """Extrae un ZIP rechazando path traversal, symlinks y bombas de descompresion.

    Devuelve la lista de rutas relativas extraidas. Nunca escribe fuera de dest.
    """
    zip_path, dest = Path(zip_path), Path(dest)
    if zip_path.stat().st_size > MAX_ZIP_BYTES:
        raise ValueError("ZIP demasiado grande (max 20 MiB).")
    dest.mkdir(parents=True, exist_ok=True)
    dest_real = dest.resolve()
    extraidos, total = [], 0
    with zipfile.ZipFile(zip_path) as z:
        infos = z.infolist()
        if len(infos) > MAX_ZIP_FILES:
            raise ValueError("ZIP con demasiados archivos (max 500).")
        for info in infos:
            nombre = info.filename
            if not nombre or nombre.endswith("/"):
                continue
            pure = PurePosixPath(nombre)
            if pure.is_absolute() or ".." in pure.parts:
                raise ValueError(f"Ruta insegura en ZIP: {nombre!r}")
            # symlink en ZIP: bits unix de tipo enlace
            if (info.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError(f"Symlink no permitido en ZIP: {nombre!r}")
            total += info.file_size
            if total > MAX_ZIP_UNCOMPRESSED:
                raise ValueError("ZIP descomprimido demasiado grande (max 100 MiB).")
            destino = (dest_real / Path(*pure.parts)).resolve()
            if dest_real not in destino.parents and destino != dest_real:
                raise ValueError(f"Ruta insegura en ZIP: {nombre!r}")
            destino.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as src, open(destino, "wb") as out:
                while True:
                    chunk = src.read(1024 * 256)
                    if not chunk:
                        break
                    out.write(chunk)
            extraidos.append(str(Path(*pure.parts)))
    return extraidos
