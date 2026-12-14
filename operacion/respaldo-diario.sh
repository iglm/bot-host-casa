#!/usr/bin/env bash
# Respaldo diario de agentes gestionados para clientes. MIT.
# Autor: Lucas Mateo Tabares Franco.
# - Copia consistente de SQLite (backup API, no cp a secas si hay escritura).
# - Tar de volumenes + manifiesto SHA-256 verificable.
# - Rotacion con tope: 14 diarios. Nunca borra fuera de BH_BACKUPS.
# Uso: BH_BASE=/srv/bot-host bash operacion/respaldo-diario.sh
set -euo pipefail

BH_BASE="${BH_BASE:-/srv/bot-host}"
BH_BACKUPS="${BH_BACKUPS:-$BH_BASE/backups}"
RETENCION="${BH_BACKUP_RETENCION:-14}"
DIA="$(date +%F)"
DEST="$BH_BACKUPS/$DIA"
mkdir -p "$DEST"

# 1) SQLite consistente
if [ -f "$BH_BASE/data/mostrador.db" ]; then
  python3 - "$BH_BASE/data/mostrador.db" "$DEST/mostrador.db" <<'PY'
import sqlite3, sys
src, dst = sqlite3.connect(sys.argv[1]), sqlite3.connect(sys.argv[2])
with dst:
    src.backup(dst)
print("sqlite ok")
PY
fi

# 2) Volumenes de clientes (codigo y datos; sin seguir symlinks)
if [ -d "$BH_BASE/volumes" ]; then
  tar -czf "$DEST/volumes.tgz" -C "$BH_BASE" volumes
fi

# 3) Manifiesto verificable
( cd "$DEST" && sha256sum ./* > SHA256SUMS )
( cd "$DEST" && sha256sum -c SHA256SUMS >/dev/null )
echo "respaldo $DIA verificado en $DEST"

# 4) Rotacion con tope (solo carpetas AAAA-MM-DD dentro de BH_BACKUPS)
ls -1d "$BH_BACKUPS"/20[0-9][0-9]-[0-9][0-9]-[0-9][0-9] 2>/dev/null \
  | sort | head -n "-$RETENCION" | while read -r vieja; do
      case "$vieja" in "$BH_BACKUPS"/*) rm -rf -- "$vieja"; echo "rotado $vieja";; esac
    done

# Restauracion de prueba (mensual, manual):
#   mkdir /tmp/restore-test && tar xzf backups/<dia>/volumes.tgz -C /tmp/restore-test
#   (cd backups/<dia> && sha256sum -c SHA256SUMS)
