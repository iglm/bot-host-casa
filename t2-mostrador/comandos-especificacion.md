# Comandos del bot mostrador (T2) — especificación de aceptación

Comandos del cliente:
- `/start` — alta, fuerza aceptar reglas (no correr malware, no minar, no spam).
- `/misbots` — lista de sus bots con estado.
- `/subir` — envía documento (.py, .js o .zip) + nombre del bot + su token (el token se
  borra del chat: el bot lo captura y lo guarda cifrado; recomendación de flujo: el
  cliente lo envía una vez y borra el mensaje).
- `/iniciar <nombre>` / `/parar <nombre>` — control de su contenedor.
- `/logs <nombre>` — últimas 30 líneas del contenedor.
- `/plan` — plan actual, fecha de vencimiento, límites.
- `/soporte` — contacto directo del dueño.

Comandos del dueño (solo OWNER_ID):
- `/admin` — panel: clientes activos, contenedores, recursos.
- `/matar <contenedor>` — fuerza baja.
- `/anunciar <texto>` — broadcast a todos.
- `/recursos` — uso real del host (protección del stack de la casa).

Criterios de aceptación T2 (mecánicos):
1. Ciclo completo en bot de prueba del dueño: subir → iniciar → /logs muestra líneas
   reales → parar → /misbots muestra estado persistente tras reinicio del host.
2. Un cliente NO puede iniciar/parar/ver logs del bot de otro (prueba en negativo con
   dos chat ids).
3. El token del cliente no aparece en ningún log ni respuesta del mostrador.
