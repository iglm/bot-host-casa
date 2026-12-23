<p align="center"><a href="README.md">Español</a> · <a href="README.en.md">English</a> · <a href="README.zh-CN.md">中文简体</a> · <a href="README.pt.md">Português</a> · <a href="README.fr.md">Français</a> · <a href="README.de.md">Deutsch</a> · <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a> · <a href="README.ru.md">Русский</a> · <a href="README.hi.md">हिन्दी</a></p>

# BotHost Casa — Guia para montar seu próprio hosting de bots de Telegram

**Monte seu próprio serviço de "hosting de bots" no seu VPS: seus usuários sobem seus bots de Telegram (Python ou JavaScript), seu servidor roda cada um dentro de seu próprio contêiner Docker isolado, e cada usuário controla seus bots desde seu bot-balcão de Telegram.**

Esta guia ensina você a construí-lo **de forma segura**. A maioria dos bots de hosting de Telegram que você vai encontrar executam o código dos usuários diretamente no host com as permissões do dono — uma só subida maliciosa e vão-se seu servidor, suas chaves SSH e seus dados. O ponto inteiro desta guia é a camada de isolamento: o código do usuário nunca toca seu host.

### O que você precisa

- Um VPS Linux (Debian/Ubuntu) com pelo menos 2 GB de RAM livre (os bots são pequenos; o limite é quantos você quer hospedar).
- Docker + Docker Compose instalados.
- Uma conta de Telegram para criar **dois** bots com @BotFather: o **bot-balcão** (o que as pessoas usam) e um bot de prova para validar sua instalação.
- Conhecimentos básicos de terminal.

### Arquitetura rápida

```
Usuário de Telegram ──▶ Bot-balcão (seu VPS)
                          │  lê/escreve estado (SQLite)
                          │  fala com o daemon de Docker (socket unix delimitado)
                          ▼
        ┌─────────────────────────────┐
        │  contêiner por usuário      │  sem rede do host, raiz read-only,
        │  python:3.12-slim / node:20 │  limites cpu/mem/pids, volume próprio
        │  roda o bot do usuário      │  fala só com api.telegram.org
        └─────────────────────────────┘
```

O bot de cada usuário roda em seu próprio contêiner: usuário não-root, sistema de arquivos read-only, limites de CPU/memória/processos, sua própria rede e volume. O bot-balcão é a única ponte, e nunca passa os segredos do seu host a nenhum contêiner.

### A guia (passo a passo)

1. [Modelo de segurança — por que existe cada barreira](docs/security-model.md)
2. [Preparar o servidor — Docker, redes, usuários](docs/01-preparar-servidor.md)
3. [Plantillas de contêiner para bots de usuários](docker/README.md)
4. [O runner — criar/arrancar/parar/apagar contêineres de usuários](runner/README.md)
5. [O bot-balcão — código completo](mostrador/README.md)
6. [Planos, limites e cobranças (opcional)](docs/planes.md)
7. [Watchdog, backups e manutenção](docs/operacion.md)
8. [Provas de aceitação — verifique que SUA instalação é segura](docs/pruebas-aceptacion.md)
9. [Lista branca de saída com nftables](docs/egress-allowlist.md)
10. [Modelo de ameaças](docs/amenazas-y-practicas.md)
11. [Melhorias aplicadas e changelog](docs/mejoras-aplicadas.md)
12. [Painel web para clientes e dono](panel/README.md)
13. [Notas enlazadas de operação](notas/README.md)
14. [Exemplos executáveis: compose + clientes de amostra](ejemplos/docker-compose.yml)

### Regras de segurança (não negociáveis)

- O código de usuários roda como não-root dentro de seu contêiner. Nunca como seu usuário.
- Os contêineres de usuários não têm acesso ao filesystem do host, chaves SSH, socket de Docker (além do proxy delimitado do balcão), nem dados de outros usuários.
- Limites de recursos por contêiner (cpus/memory/pids). Um bot faminto não derruba o servidor.
- O bot-balcão fala com Docker através de um **proxy de socket delimitado**, não do socket cru de Docker.
- Os segredos (tokens de bots de usuários) cifram-se em repouso e injetam-se como variáveis de ambiente do contêiner.
- Backups diários; restauração provada mensalmente. Um backup que você nunca restaurou não é um backup.
- Lista branca de saída: os contêineres de clientes só alcançam api.telegram.org (nftables).
- Watchdog v2: estado antiflapping, log JSONL, aviso por webhook, modo dry-run.
- Painel web: gerencie seus bots desde o navegador (login por chat_id + chave web, CSRF, rate limiting, senhas PBKDF2). Opcional: ponha-o atrás de TLS.
- Allowlist: `BH_ALLOWLIST_IDS` / `BH_ALLOWLIST_FILE` admite só chat_id de clientes dados de alta (agentes gerenciados para clientes); o dono sempre passa.
- Cota de disco por plano verificada antes de implantar; cap-drop ALL, no-new-privileges e rotação de logs em cada contêiner de cliente.
- Respaldo diário com manifesto SHA-256 (`operacion/respaldo-diario.sh`, rotação 14 dias) e monitoramento de somente leitura (`operacion/monitoreo.py`).
- Notas enlazadas de operação com auditoria e índice gerado (`notas/`).
- Provas + CI sem Docker nem Telegram: `python3 -m unittest discover -s tests`.

### Estado

Guia e código de referência ativos, mantidos com provas e CI. Os exemplos são fictícios; neste repositório não vivem clientes reais, credenciais nem dados privados.

### Licença

MIT — use-a, modifique-a, rode seu serviço com ela. Atribuição apreciada, não requerida.

---

## Estado e privacidade

Guia e código de referência em uso para agentes gerenciados para clientes. Sem credenciais, sem dados privados e sem clientes reais neste repo: os exemplos são fictícios e os segredos vivem fora, no servidor. Autor: Lucas Mateo Tabares Franco.


---

<!-- m374-mapa-visual -->
## 🗺️ Mapa visual do repositório

[![Last commit](https://img.shields.io/github/last-commit/iglm/bot-host-casa?style=flat-square)](https://github.com/iglm/bot-host-casa/commits) [![Repo size](https://img.shields.io/github/repo-size/iglm/bot-host-casa?style=flat-square)](https://github.com/iglm/bot-host-casa) [![Top language](https://img.shields.io/github/languages/top/iglm/bot-host-casa?style=flat-square)](https://github.com/iglm/bot-host-casa) [![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg?style=flat-square)](LICENSE) [![CI](https://github.com/iglm/bot-host-casa/actions/workflows/ci.yml/badge.svg)](https://github.com/iglm/bot-host-casa/actions/workflows/ci.yml)

Este mapa resume só o que o repositório contém de verdade hoje: 70 arquivos na árvore, linguagem principal Python e licença MIT. Os selos acima são dinâmicos do GitHub (último commit, tamanho e linguagem), não números escritos à mão; se o repo mudar, o selo muda sozinho.

### Arquitetura e fluxo, num relance

```mermaid
flowchart LR
  U["Usuário"]
  B["Bot do Telegram"]
  D["Contêiner Docker isolado"]
  P["Painel e operação"]
  V["Verificação e evidência"]
  U --> B
  B --> D
  D --> P
  P --> V
```

| O que você quer | Onde está | Como usar / entrar |
|---|---|---|
| Contêiner Docker isolado | [`docker/`](docker/) | Abra a pasta ou arquivo ligado e siga o seu README ou guia. |
| Documentação (docs/) | [`docs/`](docs/) | Abra a pasta ou arquivo ligado e siga o seu README ou guia. |
| Exemplos | [`ejemplos/`](ejemplos/) | Abra a pasta ou arquivo ligado e siga o seu README ou guia. |
| Painel e operação | [`mostrador/`](mostrador/) | Abra a pasta ou arquivo ligado e siga o seu README ou guia. |
| Documentação (docs/) | [`notas/`](notas/) | Abra a pasta ou arquivo ligado e siga o seu README ou guia. |
| Painel e operação | [`operacion/`](operacion/) | Abra a pasta ou arquivo ligado e siga o seu README ou guia. |
| Painel e operação | [`panel/`](panel/) | Abra a pasta ou arquivo ligado e siga o seu README ou guia. |
| Bot do Telegram | [`runner/`](runner/) | Abra a pasta ou arquivo ligado e siga o seu README ou guia. |
| Verificação e evidência | [`tests/`](tests/) | Abra a pasta ou arquivo ligado e siga o seu README ou guia. |

### Formas, plataformas e versões reais

| Forma / plataforma | Onde está | Nota honesta |
|---|---|---|
| Docker aislado | [docker/](docker/) | Detalhe passo a passo nas seções acima deste README. |
| Ejemplos | [ejemplos/](ejemplos/) | Detalhe passo a passo nas seções acima deste README. |

Autor: **Lucas Mateo Tabares Franco** · Licença MIT · Repositório: [`iglm/bot-host-casa`](https://github.com/iglm/bot-host-casa)

<!-- donaciones-lucas-mateo -->
## Apoie este projeto

Este projeto é gratuito e de código aberto sob a sua licença, e assim continuará. Se você o achar útil e quiser apoiar o trabalho de Lucas Mateo Tabares Franco, pode fazer uma doação voluntária. Doar não é requisito para usá-lo, não compra funções nem suporte e não muda a licença.

- **ID do Binance Pay (UID da Binance):** `73300140`

<details>
<summary>Doação em criptomoedas</summary>

- **USDT (rede BEP20 / BNB Smart Chain):** `0x21a82b85832c9bd69f09481ade36322aff25d125`
- **BTC (rede Bitcoin):** `16QGQmpUQBnkSLtwcQQk8oYvLP9Er6EJQT`
- **TRX (rede Tron / TRC20; depósito mínimo >0.99 TRX):** `TT3zts896npdPcZgv8wTtJRQV7TJzSxaxv`

Use apenas a rede indicada para cada ativo; enviar por outra rede pode causar a perda dos fundos.
</details>
