#!/usr/bin/env python3
"""Notas enlazadas para operar agentes gestionados para clientes. MIT.

Autor: Lucas Mateo Tabares Franco. Codigo propio, sin dependencias.
Cada nota Markdown lleva frontmatter minimo (id, tipo, etiquetas) y enlaces
[[id]] a otras notas. La herramienta audita enlaces rotos, huerfanas y
duplicados, y genera el indice con backlinks. Nunca guardes tokens ni datos
privados de clientes en notas versionadas: usa ids internos y ejemplos ficticios.

Uso:
  python3 notas/notas.py audit notas/ejemplos
  python3 notas/notas.py indice notas/ejemplos notas/ejemplos/INDICE.md
  python3 notas/notas.py plantilla cliente|incidente|mantenimiento <id>
"""
import re
import sys
from pathlib import Path

ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,63}$")
LINK_RE = re.compile(r"\[\[([a-z0-9][a-z0-9_-]*)\]\]")

PLANTILLAS = {
    "cliente": "---\nid: {id}\ntipo: cliente\netiquetas: [cliente, pendiente]\n---\n\n# Cliente {id}\n\n- Plan:\n- Bot:\n- Allowlist verificada: no\n- Respaldo: [[respaldo-diario]]\n- Incidentes: \n",
    "incidente": "---\nid: {id}\ntipo: incidente\netiquetas: [incidente]\n---\n\n# Incidente {id}\n\n- Fecha:\n- Contenedor afectado:\n- Causa:\n- Accion:\n- Prevencion:\n",
    "mantenimiento": "---\nid: {id}\ntipo: mantenimiento\netiquetas: [mantenimiento]\n---\n\n# Mantenimiento {id}\n\n- Ventana:\n- Alcance:\n- Verificacion posterior:\n- Respaldo previo: [[respaldo-diario]]\n",
}


def parse_nota(path):
    text = Path(path).read_text(encoding="utf-8")
    meta = {}
    if text.startswith("---\n"):
        fin = text.find("\n---", 4)
        if fin > 0:
            for line in text[4:fin].splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip()
    etiquetas = [t.strip() for t in meta.get("etiquetas", "").strip("[]").split(",") if t.strip()]
    return {"id": meta.get("id", ""), "tipo": meta.get("tipo", "nota"),
            "etiquetas": etiquetas, "enlaces": LINK_RE.findall(text),
            "ruta": str(path)}


def cargar(carpeta):
    return [parse_nota(p) for p in sorted(Path(carpeta).glob("*.md"))
            if p.name != "INDICE.md"]


def auditar(notas):
    ids = [n["id"] for n in notas]
    duplicados = sorted({i for i in ids if ids.count(i) > 1})
    conocidos = set(ids)
    rotos = sorted({(n["id"], e) for n in notas for e in n["enlaces"]
                    if e not in conocidos})
    enlazadas = {e for n in notas for e in n["enlaces"]}
    huerfanas = sorted(i for i in conocidos if i and i not in enlazadas)
    sin_id = sorted(n["ruta"] for n in notas if not ID_RE.match(n["id"] or ""))
    return {"notas": len(notas), "duplicados": duplicados,
            "rotos": rotos, "huerfanas": huerfanas, "sin_id": sin_id}


def generar_indice(notas):
    backlinks = {n["id"]: [] for n in notas}
    for n in notas:
        for e in n["enlaces"]:
            if e in backlinks:
                backlinks[e].append(n["id"])
    lineas = ["# Indice de notas (generado, no editar a mano)", ""]
    for n in sorted(notas, key=lambda x: x["id"]):
        tags = ", ".join(n["etiquetas"]) or "-"
        back = ", ".join(sorted(backlinks.get(n["id"], []))) or "-"
        lineas.append(f"- [[{n['id']}]] ({n['tipo']}) etiquetas: {tags} | "
                      f"enlazada desde: {back}")
    return "\n".join(lineas) + "\n"


def main(argv):
    if len(argv) >= 3 and argv[1] == "audit":
        r = auditar(cargar(argv[2]))
        print(f"notas={r['notas']} rotos={len(r['rotos'])} "
              f"huerfanas={len(r['huerfanas'])} duplicados={len(r['duplicados'])} "
              f"sin_id={len(r['sin_id'])}")
        for origen, destino in r["rotos"]:
            print(f"ROTO {origen} -> [[{destino}]]")
        return 1 if (r["rotos"] or r["duplicados"] or r["sin_id"]) else 0
    if len(argv) >= 4 and argv[1] == "indice":
        Path(argv[3]).write_text(generar_indice(cargar(argv[2])), encoding="utf-8")
        print(f"indice escrito en {argv[3]}")
        return 0
    if len(argv) >= 4 and argv[1] == "plantilla" and argv[2] in PLANTILLAS:
        if not ID_RE.match(argv[3]):
            print("id invalido: minusculas, numeros, - y _", file=sys.stderr)
            return 2
        print(PLANTILLAS[argv[2]].format(id=argv[3]), end="")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
