#!/usr/bin/env python3
"""BotHost Panel Web — panel de gestión para clientes y dueño.
Autor: Lucas Mateo Tabares Franco (guía bot-host-casa). MIT.

Complemento web del bot-mostrador: mismos datos (SQLite), mismo runner,
mismo aislamiento. Los clientes se autentican con su chat_id de Telegram
+ una clave web que ellos mismos establecen desde el bot (/webclave).

Variables de entorno:
  BH_PANEL_SECRET   - clave de sesiones Flask (obligatoria; generar una vez)
  BH_PANEL_USER     - usuario admin del dueño (default: owner)
  BH_PANEL_PASS     - contraseña admin del dueño
  BH_OWNER_ID       - tu chat id de Telegram (para rol admin automático)
  BH_DB             - ruta de la DB compartida con el mostrador
  BH_BASE           - base de volúmenes (default /srv/bot-host)
  BH_DOCKER_URL     - socket proxy (default http://127.0.0.1:2375)
  BH_PORT           - puerto (default 8090, enlazar a 127.0.0.1 o a la red de admin)

Seguridad:
- Contraseñas hasheadas (PBKDF2-SHA256, salt por usuario).
- Sesiones firmadas por Flask; cookies HttpOnly + SameSite=Lax.
- CSRF token por sesión en todos los formularios POST.
- Rate limit por IP: máx 5 intentos de login / 10 min; acciones de control
  máx 30/hora por usuario (roadmap v3).
- El panel nunca muestra tokens; los logs pasan por la misma redacción [REDACTED].
- Sin registro abierto: el cliente existe solo si ya usó el bot-mostrador.
"""
import os
import re
import sqlite3
import hashlib
import secrets
import time
import html
import hmac
from functools import wraps
from pathlib import Path

from flask import (Flask, request, session, redirect, url_for,
                   render_template_string, flash, abort)

from runner import runner  # mismo runner de la guía

BASE = Path(os.environ.get("BH_BASE", "/srv/bot-host"))
DB = Path(os.environ.get("BH_DB", str(BASE / "data" / "mostrador.db")))
PANEL_SECRET = os.environ.get("BH_PANEL_SECRET") or secrets.token_hex(32)
OWNER_ID = int(os.environ.get("BH_OWNER_ID", "0"))
PANEL_USER = os.environ.get("BH_PANEL_USER", "owner")
PANEL_PASS = os.environ.get("BH_PANEL_PASS", "")
PANEL_PORT = int(os.environ.get("BH_PORT", "8090"))

app = Flask(__name__)
app.secret_key = PANEL_SECRET
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                  SESSION_COOKIE_SECURE=os.environ.get("BH_PANEL_TLS", "0") == "1",
                  SESSION_COOKIE_NAME="bh_session")

# ---------- rate limiting (roadmap v3) ----------
_login_tries = {}      # ip -> [timestamps]
_action_tries = {}     # (chat_id, tipo) -> [timestamps]

def rate_ok(key, limit, window, store):
    now = time.time()
    hits = [t for t in store.get(key, []) if now - t < window]
    if len(hits) >= limit:
        return False
    hits.append(now)
    store[key] = hits
    return True

def limit_actions(limit=30, window=3600):
    def deco(fn):
        @wraps(fn)
        def wrapper(*a, **kw):
            uid = session.get("chat_id")
            if not rate_ok((uid, fn.__name__), limit, window, _action_tries):
                abort(429)
            return fn(*a, **kw)
        return wrapper
    return deco

# ---------- auth ----------
def hash_pass(salt: bytes, password: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000).hex()

def set_web_password(chat_id: int, password: str):
    """Llamado desde el mostrador con /webclave (nunca desde la web abierta)."""
    salt = secrets.token_bytes(16)
    with db() as con:
        con.execute("UPDATE clientes SET web_salt=?, web_hash=? WHERE chat_id=?",
                    (salt.hex(), hash_pass(salt, password), chat_id))

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def current_user():
    chat_id = session.get("chat_id")
    if not chat_id:
        return None
    with db() as con:
        r = con.execute("SELECT chat_id, nombre, plan FROM clientes WHERE chat_id=?",
                        (chat_id,)).fetchone()
    if not r:
        return None
    return {"chat_id": r["chat_id"], "nombre": r["nombre"], "plan": r["plan"],
            "admin": r["chat_id"] == OWNER_ID}

def login_required(f):
    @wraps(f)
    def wrapper(*a, **kw):
        if not current_user():
            return redirect(url_for("login"))
        return f(*a, **kw)
    return wrapper

def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_hex(16)
    return session["_csrf"]

def check_csrf():
    tok = request.form.get("_csrf", "")
    if not tok or tok != session.get("_csrf"):
        abort(400)

MAX_BOTS = {"free": 1, "basic": 2, "pro": 5}
NOMBRE_RE = re.compile(r"^[a-zA-Z0-9_-]{1,32}$")

# ---------- vistas ----------
BASE_TPL = """
<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>BotHost Panel</title>
<style>
 body{font-family:system-ui,sans-serif;background:#0c0d10;color:#f4f4f4;margin:0;padding:24px}
 .card{background:#13151a;border:1px solid rgba(255,255,255,.09);border-radius:10px;padding:20px;margin-bottom:16px}
 table{width:100%;border-collapse:collapse}td,th{padding:8px;text-align:left;border-bottom:1px solid #222}
 .btn{display:inline-block;padding:6px 12px;border-radius:6px;background:#27272a;color:#fff;
      text-decoration:none;border:0;cursor:pointer}
 .btn.warn{background:#7f1d1d}.btn.ok{background:#14532d}
 .flash{background:#3f2d00;border:1px solid #a16207;padding:10px;border-radius:6px;margin-bottom:12px}
 small{color:#a1a1aa}
</style></head><body>
<h1>🤖 BotHost Panel</h1>
{% with msgs = get_flashed_messages() %}{% for m in msgs %}<div class="flash">{{m}}</div>{% endfor %}{% endwith %}
{{ body | safe }}
</body></html>
"""

def page(body):
    return render_template_string(BASE_TPL, body=body)

@app.route("/")
def index():
    u = current_user()
    if u:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        ip = request.remote_addr or "?"
        if not rate_ok(("login", ip), 5, 600, _login_tries):
            return page("<div class='flash'>Demasiados intentos. Esperá 10 minutos.</div>"), 429
        check_csrf()
        chat_id = request.form.get("chat_id", "").strip()
        password = request.form.get("password", "")
        if chat_id.startswith("@") or not chat_id.isdigit():
            flash("Tu chat_id es numérico (lo ves en el bot con /start o con @userinfobot).")
            return redirect(url_for("login"))
        chat_id = int(chat_id)
        admin_ok = bool(chat_id == OWNER_ID and PANEL_PASS and hmac.compare_digest(password, PANEL_PASS))
        with db() as con:
            r = con.execute("SELECT web_salt, web_hash FROM clientes WHERE chat_id=?",
                            (chat_id,)).fetchone()
        client_ok = False
        if r and r["web_salt"] and r["web_hash"]:
            client_ok = hmac.compare_digest(hash_pass(bytes.fromhex(r["web_salt"]), password), r["web_hash"])
        if admin_ok or client_ok:
            session["chat_id"] = chat_id
            session["_csrf"] = secrets.token_hex(16)
            _login_tries.pop(("login", ip), None)
            return redirect(url_for("dashboard"))
        flash("Credenciales incorrectas. La clave web se establece desde el bot con /webclave.")
        return redirect(url_for("login"))
    tpl = """
    <div class="card" style="max-width:420px">
      <h2>Ingresar</h2>
      <form method="post">
        <input type="hidden" name="_csrf" value="{{csrf}}">
        <p><label>chat_id de Telegram<br><input name="chat_id" style="width:100%" required></label></p>
        <p><label>Clave web<br><input name="password" type="password" style="width:100%" required></label></p>
        <button class="btn" type="submit">Ingresar</button>
      </form>
      <small>La clave web se establece desde el bot-mostrador con /webclave.
      Si sos el dueño, ingresá con tu OWNER_ID y la contraseña de admin.</small>
    </div>
    """
    return page(render_template_string(tpl, csrf=csrf_token()))

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():
    u = current_user()
    if u["admin"]:
        with db() as con:
            bots = con.execute("""SELECT b.*, c.chat_id, c.plan FROM bots b JOIN clientes c
                                  ON b.chat_id=c.chat_id ORDER BY b.creado DESC""").fetchall()
    else:
        with db() as con:
            bots = con.execute("SELECT bots.*, clientes.plan FROM bots JOIN clientes ON clientes.chat_id=bots.chat_id WHERE bots.chat_id=? ORDER BY bots.creado DESC",
                               (u["chat_id"],)).fetchall()
    rows = ""
    for b in bots:
        estado = runner.status(b["chat_id"], b["nombre"]) if b["estado"] == "corriendo" else b["estado"]
        acc = ""
        def form(accion, texto, clase):
            return (f"<form method='post' action='/accion/{b['chat_id']}/{b['nombre']}/{accion}' "
                    f"style='display:inline'><input type='hidden' name='_csrf' "
                    f"value='{csrf_token()}'><button class='btn {clase}'>{texto}</button></form> ")
        if b["estado"] == "corriendo":
            acc += form("stop", "Parar", "warn")
            acc += f"<a class='btn' href='/logs/{b['chat_id']}/{b['nombre']}'>Logs</a>"
        else:
            acc += form("start", "Iniciar", "ok")
        if u["admin"]:
            acc += form("delete", "Eliminar", "warn")
        rows += (f"<tr><td>{html.escape(str(b['nombre']))}</td><td>{b['chat_id']}</td>"
                 f"<td>{html.escape(str(b['lenguaje']))}</td><td>{html.escape(str(estado))}</td>"
                 f"<td>{html.escape(str(b['plan']))}</td><td>{acc}</td></tr>")
    body = f"""
    <div class="card">
      <p>Hola <b>{html.escape(str(u['nombre'] or u['chat_id']))}</b> (plan {html.escape(str(u['plan']))})
         · <a class="btn" href="/logout">Salir</a></p>
      <table><tr><th>Bot</th><th>Chat ID</th><th>Lenguaje</th><th>Estado real</th>
      <th>Plan</th><th>Acciones</th></tr>{rows or '<tr><td colspan="6">Sin bots</td></tr>'}</table>
    </div>
    <div class="card"><small>Para subir un bot nuevo usá el bot-mostrador de Telegram (/subir).
      Este panel gestiona los que ya tenés.</small></div>
    """
    return page(body)

@app.route("/accion/<int:chat_id>/<nombre>/<accion>", methods=["POST"])
@login_required
@limit_actions()
def accion(chat_id, nombre, accion):
    check_csrf()
    u = current_user()
    if not u["admin"] and u["chat_id"] != chat_id:
        abort(403)
    if not NOMBRE_RE.match(nombre) or accion not in ("start", "stop", "delete"):
        abort(400)
    with db() as con:
        b = con.execute("SELECT lenguaje,token_cif FROM bots WHERE chat_id=? AND nombre=?",
                        (chat_id, nombre)).fetchone()
    if not b:
        abort(404)
    try:
        if accion == "start":
            plan = u["plan"] if u["chat_id"] == chat_id else "basic"
            token = b["token_cif"]  # se descifra en el runner vía helper
            from cryptography.fernet import Fernet
            key = os.environ["BH_FERNET_KEY"]
            token = Fernet(key.encode()).decrypt(token.encode()).decode()
            runner.deploy(chat_id, nombre, b["lenguaje"], plan, token)
            with db() as con:
                con.execute("UPDATE bots SET estado='corriendo' WHERE chat_id=? AND nombre=?",
                            (chat_id, nombre))
        elif accion == "stop":
            runner.stop(chat_id, nombre)
            with db() as con:
                con.execute("UPDATE bots SET estado='parado' WHERE chat_id=? AND nombre=?",
                            (chat_id, nombre))
        elif accion == "delete":
            runner.delete(chat_id, nombre)
            with db() as con:
                con.execute("DELETE FROM bots WHERE chat_id=? AND nombre=?", (chat_id, nombre))
        flash(f"Acción {accion} aplicada a {nombre}.")
    except Exception as e:
        app.logger.error("accion %s %s: %s", accion, nombre, e)
        flash("Error interno aplicando la acción.")
    return redirect(url_for("dashboard"))

@app.route("/logs/<int:chat_id>/<nombre>")
@login_required
@limit_actions()
def logs(chat_id, nombre):
    u = current_user()
    if not u["admin"] and u["chat_id"] != chat_id:
        abort(403)
    if not NOMBRE_RE.match(nombre):
        abort(400)
    out = runner.logs(chat_id, nombre, tail=60)
    out = re.sub(r"(TELEGRAM_BOT_TOKEN[=:]\s*)\S+", r"\1[REDACTED]", out)
    body = f"""<div class="card"><h2>Logs {html.escape(nombre)}</h2>
    <pre style="white-space:pre-wrap">{html.escape(out[-6000:]) or '(sin logs)'}</pre>
    <a class="btn" href="/dashboard">Volver</a></div>"""
    return page(body)

if __name__ == "__main__":
    # Enlazar SOLO a loopback o red de admin; jamás 0.0.0.0 sin TLS delante.
    app.run(host="127.0.0.1", port=PANEL_PORT)
