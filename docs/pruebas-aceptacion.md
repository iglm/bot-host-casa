# Pruebas de aceptación / Acceptance tests
# docs/pruebas-aceptacion.md

Corre TODAS estas pruebas antes de abrir tu servicio a un solo cliente real. Cada una
es mecánica: pasa o no pasa, sin "parece que sí".
Run ALL of these before opening your service to a single real client. Each one is
mechanical: pass or fail, no "looks fine".

## 1. Aislamiento del contenedor / Container isolation

```bash
# con tu bot de prueba corriendo:
docker exec bh-<chatid>-<botname> ls /srv 2>&1            # DEBE fallar (no existe /srv dentro)
docker exec bh-<chatid>-<botname> ls /root 2>&1           # DEBE fallar
docker exec bh-<chatid>-<botname> cat /etc/passwd | head  # ok: es SU /etc, no el del host
docker exec bh-<chatid>-<botname> ping -c1 <ip_interna_del_host>  # DEBE fallar (red aislada)
```

## 2. Límites de recursos / Resource limits

```bash
docker inspect bh-<chatid>-<botname> --format '{{.HostConfig.Memory}}'
# debe ser exactamente el limite del plan (268435456 = 256MB en free)
docker inspect bh-<chatid>-<botname> --format '{{.HostConfig.NanoCpus}}'
# 500000000 = 0.5 CPU
```

Y la prueba de estrés: dentro del contenedor, fuerza un bucle de memoria y verifica
que el contenedor muere (OOM) sin afectar al host:
And the stress test: inside the container, force a memory loop and verify the
container dies (OOM) WITHOUT affecting the host:

```bash
docker exec bh-<chatid>-<botname> python3 -c "x=[0]*10**9"
# el contenedor se reinicia/muere; tu host sigue vivo; free -m del host no cae en picada
```

## 3. Aislamiento entre clientes / Client-to-client isolation

Dos cuentas de Telegram (tuya y de un amigo, o dos chat ids de prueba):
Two Telegram accounts (yours and a friend's, or two test chat ids):

- B intenta `/iniciar <bot_de_A>` → "Ese bot no existe o no es tuyo."
- B intenta `/logs <bot_de_A>` → lo mismo.
- B revisa que no puede listar contenedores ni tocarlos por ningún comando.

## 4. Secretos / Secrets

```bash
# tras registrar un bot con token:
sqlite3 /srv/bot-host/data/mostrador.db "SELECT token_cif FROM bots LIMIT 1"
# DEBE ser texto cifrado (gAAAAA...), NO el token en claro
# y en los logs del mostrador nunca debe aparecer el token:
docker logs <mostrador> 2>&1 | grep -c "TU_TOKEN"   # DEBE dar 0
```

## 5. Persistencia / Persistence

```bash
sudo reboot
# tras levantar: docker ps muestra los bots con --restart according-to-plan;
# /misbots muestra los estados correctos (SQLite persistente).
```

## 6. Watchdog

Genera presión de memoria (contenedor de prueba con --memory=1g y bucle) y verifica:
el watchdog pausa el contenedor y registra en watchdog.log; el stack tuyo sigue vivo.

## 7. Backup y restauración / Backup & restore

```bash
# backup:
bash /srv/bot-host/runner/backup.sh
# restauracion de prueba:
mkdir /tmp/restore-test && tar xzf /srv/bot-host/backups/volumes-<fecha>.tgz -C /tmp/restore-test
# compara hashes: diff -r /tmp/restore-test/volumes/<bot> /srv/bot-host/volumes/<bot> && echo IGUAL
```

## Checklist final antes de abrir / Final checklist before opening

- [ ] Las 7 pruebas pasan / all 7 tests pass
- [ ] Términos de servicio publicados para tus usuarios / ToS published for users
- [ ] Datos de contacto de soporte funcionando / support contact works
- [ ] Backups automáticos activos y con restauración probada / backups active and restore tested
- [ ] Watchdog activo / watchdog active
- [ ] Tu stack personal (si convive en el host) con prioridad de recursos garantizada
- [ ] Una semana de operación con tus propios bots de prueba sin incidentes / one week of test operation
