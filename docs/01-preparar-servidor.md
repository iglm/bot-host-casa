# Paso 1 — Preparar el servidor / Step 1 — Prepare the server

## Español

### 1. Requisitos

- VPS con Debian 12/Ubuntu 22.04+ y al menos 2 GB de RAM libre para los bots (además
  de lo que ya use tu servidor).
- Acceso SSH con sudo.
- 30–60 minutos.

### 2. Instalar Docker (si no lo tenés)

```bash
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER   # cerrar sesión y volver a entrar
docker --version                 # verificar
```

### 3. Crear la red aislada para bots de usuarios

```bash
docker network create --internal bothost-clients
# --internal: los contenedores de esta red NO pueden salir a internet por esta red.
# Para que los bots hablen con api.telegram.org creamos una segunda red con salida:
docker network create bothost-egress
```

Cada contenedor de usuario se conecta a **ambas**: `bothost-egress` (salida a
internet) y nada más. Nunca a la red del host ni a redes de otros servicios tuyos.

> Nota: si querés lista blanca estricta de destinos (solo api.telegram.org), se hace
> con iptables/nftables filtrando la interfaz de la red egress. Es opcional y
> avanzado; la guía funciona sin ello, pero es más seguro con ello.

### 4. Directorios en el host

```bash
sudo mkdir -p /srv/bot-host/{data,volumes,runner}
sudo chown -R $USER:$USER /srv/bot-host
```

- `data/` — base de datos del mostrador (SQLite) y clave de cifrado.
- `volumes/` — un subdirectorio por bot de cliente (su código y datos).
- `runner/` — scripts del runner.

### 5. Socket proxy de Docker (protección del mostrador)

El mostrador necesita crear contenedores, pero darle el socket crudo de Docker es
entregar root del host. Usamos un socket proxy:

```bash
docker run -d --name docker-socket-proxy \
  --network bothost-egress \
  -e CONTAINERS=1 -e IMAGES=1 -e NETWORKS=1 -e VOLUMES=0 -e POST=1 \
  -e ALLOW_START=1 -e ALLOW_STOP=1 -e ALLOW_RESTARTS=1 \
  -v /var/run/docker.sock:/var/run/docker.sock:ro \
  -p 127.0.0.1:2375:2375 \
  teqn/docker-socket-proxy:latest
```

El mostrador hablará con Docker vía `http://127.0.0.1:2375` y SOLO podrá hacer lo
permitido (contenedores, imágenes, redes; NO montar volúmenes del host, NO ejecutar
con privilegios extra).

### 6. Crear tus dos bots con @BotFather

1. `/newbot` → crea el **bot-mostrador** (el que la gente usará). Guarda su token.
2. `/newbot` → crea un **bot de prueba** para validar tu instalación. Guarda su token.
3. Envía el token del mostrador a tu servidor por el flujo seguro (variable de entorno
   del contenedor del mostrador; nunca en el código ni en el repo).

### 7. Clonar esta guía en tu servidor

```bash
git clone https://github.com/iglm/bot-host-casa.git /srv/bot-host/guide
cd /srv/bot-host/guide
```

Todo lo que sigue asume que estás en `/srv/bot-host/guide`.

## English

### 1. Requirements

- A VPS with Debian 12/Ubuntu 22.04+ and at least 2 GB free RAM for bots (on top of
  whatever your server already uses).
- SSH access with sudo.
- 30–60 minutes.

### 2. Install Docker (if you don't have it)

```bash
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER   # log out and back in
docker --version                 # verify
```

### 3. Create the isolated network for user bots

```bash
docker network create --internal bothost-clients
# --internal: containers on this network CANNOT reach the internet through it.
# For bots to reach api.telegram.org we create a second network with egress:
docker network create bothost-egress
```

Each user container connects to **bothost-egress** only (internet egress). Never to
the host network or networks of your other services.

> Note: for a strict destination allowlist (only api.telegram.org), use
> iptables/nftables filtering the egress interface. Optional and advanced; the guide
> works without it, but it is safer with it.

### 4. Host directories

```bash
sudo mkdir -p /srv/bot-host/{data,volumes,runner}
sudo chown -R $USER:$USER /srv/bot-host
```

- `data/` — front-desk database (SQLite) and encryption key.
- `volumes/` — one subdirectory per user bot (their code and data).
- `runner/` — runner scripts.

### 5. Docker socket proxy (protecting the front desk)

The front desk needs to create containers, but giving it the raw Docker socket hands
it root on the host. Use a socket proxy:

```bash
docker run -d --name docker-socket-proxy \
  --network bothost-egress \
  -e CONTAINERS=1 -e IMAGES=1 -e NETWORKS=1 -e VOLUMES=0 -e POST=1 \
  -e ALLOW_START=1 -e ALLOW_STOP=1 -e ALLOW_RESTARTS=1 \
  -v /var/run/docker.sock:/var/run/docker.sock:ro \
  -p 127.0.0.1:2375:2375 \
  teqn/docker-socket-proxy:latest
```

The front desk will talk to Docker via `http://127.0.0.1:2375` and can ONLY do the
allowed things (containers, images, networks; NO host volume mounts, NO extra
privileges).

### 6. Create your two bots with @BotFather

1. `/newbot` → create the **front-desk bot** (the one users will use). Save its token.
2. `/newbot` → create a **test bot** to validate your setup. Save its token.
3. Send the front-desk token to your server via the secure flow (env var of the
   front-desk container; never in code, never in the repo).

### 7. Clone this guide on your server

```bash
git clone https://github.com/iglm/bot-host-casa.git /srv/bot-host/guide
cd /srv/bot-host/guide
```

Everything below assumes you are in `/srv/bot-host/guide`.
