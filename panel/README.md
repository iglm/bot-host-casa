# Panel web — especificación y configuración
# panel/README.md

El panel web complementa al bot-mostrador: mismos datos (SQLite compartido), mismo
runner, mismo aislamiento. Los clientes gestionan sus bots desde el navegador; el
dueño ve todo. **No sustituye al bot**: el alta de bots nuevos sigue por Telegram
(/subir), donde también se establece la clave web.
The web panel complements the front-desk bot: same data (shared SQLite), same runner,
same isolation. Clients manage their bots from the browser; the owner sees all.
**It does not replace the bot**: new bot onboarding stays on Telegram (/subir), where
the web password is also set.

## Instalación

```bash
pip install flask cryptography pyTelegramBotAPI   # cryptography ya usada por el mostrador

# generar secret de sesiones (una vez, fuera del repo)
python3 -c "import secrets; print(secrets.token_hex(32))"

# correr el panel
export BH_PANEL_SECRET="el-secret-generado"
export BH_PANEL_PASS="tu-contraseña-admin"
export BH_OWNER_ID="tu-chat-id"
export BH_FERNET_KEY="la-misma-clave-del-mostrador"
cd /srv/bot-host/guide/panel
python3 panel_web.py   # escucha en 127.0.0.1:8090
```

**Acceso desde internet (opcional)**: poné un reverse proxy con TLS delante (nginx +
Let's Encrypt o Caddy) apuntando a 127.0.0.1:8090. El panel jamás debe exponerse
directo sin TLS. El bot-mostrador agrega el comando /webclave para que el cliente
establezca su clave web:

```python
@bot.message_handler(commands=["webclave"])
def cmd_webclave(m):
    # el cliente envia su clave; se guarda con hash PBKDF2 (ver set_web_password en panel)
    ...
```

## Funcionalidad

**Cliente (con chat_id + clave web):**
- Dashboard con sus bots y **estado real del contenedor** (consultado al instante, no
  cacheado: distingue "parado" de "crasheado").
- Iniciar / Parar sus propios bots.
- Ver logs de sus bots (con redacción [REDACTED] de tokens).

**Dueño (con OWNER_ID + contraseña admin):**
- Dashboard global: todos los clientes y bots.
- Iniciar / Parar / **Eliminar** cualquier bot.
- Log de cualquier bot.

## Seguridad implementada

- Contraseñas hasheadas PBKDF2-SHA256 con salt por usuario (nunca texto plano).
- Sesiones firmadas Flask; cookies HttpOnly + SameSite=Lax.
- **CSRF token por sesión** en todos los formularios.
- **Rate limiting** (roadmap v3): máx 5 intentos de login por IP / 10 min;
  máx 30 acciones de control por usuario / hora. Excede → HTTP 429.
- Sin registro abierto: solo quien ya es cliente del mostrador puede entrar.
- El panel **nunca muestra tokens** (misma redacción que el mostrador).
- Enlaza por defecto a 127.0.0.1: para exponerlo, TLS delante obligatorio.

## Verificación mecánica (antes de usar en producción)

1. Cliente A no puede ver los bots del cliente B (dashboard distinto por sesión).
2. Acción cruzada `/accion/<chat_id_de_A>/<bot_de_A>/stop` logueado como B → **403**.
3. POST sin CSRF token → **400**.
4. 6 logins fallidos desde la misma IP → **429** en el sexto.
5. `/logs` de un bot con token en su salida → el token sale como [REDACTED].
6. `panel_web.py` compila y levanta sin la llave de Docker (falla solo al usar acciones,
   que es lo esperado si el socket proxy no está corriendo).

## Roadmap del panel (v3+)

- Subida de bots desde la web (con los mismos límites y cifrado que por Telegram).
- Gráficos de recursos por bot (docker stats históricos).
- Recuperación de clave web vía el bot-mostrador (el bot envía un código temporal).
- 2FA TOTP opcional para el admin.
