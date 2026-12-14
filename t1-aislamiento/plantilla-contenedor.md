# Plantilla de contenedor para bots de clientes (T1)

Un contenedor por bot de cliente. Ejemplo de arranque (lo automatiza el runner en T1):

```bash
docker run -d \
  --name bothost-cliente-<chatid>-<botname> \
  --user 1000:1000 \
  --cpus=0.5 \
  --memory=256m \
  --pids-limit=50 \
  --read-only \
  --tmpfs /tmp:size=32m \
  --volume /srv/bothost/clientes/<chatid>/<botname>:/app:rw \
  --network bothost-net \
  --env TELEGRAM_BOT_TOKEN=<token_del_cliente> \
  --restart unless-stopped \
  bothost-python:3.12-slim
```

Reglas del runner:
1. La red `bothost-net` es una bridge propia de Docker: los contenedores de clientes NO
   comparten red con el host ni con el stack de la casa. Salida a internet controlada.
2. `--read-only` en el sistema de archivos raíz del contenedor: el cliente solo escribe
   en su volumen /app.
3. Los límites de CPU/RAM según plan (Gratis 256m/0.5cpu, Básico 512m/0.75, Pro 1g/1.5).
4. El token del bot del cliente entra por `--env` del contenedor; en la DB se guarda
   cifrado; jamás en el repo ni en logs.
5. `--restart unless-stopped` solo para planes Básico y Pro (Gratis no auto-reinicia).
