#!/usr/bin/env python3
"""BotHost mostrador - bot de Telegram que gestiona el hosting de bots.
Autor: Lucas Mateo Tabares Franco (guia bot-host-casa). MIT.
"""
import os, re, sqlite3, logging
from pathlib import Path
import secrets
import telebot
from cryptography.fernet import Fernet
from runner import runner
try:
    from mostrador.seguridad import autorizado, extraccion_segura, load_allowlist
except ImportError:  # ejecutado dentro de mostrador/
    from seguridad import autorizado, extraccion_segura, load_allowlist
ALLOWLIST = load_allowlist()

MOSTRADOR_TOKEN = os.environ["MOSTRADOR_TOKEN"]
FERNET_KEY = os.environ["BH_FERNET_KEY"]
fernet = Fernet(FERNET_KEY.encode())
DB = Path(os.environ.get("BH_DB", "/srv/bot-host/data/mostrador.db"))
OWNER_ID = int(os.environ.get("BH_OWNER_ID", "0"))

bot = telebot.TeleBot(MOSTRADOR_TOKEN)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("mostrador")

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
            plan_vence TEXT, web_salt TEXT, web_hash TEXT, creado TEXT DEFAULT (datetime('now')));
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

def es_owner(m): return OWNER_ID and m.from_user.id == OWNER_ID
def pasa_allowlist(m):
    if autorizado(m.from_user.id, ALLOWLIST, OWNER_ID):
        return True
    te_reply(m, "Este servicio es solo para clientes dados de alta. Contacta al dueno.")
    return False
def plan_de(chat_id):
    with db() as con:
        r = con.execute("SELECT plan FROM clientes WHERE chat_id=?", (chat_id,)).fetchone()
    return r["plan"] if r else "free"

MAX_BOTS = {"free": 1, "basic": 2, "pro": 5}
NOMBRE_RE = re.compile(r"^[a-zA-Z0-9_-]{1,32}$")

def te_reply(m, txt):
    bot.reply_to(m, txt, parse_mode="Markdown")

@bot.message_handler(commands=["start"])
def cmd_start(m):
    if not pasa_allowlist(m): return
    with db() as con:
        con.execute("INSERT OR IGNORE INTO clientes(chat_id,nombre) VALUES(?,?)",
                    (m.from_user.id, m.from_user.first_name or ""))
    te_reply(m, "👋 Bienvenido a *BotHost*.\n\n/misbots /subir /iniciar /parar /logs /plan\nReglas: nada de malware, spam o mineria.")

@bot.message_handler(commands=["misbots"])
def cmd_misbots(m):
    if not pasa_allowlist(m): return
    with db() as con:
        rows = con.execute("SELECT nombre,estado FROM bots WHERE chat_id=?",
                           (m.from_user.id,)).fetchall()
    if not rows:
        return te_reply(m, "No tenes bots. Usa /subir")
    te_reply(m, "Tus bots:\\n" + "\\n".join(f"* {r['nombre']} - {r['estado']}" for r in rows))

@bot.message_handler(commands=["plan"])
def cmd_plan(m):
    if not pasa_allowlist(m): return
    p = plan_de(m.from_user.id)
    te_reply(m, f"Plan: *{p}* - bots permitidos: {MAX_BOTS[p]}")

@bot.message_handler(commands=["logs"])
def cmd_logs(m):
    if not pasa_allowlist(m): return
    parts = (m.text or "").split()
    if len(parts) != 2:
        return te_reply(m, "Uso: /logs <nombre>")
    try:
        out = runner.logs(m.from_user.id, parts[1], tail=30)
        out = out[-3000:]
        out = re.sub(r"(TELEGRAM_BOT_TOKEN[=:]\s*)\S+", r"\1[REDACTED]", out)
        te_reply(m, f"Log:\n```\n{out or '(sin logs)'}\n```")
    except ValueError as e:
        te_reply(m, f"{e}")
    except Exception:
        te_reply(m, "El bot no esta corriendo o no existe.")

@bot.message_handler(commands=["iniciar", "parar"])
def cmd_control(m):
    if not pasa_allowlist(m): return
    cmd, _, nombre = m.text.partition(" ")
    nombre = nombre.strip()
    if not NOMBRE_RE.match(nombre):
        return te_reply(m, "Nombre invalido.")
    with db() as con:
        r = con.execute("SELECT 1 FROM bots WHERE chat_id=? AND nombre=?",
                        (m.from_user.id, nombre)).fetchone()
    if not r:
        return te_reply(m, "Ese bot no existe o no es tuyo.")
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
            te_reply(m, f"Bot `{nombre}` corriendo (plan {plan}).")
        else:
            runner.stop(m.from_user.id, nombre)
            with db() as con:
                con.execute("UPDATE bots SET estado='parado' WHERE chat_id=? AND nombre=?",
                            (m.from_user.id, nombre))
            te_reply(m, f"Bot `{nombre}` detenido.")
        log_event(m.from_user.id, cmd, nombre)
    except ValueError as e:
        te_reply(m, str(e))
    except Exception as e:
        te_reply(m, "Error interno.")
        log.error("control: %s", e)

ALTAS = {}
ALTAS_W = {}

@bot.message_handler(commands=["subir"])
def cmd_subir(m):
    if not pasa_allowlist(m): return
    ALTAS[m.from_user.id] = {"paso": "nombre"}
    te_reply(m, "1/3: Escribi el nombre de tu bot (letras, numeros, - _):")

@bot.message_handler(func=lambda m: m.from_user.id in ALTAS and ALTAS[m.from_user.id]["paso"] == "nombre", content_types=["text"])
def alta_nombre(m):
    st = ALTAS[m.from_user.id]
    nombre = m.text.strip()
    if not NOMBRE_RE.match(nombre):
        return te_reply(m, "Nombre invalido. Intenta de nuevo:")
    st["nombre"] = nombre
    st["paso"] = "archivo"
    te_reply(m, "2/3: Envia tu codigo como documento (.py, .js o .zip):")

@bot.message_handler(func=lambda m: m.from_user.id in ALTAS and ALTAS[m.from_user.id]["paso"] == "archivo", content_types=["document"])
def alta_archivo(m):
    st = ALTAS[m.from_user.id]
    doc = m.document
    nombre = doc.file_name or ""
    if not nombre.endswith((".py", ".js", ".zip")):
        return te_reply(m, "Formato no soportado: .py .js .zip")
    if (doc.file_size or 0) > 20 * 1024 * 1024:
        return te_reply(m, "Archivo demasiado grande (max 20 MiB).")
    st["lenguaje"] = "node" if nombre.endswith(".js") else "python"
    fi = bot.get_file(doc.file_id)
    vdir = runner.VOLUMES / str(m.from_user.id) / st["nombre"]
    vdir.mkdir(parents=True, exist_ok=True)
    dest = vdir / ("main.py" if nombre.endswith(".py") else
                   "main.js" if nombre.endswith(".js") else "subida.zip")
    bot.download_file(fi.file_path, str(dest))
    if nombre.endswith(".zip"):
        try:
            extraccion_segura(dest, vdir)
        except ValueError as e:
            dest.unlink(missing_ok=True)
            return te_reply(m, f"ZIP rechazado: {e}")
        dest.unlink(missing_ok=True)
        if (vdir / "main.js").exists() and not (vdir / "main.py").exists():
            st["lenguaje"] = "node"
    st["paso"] = "token"
    te_reply(m, "3/3: Envia el token de tu bot (de @BotFather). Se cifra; borra el mensaje despues.")

@bot.message_handler(func=lambda m: m.from_user.id in ALTAS and ALTAS[m.from_user.id]["paso"] == "token", content_types=["text"])
def alta_token(m):
    st = ALTAS[m.from_user.id]
    token = m.text.strip()
    if not re.match(r"^\d{6,}:[A-Za-z0-9_-]{30,}$", token):
        return te_reply(m, "No parece un token de BotFather. Intenta de nuevo o /cancelar.")
    chat_id = m.from_user.id
    plan = plan_de(chat_id)
    with db() as con:
        n = con.execute("SELECT COUNT(*) c FROM bots WHERE chat_id=?", (chat_id,)).fetchone()["c"]
    if n >= MAX_BOTS[plan]:
        del ALTAS[chat_id]
        return te_reply(m, f"Tu plan {plan} permite {MAX_BOTS[plan]} bot(s).")
    try:
        try:
            bot.delete_message(chat_id, m.message_id)
        except Exception:
            pass
        token_cif = fernet.encrypt(token.encode()).decode()
        with db() as con:
            con.execute("INSERT INTO bots(chat_id,nombre,lenguaje,token_cif,estado) VALUES(?,?,?,?, 'parado')",
                        (chat_id, st["nombre"], st["lenguaje"], token_cif))
        log_event(chat_id, "alta", st["nombre"])
        del ALTAS[chat_id]
        te_reply(m, f"Bot `{st['nombre']}` registrado. Arranca con /iniciar {st['nombre']}")
    except Exception as e:
        log.error("alta: %s", e)
        te_reply(m, "Error interno.")

@bot.message_handler(commands=["cancelar"])
def cmd_cancelar(m):
    ALTAS.pop(m.from_user.id, None)
    te_reply(m, "Cancelado.")


@bot.message_handler(commands=["webclave"])
def cmd_webclave(m):
    if not pasa_allowlist(m): return
    ALTAS_W[m.from_user.id] = {"paso": "clave"}
    te_reply(m, "Escribi tu clave web para el panel (min 8 caracteres). Se guarda hasheada; borra el mensaje despues.")

@bot.message_handler(func=lambda m: m.from_user.id in ALTAS_W and ALTAS_W[m.from_user.id]["paso"] == "clave", content_types=["text"])
def alta_webclave(m):
    clave = m.text.strip()
    if len(clave) < 8:
        return te_reply(m, "Minimo 8 caracteres. Intenta de nuevo:")
    try:
        bot.delete_message(m.from_user.id, m.message_id)
    except Exception:
        pass
    salt = secrets.token_bytes(16)
    import hashlib as _h
    h = _h.pbkdf2_hmac("sha256", clave.encode(), salt, 200_000).hex()
    with db() as con:
        con.execute("UPDATE clientes SET web_salt=?, web_hash=? WHERE chat_id=?",
                    (salt.hex(), h, m.from_user.id))
    del ALTAS_W[m.from_user.id]
    te_reply(m, "Clave web establecida. Ingresa al panel con tu chat_id y esa clave.")

@bot.message_handler(commands=["admin"])
def cmd_admin(m):
    if not es_owner(m):
        return
    with db() as con:
        clientes = con.execute("SELECT COUNT(*) c FROM clientes").fetchone()["c"]
        bots = con.execute("SELECT COUNT(*) c FROM bots").fetchone()["c"]
        corriendo = con.execute("SELECT COUNT(*) c FROM bots WHERE estado='corriendo'").fetchone()["c"]
    te_reply(m, f"Clientes: {clientes} - Bots: {bots} - Corriendo: {corriendo}")

@bot.message_handler(commands=["ping"])
def cmd_ping(m):
    te_reply(m, "pong")

if __name__ == "__main__":
    log.info("mostrador iniciando...")
    bot.infinity_polling(skip_pending=True)
