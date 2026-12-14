# BotHost Casa — Hosting de bots en servidor propio

**Autor:** Lucas Mateo Tabares Franco · **Fecha:** 2026-12-14 · **Estado:** PLAN aprobado por Lucas («ME INTERESA Y MUCHO CREA UN REPO EN GITHUB SOBRE ESO»)

## Qué es este proyecto

Plataforma de **alquiler de espacio para bots de Telegram** en el servidor propio de la casa: los clientes suben su código (Python o JavaScript), el servidor lo ejecuta aislado en su propio contenedor Docker, y cada cliente controla su bot desde un bot-mostrador de Telegram. El dueño cobra por suscripción con planes de límites.

Una idea nueva y propia de Lucas Mateo Tabares Franco: un mini-PaaS de bolsillo (como un Railway/Heroku personal) construido con el método de seguridad de la casa.

## Principio de diseño

Hosting de código ajeno es un negocio de confianza. La confianza se construye con aislamiento real, no con escaneos cosméticos: cada bot de cliente corre en su propio contenedor Docker sin capacidad de tocar el host, la red de la casa, ni los datos de otros clientes. La barrera es arquitectónica, no una lista de palabras prohibidas.

## Arquitectura (por tandas)

### Tanda 1 — Aislamiento (la base, sin esto no hay nada)
- Plantilla de contenedor por cliente: Python 3.12-slim o Node 20-slim, usuario no-root.
- Límites hard: `--cpus=0.5 --memory=256m --pids-limit=50` por bot (configurables por plan).
- Red: bridge interna por cliente, sin acceso al host ni a la red de la casa. Solo salida a internet (para que los bots de los clientes hablen con la API de Telegram).
- Volumen propio por cliente para sus datos; nada compartido.
- El código del cliente jamás se monta en rutas del host fuera de su volumen.

### Tanda 2 — Mostrador (bot de Telegram del dueño)
- Comandos: `/start`, `/misbots`, `/subir` (documento .py/.js/.zip), `/iniciar`, `/parar`, `/logs`, `/plan`, `/soporte`.
- Registro y login ligado al chat id del cliente; panel de admin del dueño aparte.
- Estado en SQLite (misma filosofía que la casa): clientes, bots, plan, estado del contenedor.
- Los logs del bot del cliente se leen del contenedor (docker logs), nunca se montan en el chat completo: cola con las últimas N líneas.

### Tanda 3 — Facturación y planes
- Planes sugeridos (decisión final de Lucas): **Gratis** 1 bot / 256 MB RAM / sin auto-restart · **Básico** 2 bots / 512 MB / auto-restart · **Pro** 5 bots / 1 GB / prioridad.
- Cobro: transferencia/Nequi/PayPal manual al inicio (sin pasarela automática hasta que Lucas decida); suscripción registrada en SQLite con fecha de vencimiento y aviso automático 3 días antes.
- Si el plan vence: los bots se pausan (no se borra código) y el cliente recibe aviso.

### Tanda 4 — Operación y límites del dueño
- Comandos de admin: listar clientes y contenedores, recursos usados, matar contenedor, anunciar mantenimiento.
- Watchdog: si el host queda sin memoria libre > umbral, pausa el bot más grande y avisa (protección del stack de la casa que convive en el mismo servidor).
- **Regla de convivencia dura**: el stack de la casa (GemBridge, n8n, cerebro, llaves SSH) vive en el mismo host. Los contenedores de clientes NUNCA ven esa red ni esos volúmenes; el host reserva memoria mínima para el stack antes que para clientes.

## Seguridad — compuertas duras de la casa

1. El código de clientes NUNCA corre con permisos del host ni del dueño. Solo usuario no-root en contenedor.
2. Sin acceso a secretos de la casa: las llaves SSH, tokens y el cerebro están fuera del alcance por diseño de red y volúmenes.
3. Secretos de los clientes (tokens de sus bots): se pasan al contenedor por variable de entorno del contenedor, se guardan cifrados en SQLite (clave del dueño por flujo seguro, nunca en el repo).
4. Cuota de red: los bots de clientes solo hablan con api.telegram.org y dominios que el dueño autorice por plan (lista blanca opcional).
5. Actualizaciones de imágenes base mensuales; escaneo de la imagen con trivy antes de cada release.
6. Backups diarios de los volúmenes de clientes y de la DB del mostrador, fuera del mismo disco si hay volumen adicional.
7. Implementación 100% propia de la casa: sin código de terceros, sin plantillas ajenas.

## Plan de trabajo (tandas revisables, verificador distinto del productor)

| Tanda | Entregable | Criterio de aceptación mecánico |
|---|---|---|
| T1 | Plantilla contenedor + runner de bots + límites | Bot de prueba del dueño corre aislado; `--memory` respetado; sin acceso a red interna del host (prueba en negativo) |
| T2 | Bot mostrador con los 7 comandos + SQLite | Ciclo completo: subir → iniciar → /logs → parar → listar; logs legibles; estado persistente tras reinicio |
| T3 | Planes, vencimientos y avisos | Cliente fake con plan vencido se pausa solo; aviso 3 días antes registrado |
| T4 | Watchdog + admin + backups | Matanza automática en memoria crítica probada; backup restaurado con éxito en prueba |

Cada tanda: producción de un agente, verificación de otro, pruebas en el servidor con cargas falsas antes de abrir a nadie.

## Decisiones que solo toma Lucas (puerta roja)

- Precios y cobro real (aparece en este repo como propuesta, no se cobra nada sin palabra).
- Cuántos clientes máximo en el servidor actual (propuesta inicial: 20 bots en contenedores de 256-512 MB; el host tiene margen medido el 2026-12-14).
- Cuándo abrir a clientes reales (después de las 4 tandas + 1 semana de operación con bots de prueba del dueño).
- Dominio/URL pública si se quiere página de venta (hoy no hay nada público).
- Pasarela de pago automática (hoy todo manual).

## Estado

- [x] 2026-12-14 — Plan completo y aprobación de Lucas de crear el repo.
- [ ] T1 aislamiento (pendiente de palabra «arranca» de Lucas)
- [ ] T2 mostrador
- [ ] T3 facturación
- [ ] T4 operación

## Licencia

Propietario: Lucas Mateo Tabares Franco. Uso interno de la casa; no se publica como open source sin su palabra.
