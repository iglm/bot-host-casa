<p align="center"><a href="README.md">Español</a> · <a href="README.en.md">English</a> · <a href="README.zh-CN.md">中文简体</a> · <a href="README.pt.md">Português</a> · <a href="README.fr.md">Français</a> · <a href="README.de.md">Deutsch</a> · <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a> · <a href="README.ru.md">Русский</a> · <a href="README.hi.md">हिन्दी</a></p>

# BotHost Casa — Anleitung, Ihr eigenes Hosting für Telegram-Bots aufzubauen

**Bauen Sie Ihren eigenen Dienst für „Bot-Hosting“ auf Ihrem VPS: Ihre Nutzer laden ihre Telegram-Bots hoch (Python oder JavaScript), Ihr Server lässt jeden in seinem eigenen isolierten Docker-Container laufen, und jeder Nutzer steuert seine Bots von Ihrem Telegram-Schalter-Bot aus.**

Diese Anleitung lehrt Sie, es **sicher** zu bauen. Die meisten Telegram-Bot-Hosting-Bots, die Sie finden werden, führen Nutzercode direkt auf dem Host mit den Berechtigungen des Eigentümers aus — ein einziger bösartiger Upload und Ihr Server, Ihre SSH-Schlüssel und Ihre Daten sind weg. Der ganze Punkt dieser Anleitung ist die Isolationsschicht: Nutzercode berührt nie Ihren Host.

### Was Sie brauchen

- Einen Linux-VPS (Debian/Ubuntu) mit mindestens 2 GB freiem RAM (Bots sind klein; die Grenze ist, wie viele Sie hosten wollen).
- Docker + Docker Compose installiert.
- Ein Telegram-Konto, um **zwei** Bots mit @BotFather zu erstellen: den **Schalter-Bot** (den die Leute nutzen) und einen Test-Bot, um Ihre Installation zu validieren.
- Grundkenntnisse des Terminals.

### Schnelle Architektur

```
Telegram-Nutzer ──▶ Schalter-Bot (Ihr VPS)
                      │  liest/schreibt Zustand (SQLite)
                      │  spricht mit Docker-Daemon (Unix-Socket, begrenzt)
                      ▼
        ┌─────────────────────────────┐
        │  Container je Nutzer        │  kein Host-Netz, Wurzel read-only,
        │  python:3.12-slim / node:20 │  Grenzen cpu/mem/pids, eigenes Volume
        │  lässt den Nutzer-Bot laufen│  spricht nur mit api.telegram.org
        └─────────────────────────────┘
```

Der Bot jedes Nutzers läuft in seinem eigenen Container: Nicht-Root-Nutzer, read-only Dateisystem, CPU/Speicher/Prozess-Grenzen, eigenes Netz und Volume. Der Schalter-Bot ist die einzige Brücke und gibt die Geheimnisse Ihres Hosts nie an einen Container weiter.

### Die Anleitung (Schritt für Schritt)

1. [Sicherheitsmodell — warum jede Barriere existiert](docs/security-model.md)
2. [Server vorbereiten — Docker, Netze, Nutzer](docs/01-preparar-servidor.md)
3. [Container-Vorlagen für Nutzer-Bots](docker/README.md)
4. [Der Runner — Nutzer-Container erstellen/starten/stoppen/löschen](runner/README.md)
5. [Der Schalter-Bot — vollständiger Code](mostrador/README.md)
6. [Pläne, Grenzen und Abrechnung (optional)](docs/planes.md)
7. [Watchdog, Backups und Wartung](docs/operacion.md)
8. [Abnahmetests — prüfen Sie, dass IHRE Installation sicher ist](docs/pruebas-aceptacion.md)
9. [Ausgangs-Allowlist mit nftables](docs/egress-allowlist.md)
10. [Bedrohungsmodell](docs/amenazas-y-practicas.md)
11. [Angewandte Verbesserungen und Changelog](docs/mejoras-aplicadas.md)
12. [Web-Panel für Kunden und Eigentümer](panel/README.md)
13. [Verknüpfte Betriebsnotizen](notas/README.md)
14. [Ausführbare Beispiele: Compose + Musterkunden](ejemplos/docker-compose.yml)

### Sicherheitsregeln (nicht verhandelbar)

- Nutzercode läuft als Nicht-Root in seinem Container. Nie als Ihr Nutzer.
- Nutzer-Container haben keinen Zugang zum Host-Dateisystem, SSH-Schlüsseln, Docker-Socket (jenseits des begrenzten Schalter-Proxys) oder Daten anderer Nutzer.
- Ressourcen-Grenzen je Container (cpus/memory/pids). Ein hungriger Bot wirft den Server nicht um.
- Der Schalter-Bot spricht mit Docker durch einen **begrenzten Socket-Proxy**, nicht den rohen Docker-Socket.
- Geheimnisse (Token der Nutzer-Bots) werden im Ruhezustand verschlüsselt und als Umgebungsvariablen des Containers injiziert.
- Tägliche Backups; Wiederherstellung monatlich getestet. Ein Backup, das Sie nie wiederhergestellt haben, ist kein Backup.
- Ausgangs-Allowlist: Kunden-Container erreichen nur api.telegram.org (nftables).
- Watchdog v2: Anti-Flapping-Zustand, JSONL-Log, Alarm per Webhook, Dry-Run-Modus.
- Web-Panel: Verwalten Sie Ihre Bots aus dem Browser (Login per chat_id + Web-Schlüssel, CSRF, Rate Limiting, PBKDF2-Passwörter). Optional: Stellen Sie es hinter TLS.
- Allowlist: `BH_ALLOWLIST_IDS` / `BH_ALLOWLIST_FILE` lässt nur registrierte Kunden-chat_id zu (verwaltete Agenten für Kunden); der Eigentümer kommt immer durch.
- Festplatten-Quote je Plan vor dem Deployment geprüft; cap-drop ALL, no-new-privileges und Log-Rotation in jedem Kunden-Container.
- Tägliches Backup mit SHA-256-Manifest (`operacion/respaldo-diario.sh`, Rotation 14 Tage) und nur lesende Überwachung (`operacion/monitoreo.py`).
- Verknüpfte Betriebsnotizen mit Audit und generiertem Index (`notas/`).
- Tests + CI ohne Docker oder Telegram: `python3 -m unittest discover -s tests`.

### Zustand

Aktive Anleitung und Referenzcode, mit Tests und CI gepflegt. Die Beispiele sind fiktiv; in diesem Repository leben keine echten Kunden, Zugangsdaten oder privaten Daten.

### Lizenz

MIT — nutzen Sie sie, ändern Sie sie, lassen Sie Ihren Dienst mit ihr laufen. Namensnennung geschätzt, nicht erforderlich.

---

## Zustand und Privatsphäre

Anleitung und Referenzcode in Nutzung für verwaltete Agenten für Kunden. Ohne Zugangsdaten, ohne private Daten und ohne echte Kunden in diesem Repo: Die Beispiele sind fiktiv und die Geheimnisse leben draußen, auf dem Server. Autor: Lucas Mateo Tabares Franco.

<!-- donaciones-lucas-mateo -->
## Dieses Projekt unterstützen

Dieses Projekt ist unter seiner Lizenz kostenlos und Open Source und wird es bleiben. Wenn Sie es nützlich finden und die Arbeit von Lucas Mateo Tabares Franco unterstützen möchten, können Sie freiwillig spenden. Spenden ist keine Voraussetzung für die Nutzung, kauft keine Funktionen oder Unterstützung und ändert die Lizenz nicht.

- **Binance Pay ID (Binance UID):** `73300140`

<details>
<summary>Spende in Kryptowährungen</summary>

- **USDT (Netzwerk BEP20 / BNB Smart Chain):** `0x21a82b85832c9bd69f09481ade36322aff25d125`
- **BTC (Bitcoin-Netzwerk):** `16QGQmpUQBnkSLtwcQQk8oYvLP9Er6EJQT`
- **TRX (Tron- / TRC20-Netzwerk; Mindesteinzahlung >0.99 TRX):** `TT3zts896npdPcZgv8wTtJRQV7TJzSxaxv`

Verwenden Sie nur das für jeden Vermögenswert angezeigte Netzwerk; Senden über ein anderes Netzwerk kann zum Verlust der Mittel führen.
</details>
