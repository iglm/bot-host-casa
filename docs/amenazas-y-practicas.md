# Modelos de amenaza y mejores prácticas aplicadas al proyecto
# Threat model & security best practices applied here
# docs/amenazas-y-practicas.md

Este proyecto usa sus propias skills de seguridad para revisarse. Documento vivo:
cada mejora nueva de seguridad nace aquí.
This project uses its own security skills to review itself. Living document: every
new security improvement starts here.

## Amenazas consideradas / Threats considered

| Amenaza | Vector | Mitigación en esta guía |
|---|---|---|
| Escape de contenedor (container escape) | kernel exploit, privileged container | contenedores sin privilegios, --read-only, usuario no-root; host dedicado recomendado al escalar |
| Fuga del socket de Docker | mostrador con socket crudo | socket proxy con endpoints mínimos (CONTAINERS/IMAGES/NETWORKS, VOLUMES=0) |
| Abuso de recursos (minero, fork bomb) | código del cliente | cgroups: --cpus --memory --pids-limit por plan |
| Robo entre clientes | volumen compartido, red compartida | volumen por cliente, red aislada, pruebas en negativo entre cuentas |
| Robo de tokens de bots | texto plano en DB/logs/chat | Fernet en reposo, borrado del mensaje de token, redacción [REDACTED] en /logs |
| Persistencia de backdoor | contenedor con FS escribible | --read-only + tmpfs noexec; imagen derivada construida solo al desplegar |
| Ataque al host desde contenedor | red del host accesible | red bothost-egress aislada, --internal para clientes sin salida |
| Image poisoning | dependencias del cliente | build aislado por usuario desde imágenes oficiales slim; sin imágenes de terceros |

## Mejores prácticas aplicadas (de security-best-practices)
## Best practices applied (from security-best-practices)

- Entradas de usuario SIEMPRE validadas antes de llegar a shell/nombres
  (`_safe_name` con regex estricto) — anti inyección de comandos.
- User inputs ALWAYS validated before reaching shell/container names (`_safe_name`
  with strict regex) — anti command injection.
- Subprocess con listas de argumentos (nunca shell=True) en el runner.
- Subprocess with argument lists (never shell=True) in the runner.
- Errores genéricos al usuario; detalles solo en logs privados del servicio.
- Generic errors to users; details only in private service logs.
- Principio de mínimo privilegio en cada capa (usuario, contenedor, socket, red).
- Least privilege at every layer (user, container, socket, network).
- Redacción de secretos en cualquier salida observable (regex [REDACTED] en /logs).
- Secret redaction in any observable output ([REDACTED] regex in /logs).

## Mejoras sugeridas para v2 (no implementadas aún)
## Suggested v2 improvements (not implemented yet)

1. **Egress allowlist real**: bloquear por iptables toda salida de bothost-egress
   excepto api.telegram.org (requiere nftables por interfaz — guía aparte).
1. **Real egress allowlist**: block all bothost-egress egress except api.telegram.org
   (needs nftables per-interface — separate guide).
2. **gVisor / Kata containers**: runtime alternativo para aislamiento aún más fuerte
   (kernel de usuario). Costo: overhead y complejidad.
2. **gVisor / Kata containers**: alternative runtime for even stronger isolation
   (user-space kernel). Cost: overhead and complexity.
3. **Log shipping**: enviar logs de clientes a un almacén aparte con rotación, para
   no depender de docker logs.
3. **Log shipping**: ship client logs to a separate rotated store instead of docker
   logs.
4. **Registro de auditoría inmutable**: eventos del mostrador firmados (hash chain)
   para detectar manipulación.
4. **Immutable audit trail**: front-desk events signed (hash chain) to detect
   tampering.
5. **Rate limiting por cliente**: límite de reinicios/deploys por hora para evitar
   abuso del propio mostrador.
5. **Per-client rate limiting**: cap restarts/deploys per hour to protect the front
   desk itself.
