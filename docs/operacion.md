# Operación diaria / Ongoing operations
# docs/operacion.md

## Watchdog de convivencia / Host watchdog

Si tu VPS también corre otras cosas (tu sitio web, tu panel, tu stack personal), protege
lo tuyo con este chequeo periódico (cron cada minuto o systemd timer):
If your VPS also runs other things (your website, your panel, your personal stack), protect them
with this periodic check (cron every minute or a systemd timer):

```bash
#!/usr/bin/env bash
# /srv/bot-host/runner/watchdog.sh
MIN_FREE_MB=400   # memoria libre minima del host / minimum host free memory
FREE=$(free -m | awk '/^Mem:/{print $7}')
if [ "$FREE" -lt "$MIN_FREE_MB" ]; then
  # pausar el contenedor de cliente mas grande / pause the biggest client container
  BIGGEST=$(docker ps --filter "name=bh-" --format '{{.Names}} {{.MemUsage}}' 2>/dev/null | sort -k2 -hr | head -1 | awk '{print $1}')
  if [ -n "$BIGGEST" ]; then
    docker stop "$BIGGEST"
    echo "$(date -Iseconds) watchdog pauso $BIGGEST (free=$FREE MB)" >> /srv/bot-host/data/watchdog.log
  fi
fi
```

Regla dura: el watchdog NUNCA toca contenedores que no empiecen con `bh-` (los tuyos).
Hard rule: the watchdog NEVER touches containers that don't start with `bh-` (yours).

## Backups / Backups

```bash
#!/usr/bin/env bash
# /srv/bot-host/runner/backup.sh  (cron diario 03:00)
DAY=$(date +%F)
tar czf /srv/bot-host/backups/volumes-$DAY.tgz -C /srv/bot-host volumes
cp /srv/bot-host/data/mostrador.db /srv/bot-host/backups/mostrador-$DAY.db
find /srv/bot-host/backups -mtime +7 -delete    # retencion 7 dias / 7-day retention
```

**Un backup que nunca restauraste no es un backup.** Prueba mensual: restaura un
volumen al azar en /tmp y compara hashes. / **A backup you never restored is not a
backup.** Monthly test: restore a random volume to /tmp and compare hashes.

## Actualización de imágenes base / Base image updates

Mensual: `docker pull python:3.12-slim node:20-slim`, escanea con trivy
(`trivy image python:3.12-slim`) y re-despliega los bots afectados en una ventana de
mantenimiento que avises a tus usuarios.
Monthly: pull the slim images, scan with trivy, and redeploy affected bots in a
maintenance window announced to your users.

## Vigilancia de abuso / Abuse monitoring

Revisa semanalmente: CPU de cada contenedor (`docker stats --no-stream`), tamaño de
volúmenes y logs con actividad extraña. Un bot que golpea la API de Telegram a toda
hora te expone ANTE TELEGRAM como operador: tener términos de servicio claros y
banear rápido es parte del trabajo.
Weekly review: per-container CPU, volume sizes, weird logs. A bot hammering the
Telegram API around the clock exposes YOU to Telegram as the operator: clear terms
of service and fast bans are part of the job.
