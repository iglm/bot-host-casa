<p align="center"><a href="README.md">Español</a> · <a href="README.en.md">English</a> · <a href="README.zh-CN.md">中文简体</a> · <a href="README.pt.md">Português</a> · <a href="README.fr.md">Français</a> · <a href="README.de.md">Deutsch</a> · <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a> · <a href="README.ru.md">Русский</a> · <a href="README.hi.md">हिन्दी</a></p>

# BotHost Casa — Guide pour monter votre propre hébergement de bots Telegram

**Montez votre propre service d'« hébergement de bots » sur votre VPS : vos utilisateurs téléversent leurs bots Telegram (Python ou JavaScript), votre serveur fait tourner chacun dans son propre conteneur Docker isolé, et chaque utilisateur contrôle ses bots depuis votre bot-comptoir Telegram.**

Ce guide vous apprend à le construire **en sécurité**. La plupart des bots d'hébergement Telegram que vous trouverez exécutent le code des utilisateurs directement sur l'hôte avec les permissions du propriétaire — un seul téléversement malveillant et votre serveur, vos clés SSH et vos données disparaissent. Tout l'enjeu de ce guide est la couche d'isolation : le code de l'utilisateur ne touche jamais votre hôte.

### Ce qu'il vous faut

- Un VPS Linux (Debian/Ubuntu) avec au moins 2 GB de RAM libre (les bots sont petits ; la limite est combien vous voulez en héberger).
- Docker + Docker Compose installés.
- Un compte Telegram pour créer **deux** bots avec @BotFather : le **bot-comptoir** (celui que les gens utilisent) et un bot de test pour valider votre installation.
- Connaissances de base du terminal.

### Architecture rapide

```
Utilisateur Telegram ──▶ Bot-comptoir (votre VPS)
                          │  lit/écrit l'état (SQLite)
                          │  parle au démon Docker (socket unix borné)
                          ▼
        ┌─────────────────────────────┐
        │  conteneur par utilisateur  │  sans réseau hôte, racine read-only,
        │  python:3.12-slim / node:20 │  limites cpu/mem/pids, volume propre
        │  fait tourner le bot        │  ne parle qu'à api.telegram.org
        └─────────────────────────────┘
```

Le bot de chaque utilisateur tourne dans son propre conteneur : utilisateur non-root, système de fichiers read-only, limites CPU/mémoire/processus, son propre réseau et volume. Le bot-comptoir est le seul pont, et il ne passe jamais les secrets de votre hôte à aucun conteneur.

### Le guide (pas à pas)

1. [Modèle de sécurité — pourquoi chaque barrière existe](docs/security-model.md)
2. [Préparer le serveur — Docker, réseaux, utilisateurs](docs/01-preparar-servidor.md)
3. [Modèles de conteneur pour bots d'utilisateurs](docker/README.md)
4. [Le runner — créer/démarrer/arrêter/supprimer les conteneurs d'utilisateurs](runner/README.md)
5. [Le bot-comptoir — code complet](mostrador/README.md)
6. [Plans, limites et facturation (optionnel)](docs/planes.md)
7. [Watchdog, sauvegardes et maintenance](docs/operacion.md)
8. [Tests d'acceptation — vérifiez que VOTRE installation est sûre](docs/pruebas-aceptacion.md)
9. [Liste blanche de sortie avec nftables](docs/egress-allowlist.md)
10. [Modèle de menaces](docs/amenazas-y-practicas.md)
11. [Améliorations appliquées et changelog](docs/mejoras-aplicadas.md)
12. [Panneau web pour clients et propriétaire](panel/README.md)
13. [Notes d'opération liées](notas/README.md)
14. [Exemples exécutables : compose + clients d'exemple](ejemplos/docker-compose.yml)

### Règles de sécurité (non négociables)

- Le code des utilisateurs tourne en non-root dans son conteneur. Jamais comme votre utilisateur.
- Les conteneurs d'utilisateurs n'ont accès ni au filesystem de l'hôte, ni aux clés SSH, ni au socket Docker (au-delà du proxy borné du comptoir), ni aux données d'autres utilisateurs.
- Limites de ressources par conteneur (cpus/memory/pids). Un bot affamé ne fait pas tomber le serveur.
- Le bot-comptoir parle à Docker à travers un **proxy de socket borné**, pas le socket brut de Docker.
- Les secrets (jetons des bots d'utilisateurs) sont chiffrés au repos et injectés comme variables d'environnement du conteneur.
- Sauvegardes quotidiennes ; restauration testée chaque mois. Une sauvegarde que vous n'avez jamais restaurée n'est pas une sauvegarde.
- Liste blanche de sortie : les conteneurs clients n'atteignent que api.telegram.org (nftables).
- Watchdog v2 : état anti-flapping, journal JSONL, alerte par webhook, mode dry-run.
- Panneau web : gérez vos bots depuis le navigateur (connexion par chat_id + clé web, CSRF, rate limiting, mots de passe PBKDF2). Optionnel : mettez-le derrière TLS.
- Allowlist : `BH_ALLOWLIST_IDS` / `BH_ALLOWLIST_FILE` n'admet que les chat_id de clients enregistrés (agents gérés pour clients) ; le propriétaire passe toujours.
- Quota disque par plan vérifiée avant déploiement ; cap-drop ALL, no-new-privileges et rotation de journaux dans chaque conteneur client.
- Sauvegarde quotidienne avec manifeste SHA-256 (`operacion/respaldo-diario.sh`, rotation 14 jours) et surveillance en lecture seule (`operacion/monitoreo.py`).
- Notes d'opération liées avec audit et index généré (`notas/`).
- Tests + CI sans Docker ni Telegram : `python3 -m unittest discover -s tests`.

### État

Guide et code de référence actifs, maintenus avec tests et CI. Les exemples sont fictifs ; dans ce dépôt ne vivent ni clients réels, ni identifiants, ni données privées.

### Licence

MIT — utilisez-la, modifiez-la, faites tourner votre service avec elle. Attribution appréciée, non requise.

---

## État et confidentialité

Guide et code de référence en usage pour agents gérés pour clients. Sans identifiants, sans données privées et sans clients réels dans ce dépôt : les exemples sont fictifs et les secrets vivent dehors, sur le serveur. Auteur : Lucas Mateo Tabares Franco.


---

<!-- m374-mapa-visual -->
## 🗺️ Carte visuelle du dépôt

[![Last commit](https://img.shields.io/github/last-commit/iglm/bot-host-casa?style=flat-square)](https://github.com/iglm/bot-host-casa/commits) [![Repo size](https://img.shields.io/github/repo-size/iglm/bot-host-casa?style=flat-square)](https://github.com/iglm/bot-host-casa) [![Top language](https://img.shields.io/github/languages/top/iglm/bot-host-casa?style=flat-square)](https://github.com/iglm/bot-host-casa) [![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg?style=flat-square)](LICENSE) [![CI](https://github.com/iglm/bot-host-casa/actions/workflows/ci.yml/badge.svg)](https://github.com/iglm/bot-host-casa/actions/workflows/ci.yml)

Cette carte résume seulement ce que le dépôt contient vraiment aujourd'hui : 70 fichiers dans l'arbre, langage principal Python et licence MIT. Les badges ci-dessus sont dynamiques (dernier commit, taille et langage), pas des chiffres écrits à la main ; si le dépôt change, le badge change tout seul.

### Architecture et flux, en un coup d'œil

```mermaid
flowchart LR
  U["Utilisateur"]
  B["Bot Telegram"]
  D["Conteneur Docker isolé"]
  P["Panneau et exploitation"]
  V["Vérification et preuves"]
  U --> B
  B --> D
  D --> P
  P --> V
```

| Ce que vous cherchez | Où c'est | Comment l'utiliser / y entrer |
|---|---|---|
| Conteneur Docker isolé | [`docker/`](docker/) | Ouvrez le dossier ou fichier lié et suivez son README ou guide. |
| Documentation (docs/) | [`docs/`](docs/) | Ouvrez le dossier ou fichier lié et suivez son README ou guide. |
| Exemples | [`ejemplos/`](ejemplos/) | Ouvrez le dossier ou fichier lié et suivez son README ou guide. |
| Panneau et exploitation | [`mostrador/`](mostrador/) | Ouvrez le dossier ou fichier lié et suivez son README ou guide. |
| Documentation (docs/) | [`notas/`](notas/) | Ouvrez le dossier ou fichier lié et suivez son README ou guide. |
| Panneau et exploitation | [`operacion/`](operacion/) | Ouvrez le dossier ou fichier lié et suivez son README ou guide. |
| Panneau et exploitation | [`panel/`](panel/) | Ouvrez le dossier ou fichier lié et suivez son README ou guide. |
| Bot Telegram | [`runner/`](runner/) | Ouvrez le dossier ou fichier lié et suivez son README ou guide. |
| Vérification et preuves | [`tests/`](tests/) | Ouvrez le dossier ou fichier lié et suivez son README ou guide. |

### Formes, plateformes et versions réelles

| Forme / plateforme | Où c'est | Note honnête |
|---|---|---|
| Docker aislado | [docker/](docker/) | Détail pas à pas dans les sections ci-dessus de ce README. |
| Ejemplos | [ejemplos/](ejemplos/) | Détail pas à pas dans les sections ci-dessus de ce README. |

Auteur : **Lucas Mateo Tabares Franco** · Licence MIT · Dépôt : [`iglm/bot-host-casa`](https://github.com/iglm/bot-host-casa)

<!-- donaciones-lucas-mateo -->
## Soutenir ce projet

Ce projet est gratuit et open source sous sa licence, et il le restera. Si vous le trouvez utile et souhaitez soutenir le travail de Lucas Mateo Tabares Franco, vous pouvez faire un don volontaire. Donner n'est pas requis pour l'utiliser, n'achète ni fonctions ni support et ne change pas la licence.

- **ID Binance Pay (UID Binance) :** `73300140`

<details>
<summary>Don en cryptomonnaies</summary>

- **USDT (réseau BEP20 / BNB Smart Chain) :** `0x21a82b85832c9bd69f09481ade36322aff25d125`
- **BTC (réseau Bitcoin) :** `16QGQmpUQBnkSLtwcQQk8oYvLP9Er6EJQT`
- **TRX (réseau Tron / TRC20 ; dépôt minimum >0.99 TRX) :** `TT3zts896npdPcZgv8wTtJRQV7TJzSxaxv`

Utilisez uniquement le réseau indiqué pour chaque actif ; envoyer sur un autre réseau peut entraîner la perte des fonds.
</details>
