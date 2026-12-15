# Permisos acotados para agentes de clientes — cosecha MuseLink (2026-12-14)

Crédito de ideas: Aenvo/MuseLink (MIT), rody8708/zendrhax-link (Apache-2.0) y darek225/muse-pc-app (MIT). Texto propio de Lucas Mateo Tabares Franco.

Para cada agente gestionado: token independiente por agente guardado solo como hash; alcance por carpetas y allowlist explícitos; comandos apagados por defecto y en sandbox con fallo cerrado; permisos bloquear/preguntar/permitir con perfiles que solo el dueño cambia; aprobación del dueño fuera de banda, el agente nunca se autoaprueba; red privada tipo Tailscale Serve antes que exposición pública; respaldo previo a cada edición con deshacer; auditoría con secretos redactados; pausa total por cliente que cancela trabajos sin tocar a los demás.
