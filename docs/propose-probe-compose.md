# Propose–Probe–Compose para agentes de clientes

Ideas cosechadas de google-research/harness2 (Apache 2.0); textos y
método propios de la casa, sin instalar ni ejecutar código ajeno.

Un agente de cliente no se mejora editando su prompt o su memoria
directo en producción. Se propone el cambio con hipótesis y métrica,
se prueba en un contenedor de sonda con las mismas cuotas duras de
disco/CPU/RAM y la misma allowlist, comparado contra la forma
anterior en la misma tarea, y solo se compone en el agente real si
la sonda ganó con evidencia registrada.

- Presupuesto de sondas por tamaño: S=1, M=3, L=5. Cada sonda gasta
  saldo del cliente: sin presupuesto no hay sonda.
- Guardarraíles y memoria del cliente nunca autoeditables: ni con
  sonda ganadora se componen sin verificador distinto del productor
  y aprobación explícita.
- Registro de lecciones por cliente, con evidencia y veredicto;
  lección sin evidencia no se registra y nunca mezcla datos entre
  clientes.
- Checklist de fallo en 8 componentes: prompt del sistema,
  guardarraíles, memoria, guía de herramientas, subagentes, skills,
  scripts y plugins, antes de culpar al modelo.
