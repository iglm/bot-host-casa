# Notas enlazadas de operacion / Linked operations notes

Notas Markdown con `id` unico, tipo, etiquetas y enlaces `[[id]]` para operar
agentes gestionados para clientes: un cliente, un incidente o un mantenimiento
por nota, enlazados entre si. Codigo propio MIT (`notas.py`, sin dependencias).

```bash
python3 notas/notas.py audit notas/ejemplos
python3 notas/notas.py indice notas/ejemplos notas/ejemplos/INDICE.md
python3 notas/notas.py plantilla cliente cliente-001
```

Reglas: cero tokens, cero datos privados de clientes en notas versionadas;
ids internos y ejemplos ficticios. Las notas reales de clientes viven fuera
del repo publico, en el servidor, con la misma herramienta.
