# El bot-mostrador — código completo / The front-desk bot — full code
# mostrador/README.md

El bot-mostrador es el Telegram bot con el que tus usuarios interactúan: suben su bot,
lo arrancan, ven logs, gestionan su plan. Corre en TU host pero jamás expone el host:
habla con Docker solo vía el socket proxy, y con los datos vía SQLite en su propio
directorio.

## Código completo / Full code: `mostrador/mostrador.py`

````python
#!/usr/bin/env python3
"""BotHost mostrador - bot de Telegram que gestiona el hosting de bots.
Autor: Lucas Mateo Tabares Franco (guia bot-host-casa). MIT.

Variables de entorno requeridas:
  MOSTRADOR_TOKEN   - token del bot-mostrador (de @BotFather)
  BH_FERNET_KEY     - clave de cifrado para tokens de clientes (generar una vez:
                      python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
  BH_BASE           - base de datos y volúmenes (default /srv/bot-host)
"""
import os
import re
import json
import sqlite3
import logging
from pathlib import Path

import telebot
from cryptography.fernet import Fernet

from runner import runner  # el runner de esta guía (misma carpeta padre o PYTHONPATH)

MOSTRADOR_TOKEN = os.environ["MOSTRADOR_TOKEN"]
FERNET_KEY = os.environ["BH_FERNET_KEY"]
fernet = Fernet(FERNET_KEY.encode())

DB = Path(os.environ.get("BH_DB", "/srv/bot-host/data/mostrador.db"))
OWNER_ID = int(os.environ.get("BH_OWNER_ID", "0"))  # tu chat id

bot = telebot.TeleBot(MOSTRADOR_TOKEN)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("mostrador")

# ---------- DB ----------
def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    DB.parent.mkdir(parents=True, exist_ok=True)
    with db() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS clientes (
            chat_id INTEGER PRIMARY KEY, nombre TEXT, plan TEXT DEFAULT 'free',
            plan_vence TEXT, creado TEXT DEFAULT (datetime('now')));
        CREATE TABLE IF NOT EXISTS bots (
            id INTEGER PRIMARY KEY AUTOINCREMENT, chat_id INTEGER, nombre TEXT,
            lenguaje TEXT, token_cif TEXT, contenedor TEXT,
            estado TEXT DEFAULT 'parado', creado TEXT DEFAULT (datetime('now')));
        CREATE TABLE IF NOT EXISTS eventos (
            id INTEGER PRIMARY KEY AUTOINCREMENT, chat_id INTEGER, tipo TEXT,
            detalle TEXT, fecha TEXT DEFAULT (datetime('now')));
        """)
init_db()

def log_event(chat_id, tipo, detalle):
    with db() as con:
        con.execute("INSERT INTO eventos(chat_id,tipo,detalle) VALUES(?,?,?)",
                    (chat_id, tipo, detalle))

# ---------- helpers ----------
def es_owner(m): return OWNER_ID and m.from_user.id == OWNER_ID
def plan_de(chat_id):
    with db() as con:
        r = con.execute("SELECT plan FROM clientes WHERE chat_id=?", (chat_id,)).fetchone()
    return r["plan"] if r else "free"

MAX_BOTS = {"free": 1, "basic": 2, "pro": 5}
NOMBRE_RE = re.compile(r"^[a-zA-Z0-9_-]{1,32}$")

def te_reply(m, txt):
    bot.reply_to(m, txt, parse_mode="Markdown")

# ---------- comandos de cliente ----------
@bot.message_handler(commands=["start"])
def cmd_start(m):
    with db() as con:
        con.execute("INSERT OR IGNORE INTO clientes(chat_id,nombre) VALUES(?,?)",
                    (m.from_user.id, m.from_user.first_name or ""))
    te_reply(m,
        "👋 Bienvenido a *BotHost* — hosting de bots de Telegram.\n\n"
        "Comandos:\n"
        "/misbots — ver tus bots\n"
        "/subir — subir un bot (nombre + archivo .py/.js/.zip + token)\n"
        "/iniciar <nombre> — arrancar tu bot\n"
        "/parar <nombre> — detener tu bot\n"
        "/logs <nombre> — últimas líneas\n"
        "/plan — tu plan y límites\n\n"
        "Reglas: nada de malware, spam o minería. Violación = baja inmediata.")

@bot.message_handler(commands=["misbots"])
def cmd_misbots(m):
    with db() as con:
        rows = con.execute("SELECT nombre,estado FROM bots WHERE chat_id=?",
                           (m.from_user.id,)).fetchall()
    if not rows:
        return te_reply(m, "No tenés bots todavía. Usá /subir para crear uno.")
    te_reply(m, "🤖 Tus bots:\n" + "\n".join(f"• {r['nombre']} — {r['estado']}" for r in rows))

@bot.message_handler(commands=["plan"])
def cmd_plan(m):
    p = plan_de(m.from_user.id)
    te_reply(m, f"📦 Plan: *{p}* · bots permitidos: {MAX_BOTS[p]}\n"
                "Upgrade: contactá al dueño del servicio.")

@bot.message_handler(commands=["logs"])
def cmd_logs(m):
    parts = (m.text or "").split()
    if len(parts) != 2:
        return te_reply(m, "Uso: /logs <nombre>")
    try:
        out = runner.logs(m.from_user.id, parts[1], tail=30)
        out = out[-3000:] if len(out) > 3000 else out
        # redacción defensiva: nunca mostrar tokens
        out = re.sub(r"(TELEGRAM_BOT_TOKEN[=:]\s*)\S+", r"\1[REDACTED]", out)
        te_reply(m, "📜 Últimas líneas:\n```\n" + (out or "(sin logs)") + "\n```")
    except ValueError as e:
        te_reply(m, f"⚠️ {e}")
    except Exception:
        te_reply(m, "⚠️ El bot no está corriendo o no existe. Verificá /misbots.")

@bot.message_handler(commands=["iniciar", "parar"])
def cmd_control(m):
    cmd, _, nombre = m.text.partition(" ")
    nombre = nombre.strip()
    if not NOMBRE_RE.match(nombre):
        return te_reply(m, "⚠️ Nombre inválido.")
    with db() as con:
        r = con.execute("SELECT 1 FROM bots WHERE chat_id=? AND nombre=?",
                        (m.from_user.id, nombre)).fetchone()
    if not r:
        return te_reply(m, "⚠️ Ese bot no existe o no es tuyo.")
    try:
        if cmd == "/iniciar":
            with db() as con:
                b = con.execute("SELECT lenguaje,token_cif FROM bots WHERE chat_id=? AND nombre=?",
                                (m.from_user.id, nombre)).fetchone()
                plan = plan_de(m.from_user.id)
                token = fernet.decrypt(b["token_cif"].encode()).decode()
                info = runner.deploy(m.from_user.id, nombre, b["lenguaje"], plan, token)
                con.execute("UPDATE bots SET estado='corriendo',contenedor=? WHERE chat_id=? AND nombre=?",
                            (info["contenedor"], m.from_user.id, nombre))
            te_reply(m, f"🚀 Bot `{nombre}` corriendo (plan {plan}).")
        else:
            runner.stop(m.from_user.id, nombre)
            with db() as con:
                con.execute("UPDATE bots SET estado='parado' WHERE chat_id=? AND nombre=?",
                            (m.from_user.id, nombre))
            te_reply(m, f"🛑 Bot `{nombre}` detenido.")
        log_event(m.from_user.id, cmd, nombre)
    except ValueError as e:
        te_reply(m, f"⚠️ {e}")
    except Exception as e:
        te_reply(m, "⚠️ Error interno al procesar. Revisá los logs del servicio.")
        log.error("control %s %s: %s", cmd, nombre, e)

# ---------- alta de bot: flujo por pasos ----------
ALTAS = {}  # chat_id -> {"paso": "nombre|archivo|token", ...}

@bot.message_handler(commands=["subir"])
def cmd_subir(m):
    ALTAS[m.from_user.id] = {"paso": "nombre"}
    te_reply(m, "🛠️ Vamos a crear tu bot en 3 pasos.\n\n1️⃣ Escribí el *nombre* de tu bot "
                "(letras, números, - y _; máx 32):")

@bot.message_handler(func=lambda m: m.from_user.id in ALTAS and ALTAS[m.from_user.id]["paso"] == "nombre", content_types=["text"])
def alta_nombre(m):
    st = ALTAS[m.from_user.id]
    nombre = m.text.strip()
    if not NOMBRE_RE.match(nombre):
        return te_reply(m, "⚠️ Nombre inválido (letras, números, - y _; máx 32). Intentá de nuevo:")
    st["nombre"] = nombre
    st["paso"] = "archivo"
    te_reply(m, "2️⃣ Ahora enviá tu código como *documento* (.py, .js o .zip con main.py/main.js):")

@bot.message_handler(func=lambda m: m.from_user.id in ALTAS and ALTAS[m.from_user.id]["paso"] == "archivo", content_types=["document"])
def alta_archivo(m):
    st = ALTAS[m.from_user.id]
    doc = m.document
    nombre = doc.file_name or ""
    if not nombre.endswith((".py", ".js", ".zip")):
        return te_reply(m, "⚠️ Formato no soportado. Enviá .py, .js o .zip (con main.py o main.js dentro).")
    st["lenguaje"] = "python" if nombre.endswith(".py") or nombre.endswith(".zip") and "main.py" else "node"
    fi = bot.get_file(doc.file_id)
    vdir = runner.VOLUMES / str(m.from_user.id) / st["nombre"]
    vdir.mkdir(parents=True, exist_ok=True)
    bot.download_file(fi.file_path, str(vdir / "upload" + ("." + nombre.split(".")[-1])))
    # si es zip: descomprimir en el volumen
    if nombre.endswith(".zip"):
        import zipfile
        with zipfile.ZipFile(vdir / ("upload.zip")) as z:
            z.extractall(vdir)
        (vdir / "upload.zip").unlink(missing_ok=True)
    st["paso"] = "token"
    te_reply(m, "3️⃣ Último paso: enviá el *token* de tu bot (de @BotFather).\n\n"
                "🔒 Se cifra y se guarda; borra el mensaje después por seguridad.")

@bot.message_handler(func=lambda m: m.from_user.id in ALTAS and ALTAS[m.from_user.id]["paso"] == "token", content_types=["text"])
def alta_token(m):
    st = ALTAS[m.from_user.id]
    token = m.text.strip()
    if not re.match(r"^\d{6,}:[A-Za-z0-9_-]{30,}$", token):
        return te_reply(m, "⚠️ Eso no parece un token de @BotFather (formato 123456:ABC...). Intentá de nuevo o /cancelar.")
    chat_id = m.from_user.id
    plan = plan_de(chat_id)
    with db() as con:
        n = con.execute("SELECT COUNT(*) c FROM bots WHERE chat_id=?", (chat_id,)).fetchone()["c"]
    if n >= MAX_BOTS[plan]:
        del ALTAS[chat_id]
        return te_reply(m, f"⚠️ Tu plan {plan} permite {MAX_BOTS[plan]} bot(s). Upgrade para más.")
    try:
        try:
            bot.delete_message(chat_id, m.message_id)  # borrar el token del chat lo antes posible
        except Exception:
            pass
        token_cif = fernet.encrypt(token.encode()).decode()
        with db() as con:
            con.execute("INSERT INTO bots(chat_id,nombre,lenguaje,token_cif,estado) VALUES(?,?,?,?, 'parado')",
                        (chat_id, st["nombre"], st["lenguaje"], token_cif))
        log_event(chat_id, "alta", st["nombre"])
        del ALTAS[chat_id]
        te_reply(m, f"✅ Bot `{st['nombre']}` registrado. Arrancalo con /iniciar {st['nombre']}")
    except Exception as e:
        log.error("alta: %s", e)
        te_reply(m, "⚠️ Error interno. Intentá de nuevo.")

@bot.message_handler(commands=["cancelar"])
def cmd_cancelar(m):
    ALTAS.pop(m.from_user.id, None)
    te_reply(m, "Cancelado.")

# ---------- comandos del dueño ----------
@bot.message_handler(commands=["admin"])
def cmd_admin(m):
    if not es_owner(m):
        return
    with db() as con:
        clientes = con.execute("SELECT COUNT(*) c FROM clientes").fetchone()["c"]
        bots = con.execute("SELECT COUNT(*) c FROM bots").fetchone()["c"]
        corriendo = con.execute("SELECT COUNT(*) c FROM bots WHERE estado='corriendo'").fetchone()["c"]
    te_reply(m, f"👑 Clientes: {clientes} · Bots: {bots} · Corriendo: {corriendo}")

@bot.message_handler(commands=["ping"])
def cmd_ping(m):
    te_reply(m, "pong")

if __name__ == "__main__":
    log.info("mostrador iniciando...")
    bot.infinity_polling(skip_pending=True)
````

## Cómo correr el mostrador

```bash
# generar una clave de cifrado (una sola vez, guardarla fuera del repo)
python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

# instalar dependencias en el host (o en su propio contenedor)
pip install pyTelegramBotAPI cryptography

# correr (con tus variables)
export MOSTRADOR_TOKEN="token-del-mostrador"
export BH_FERNET_KEY="clave-generada"
export BH_OWNER_ID="tu-chat-id"
cd /srv/bot-host/guide/mostrador
python3 mostrador.py
````

## Criterios de aceptación (probados por vos antes de abrir a nadie)

1. Ciclo completo con tu bot de prueba: `/subir` → nombre → archivo → token →
   `/iniciar` → escribirle al bot de prueba y recibir respuesta → `/logs` muestra su
   salida → `/parar` → `/misbots` lo muestra como parado.
2. **Prueba en negativo de aislamiento**: dos cuentas de Telegram distintas; la
   cuenta B intenta `/iniciar` o `/logs` con el nombre del bot de la cuenta A →
   el mostrador responde "no existe o no es tuyo".
3. El token del cliente NUNCA aparece: borra su mensaje, no sale en `/logs` (regex
   REDACTED), no queda en la DB en claro (verifica con sqlite3 que `token_cif` no es
   el token en claro).
4. Reinicio del host: tras `docker restart` del mostrador, los estados siguen
   correctos (SQLite persistente).
