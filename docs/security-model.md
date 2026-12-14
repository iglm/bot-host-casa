# Modelo de seguridad — por qué existe cada barrera
# Security model — why each barrier exists

Este documento explica el POR QUÉ de cada decisión de seguridad de la guía. Si vas a
montar un hosting de bots, entender esto es más importante que copiar los comandos.
This document explains the WHY behind every security decision. If you are going to run
a bot hosting service, understanding this matters more than copying commands.

## El enemigo: ejecutar código de extraños
## The enemy: running strangers' code

Cuando alguien sube un bot a tu servicio, te está entregando código que tú vas a
ejecutar. Ese código puede:
When someone uploads a bot to your service, they are handing you code that YOU will
execute. That code can:

- Leer archivos de tu servidor (claves SSH, bases de datos, configuraciones).
- Read your server's files (SSH keys, databases, configs).
- Escanear tu red interna y atacar otros servicios (tu panel, tu base de datos).
- Scan your internal network and attack other services (your panel, your DB).
- Minar criptomonedas y quemar tu CPU/factura.
- Mine cryptocurrency and burn your CPU/bill.
- Robar los bots y tokens de otros clientes si están a su alcance.
- Steal other clients' bots and tokens if they are within reach.
- Borrar todo, incluido tu sistema.
- Delete everything, including your system.

La defensa no es detectar código malicioso (es una carrera sin fin), sino **ejecutar
cualquier código en una jaula donde no haya nada que robar ni dañar**.
The defense is not detecting malicious code (an endless race), but **executing any
code inside a cage where there is nothing to steal or damage**.

## Las 6 barreras (de fuera hacia dentro)
## The 6 barriers (outside in)

### 1. Contenedor dedicado por bot
### 1. Dedicated container per bot

Cada bot de usuario corre en SU contenedor. Dos usuarios nunca comparten contenedor.
Si uno es atacado o se porta mal, el radio de daño es ese contenedor.
Each user's bot runs in ITS container. Two users never share a container. If one is
attacked or misbehaves, the blast radius is that container.

### 2. Usuario no-root dentro del contenedor
### 2. Non-root user inside the container

Incluso dentro del contenedor, el proceso corre como usuario sin privilegios. Si el
código escapa de la aplicación (ej. explota una librería), no tiene root en el
contenedor, lo que limita la escalada.
Even inside the container, the process runs unprivileged. If the code escapes the app
(e.g. exploits a library), it has no root in the container, limiting escalation.

### 3. Sistema de archivos raíz read-only
### 3. Read-only root filesystem

El contenedor arranca con `--read-only`: el código NO puede modificar la imagen base
ni instalar puertas traseras persistentes. Solo escribe en /tmp (tmpfs) y en su
volumen de datos.
The container starts with `--read-only`: the code CANNOT modify the base image or
install persistent backdoors. It only writes to /tmp (tmpfs) and its data volume.

### 4. Límites de recursos (cgroups)
### 4. Resource limits (cgroups)

`--cpus`, `--memory`, `--pids-limit`: un bot en bucle infinito, un minero o un fork
bomb consumen solo lo que su plan permite y el host sigue vivo. Sin límites, un solo
cliente malicioso tumba tu servidor entero.
`--cpus`, `--memory`, `--pids-limit`: an infinite loop, a miner or a fork bomb
consumes only what the plan allows and the host survives. Without limits, one
malicious client takes down your whole server.

### 5. Red aislada + salida controlada
### 5. Isolated network + controlled egress

Los contenedores de usuarios viven en una red Docker propia, SIN acceso a la red del
host ni a la red interna de tu casa (tu panel, tu base de datos, tus llaves). Su única
necesidad de red es hablar con la API de Telegram y servicios que el bot use; puedes
restringir salida con iptables/nftables si quieres lista blanca estricta.
User containers live in their own Docker network, WITHOUT access to the host network
or your home/internal network (your panel, DB, keys). Their only network need is the
Telegram API and services the bot uses; you can restrict egress with
iptables/nftables for a strict allowlist.

### 6. Socket de Docker acotado (socket proxy)
### 6. Scoped Docker socket (socket proxy)

El bot-mostrador necesita hablar con Docker para crear/arrancar contenedores. DARLE EL
SOCKET CRUDO DE DOCKER equivale a darle root al host (el socket permite montar el
filesystem del host dentro de un contenedor). La solución estándar: un **socket proxy**
(teqn/docker-socket-proxy o similar) que expone solo los endpoints permitidos
(contenedores: sí, imágenes: sí, montar volúmenes del host: NO).
The front-desk bot needs to talk to Docker to create/start containers. GIVING IT THE
RAW DOCKER SOCKET equals giving it root on the host (the socket can mount the host
filesystem inside a container). The standard fix: a **socket proxy**
(teqn/docker-socket-proxy or similar) exposing only allowed endpoints
(containers: yes, images: yes, host volume mounts: NO).

## Secretos de clientes
## Client secrets

Los tokens de los bots de tus clientes son secretos de ellos. Flujo correcto:
Your clients' bot tokens are their secrets. Correct flow:

1. El cliente envía su token una vez al bot-mostrador.
1. The client sends their token once to the front-desk bot.
2. El mostrador lo cifra (Fernet con clave fuera del repo) y guarda solo el cifrado.
2. The front-desk encrypts it (Fernet with a key kept out of the repo) and stores only
   the ciphertext.
3. Al arrancar el contenedor, el token entra por variable de entorno del CONTENEDOR.
3. At container start, the token enters as an env var of the CONTAINER.
4. Nunca se imprime en logs, ni en respuestas del chat, ni se escribe en el repo.
4. Never printed in logs, never in chat replies, never written to the repo.
5. Si el cliente cambia el token: se recifra y se recrea el contenedor.
5. If the client rotates the token: re-encrypt and recreate the container.

## Lo que el modelo NO defiende (honestidad)
## What this model does NOT defend (honesty)

- Código que abusa de la API de Telegram (spam masivo desde el bot del cliente): eso
  te expone ante Telegram como operador. Mitiga con términos de servicio claros y
  baneo rápido.
- Code abusing the Telegram API (mass spam from a client's bot): that exposes you to
  Telegram as an operator. Mitigate with clear ToS and fast bans.
- Vulnerabilidades de las imágenes base: mitiga actualizando mensualmente y escaneando
  con trivy.
- Base image vulnerabilities: mitigate with monthly updates and trivy scans.
- Un 0-day de Docker mismo: improbable, pero es el precio de ejecutar código ajeno.
  Un host dedicado SOLO para hosting de clientes (sin tu vida personal encima) es la
  medida extra que recomendamos si vas a escalar.
- A Docker 0-day itself: unlikely, but it is the price of running strangers' code. A
  dedicated host ONLY for client hosting (not your personal life on the same box) is
  the extra measure we recommend as you scale.
