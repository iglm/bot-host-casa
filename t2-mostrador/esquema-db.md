# Esquema de base de datos del mostrador (T2/T3) — SQLite

```sql
CREATE TABLE clientes (
    chat_id     INTEGER PRIMARY KEY,   -- chat id de Telegram del cliente
    nombre      TEXT,
    plan        TEXT DEFAULT 'gratis', -- gratis | basico | pro
    plan_vence  TEXT,                  -- ISO date, NULL si gratis
    creado      TEXT
);

CREATE TABLE bots (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id     INTEGER REFERENCES clientes(chat_id),
    nombre      TEXT,                  -- nombre dado por el cliente
    lenguaje    TEXT,                  -- python | node
    archivo     TEXT,                  -- ruta del volumen
    token_cif   TEXT,                  -- token de su bot, cifrado (Fernet)
    contenedor  TEXT,                  -- docker container name
    estado      TEXT DEFAULT 'parado', -- corriendo | parado | pausado-plan
    creado      TEXT
);

CREATE TABLE eventos (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id     INTEGER,
    tipo        TEXT,                  -- alta | baja | aviso_vence | pausa_plan | watchdog
    detalle     TEXT,
    fecha       TEXT
);
```

Reglas:
- El token del bot del cliente se cifra con Fernet (clave del dueño, vía flujo seguro,
  nunca en este repo) y entra al contenedor solo por variable de entorno.
- Los eventos quedan como registro auditable (quién, qué, cuándo).
