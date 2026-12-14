# Egress allowlist con nftables — solo api.telegram.org para los bots de clientes
# docs/egress-allowlist.md  (mejora v2.1)

Por defecto, los contenedores de `bothost-egress` pueden salir a internet completo.
Un bot de cliente malicioso puede escanear tu red, golpear servicios de terceros desde
tu IP, o exfiltrar datos. Esta guía cierra la salida a una lista blanca por defecto:
`api.telegram.org` (y opcionalmente los hosts de actualización de dependencias).
By default, containers on `bothost-egress` can reach the whole internet. A malicious
client bot can scan your network, hammer third-party services from your IP, or
exfiltrate data. This guide restricts egress to a default allowlist:
`api.telegram.org` (and optionally dependency-update hosts).

## Concepto

El tráfico de los contenedores sale por la interfaz del bridge de Docker
(`br-<id>` de `bothost-egress`). Filtramos con nftables por interfaz: FORWARD con
destino no-autorizado → drop. La resolución DNS de api.telegram.org cambia, así que
la regla usa conjuntos nftables con IPs resueltas y un timer que refresca.
User container traffic leaves through the Docker bridge interface of
`bothost-egress`. We filter with nftables by interface: FORWARD with non-allowlisted
destination → drop. api.telegram.org DNS changes, so the rule uses an nftables set
with resolved IPs and a timer that refreshes them.

## Paso 1 — Identificar la interfaz del bridge

```bash
docker network inspect bothost-egress --format '{{range .IPAM.Config}}{{.Gateway}}{{end}}'
# ej: 172.19.0.1
ip -o link show | grep -i br-  # encuentra la interfaz br-XXXX de esa subnet
BRIDGE=br-xxxxxx   # tu interfaz
```

## Paso 2 — Reglas nftables

```bash
# /etc/nftables.d/bot-host-egress.nft
table ip bothost_egress {
    set telegram_ips {
        type ipv4_addr
        elements = { 149.154.167.220, 149.154.175.50, 149.154.167.51 }  # se refresca
    }
    set dns_ips {
        type ipv4_addr
        elements = { 1.1.1.1, 8.8.8.8 }
    }
    chain forward {
        type filter hook forward priority 0; policy accept;
        iifname "br-xxxxxx" ip daddr @dns_ips udp dport 53 accept
        iifname "br-xxxxxx" ip daddr @telegram_ips tcp dport 443 accept
        iifname "br-xxxxxx" drop   # todo lo demas del bridge de clientes, fuera
    }
}
```

```bash
sudo nft -f /etc/nftables.d/bot-host-egress.nft
sudo systemctl enable nftables
```

> Importante: verifica `nft list table ip bothost_egress` después de aplicar. Si tu
> distribución usa ufw/firewalld, integra el chain en lugar de duplicar firewalls.
> Important: verify with `nft list table ip bothost_egress` after applying. If your
> distro uses ufw/firewalld, integrate the chain instead of duplicating firewalls.

## Paso 3 — Refresco de IPs de Telegram (timer)

```bash
# /srv/bot-host/runner/refresh-egress.sh
#!/usr/bin/env bash
set -euo pipefail
IPS=$(getent hosts api.telegram.org | awk '{print $1}' | sort -u | paste -sd, -)
nft set replace ip bothost_egress telegram_ips "{ $IPS }"
echo "$(date -Iseconds) egress ips: $IPS" >> /srv/bot-host/data/egress.log
```

```bash
chmod +x /srv/bot-host/runner/refresh-egress.sh
# cron cada hora:
echo "0 * * * * root /srv/bot-host/runner/refresh-egress.sh" | sudo tee /etc/cron.d/bothost-egress
```

## Paso 4 — Pruebas de aceptación (mecánicas)

```bash
# DENTRO del contenedor de un bot de prueba:
# 1) api.telegram.org DEBE funcionar:
docker exec bh-<chatid>-<bot> python3 -c "import urllib.request; print(urllib.request.urlopen('https://api.telegram.org').status)"
# 2) otro dominio DEBE fallar:
docker exec bh-<chatid>-<bot> python3 -c "import urllib.request; urllib.request.urlopen('https://example.com')" || echo "BLOQUEADO OK"
# 3) el host NO se ve afectado (tus propios servicios siguen saliendo a internet)
```

## Nota honesta

El DNS de los contenedores usa el DNS embebido de Docker (127.0.0.11), que consulta
el DNS del host. Si bloqueas DNS en la regla, todo falla: por eso la lista blanca
incluye los DNS que declares. Alternativa más simple si no quieres nftables: usa el
DNS de Docker con `--dns` fijo y acepta que la salida es abierta (menos seguro).
Honest note: containers use Docker's embedded DNS (127.0.0.11), which queries the
host's DNS. If you block DNS, everything fails: that's why the allowlist includes
your declared DNS resolvers. A simpler alternative if you don't want nftables: fix
`--dns` and accept open egress (less secure).
