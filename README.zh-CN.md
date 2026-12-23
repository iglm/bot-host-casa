<p align="center"><a href="README.md">Español</a> · <a href="README.en.md">English</a> · <a href="README.zh-CN.md">中文简体</a> · <a href="README.pt.md">Português</a> · <a href="README.fr.md">Français</a> · <a href="README.de.md">Deutsch</a> · <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a> · <a href="README.ru.md">Русский</a> · <a href="README.hi.md">हिन्दी</a></p>

# BotHost Casa — 自托管 Telegram 机器人托管指南

**在你的 VPS 上运行你自己的「机器人托管」服务：你的用户上传他们的 Telegram 机器人（Python 或 JavaScript），你的服务器在各自隔离的 Docker 容器内运行每一个，每个用户都从你的 Telegram 前台机器人控制他们的机器人。**

本指南教你**安全地**构建它。你会找到的大多数 Telegram 机器人托管机器人都以所有者的权限直接在主机上运行用户代码 —一次恶意上传，你的服务器、SSH 密钥和数据就没了。本指南的全部要点是隔离层：用户代码永不触碰你的主机。

### 你需要什么

- 一台至少有 2 GB 空闲 RAM 的 Linux VPS（Debian/Ubuntu）（机器人很小；限度是你想托管多少）。
- 已安装 Docker + Docker Compose。
- 一个 Telegram 账户，用 @BotFather 创建**两个**机器人：**前台机器人**（用户与之交谈的那个）和一个验证你设置的测试机器人。
- 基本的终端知识。

### 快速架构

```
Telegram 用户 ──▶ 前台机器人（你的 VPS）
                     │  读写状态（SQLite）
                     │  与 Docker 守护进程交谈（unix socket，有范围）
                     ▼
        ┌─────────────────────────────┐
        │  每用户容器                 │  无主机网络，只读根，
        │  python:3.12-slim / node:20 │  cpu/mem/pids 限度，自有卷
        │  运行用户的机器人代码       │  只与 api.telegram.org 交谈
        └─────────────────────────────┘
```

每个用户的机器人在自己的容器中运行：非 root 用户、只读文件系统、CPU/内存/进程限度、自有网络和卷。前台机器人是唯一的桥，它从不把你主机的秘密传给任何容器。

### 指南（逐步）

1. [安全模型 — 每道屏障为何存在](docs/security-model.md)
2. [准备服务器 — Docker、网络、用户](docs/01-preparar-servidor.md)
3. [用户机器人容器模板](docker/README.md)
4. [运行器 — 创建/启动/停止/删除用户机器人容器](runner/README.md)
5. [前台机器人 — 完整代码](mostrador/README.md)
6. [套餐、限度和计费（可选）](docs/planes.md)
7. [看门狗、备份和维护](docs/operacion.md)
8. [验收测试 — 验证你的安装是安全的](docs/pruebas-aceptacion.md)
9. [用 nftables 的出口允许列表](docs/egress-allowlist.md)
10. [威胁模型](docs/amenazas-y-practicas.md)
11. [已应用的改进与变更日志](docs/mejoras-aplicadas.md)
12. [供客户和所有者的网页控制台](panel/README.md)
13. [关联的运维笔记](notas/README.md)
14. [可运行示例：compose + 示例客户](ejemplos/docker-compose.yml)

### 安全规则（不可协商）

- 用户代码在容器内以非 root 运行。永不以你的用户运行。
- 用户容器无权访问你的主机文件系统、SSH 密钥、Docker socket（超出有范围的前台）或其他用户的数据。
- 每容器资源限度（cpus/memory/pids）。一个贪婪的机器人不得拖垮服务器。
- 前台机器人通过**有范围的** socket 代理与 Docker 交谈，而不是原始 Docker socket。
- 秘密（用户机器人令牌）静态加密，并作为容器环境变量注入。
- 每日备份；每月测试恢复。你从未恢复过的备份不是备份。
- 出口允许列表：客户容器只到达 api.telegram.org（nftables）。
- v2 看门狗：防抖状态、JSONL 日志、Telegram 警报 webhook、dry-run 模式。
- 网页控制台：从浏览器管理你的机器人（用 chat_id + 网页密码登录、CSRF、速率限制、PBKDF2 密码）。可选：用 TLS 反向代理置于其前。
- 允许列表：设置 `BH_ALLOWLIST_IDS` / `BH_ALLOWLIST_FILE` 只接纳列出的客户 chat_id（为客户托管的智能体）；所有者始终通过。
- 每套餐磁盘配额，部署前检查；每个客户容器 cap-drop ALL、no-new-privileges 和日志轮换。
- 带 SHA-256 清单的每日备份（`operacion/respaldo-diario.sh`，14 天轮换）和只读监控（`operacion/monitoreo.py`）。
- 带审计和生成索引的关联运维笔记（`notas/`）。
- 无 Docker 或 Telegram 的测试 + CI：`python3 -m unittest discover -s tests`。

### 状态

活跃的指南和参考代码，以测试和 CI 维护。示例是虚构的；本仓库中没有真实客户、凭据或私有数据。

### 许可证

MIT — 使用它、修改它、用它运行你的服务。署名受欢迎，但不要求。

---

## 状态与隐私

为客户托管智能体的参考指南和代码。本仓库中没有凭据、没有私有数据、没有真实客户：示例是虚构的，秘密存放在仓库之外、服务器上。作者：Lucas Mateo Tabares Franco。


---

<!-- m374-mapa-visual -->
## 🗺️ 仓库可视化地图

[![Last commit](https://img.shields.io/github/last-commit/iglm/bot-host-casa?style=flat-square)](https://github.com/iglm/bot-host-casa/commits) [![Repo size](https://img.shields.io/github/repo-size/iglm/bot-host-casa?style=flat-square)](https://github.com/iglm/bot-host-casa) [![Top language](https://img.shields.io/github/languages/top/iglm/bot-host-casa?style=flat-square)](https://github.com/iglm/bot-host-casa) [![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg?style=flat-square)](LICENSE) [![CI](https://github.com/iglm/bot-host-casa/actions/workflows/ci.yml/badge.svg)](https://github.com/iglm/bot-host-casa/actions/workflows/ci.yml)

这张地图只总结仓库今天真实包含的内容：树中 70 个文件、主要语言 Python、许可证 MIT。上方徽章是 GitHub 动态徽章（最后提交、大小和语言），不是手写数字；仓库变化时徽章会自动变化。

### 架构与流程一览

```mermaid
flowchart LR
  U["用户"]
  B["Telegram 机器人"]
  D["隔离的 Docker 容器"]
  P["面板与运维"]
  V["验证与证据"]
  U --> B
  B --> D
  D --> P
  P --> V
```

| 你想找什么 | 在哪里 | 如何使用／进入 |
|---|---|---|
| 隔离的 Docker 容器 | [`docker/`](docker/) | 打开链接的文件夹或文件，并按其 README 或指南操作。 |
| 文档（docs/） | [`docs/`](docs/) | 打开链接的文件夹或文件，并按其 README 或指南操作。 |
| 示例 | [`ejemplos/`](ejemplos/) | 打开链接的文件夹或文件，并按其 README 或指南操作。 |
| 面板与运维 | [`mostrador/`](mostrador/) | 打开链接的文件夹或文件，并按其 README 或指南操作。 |
| 文档（docs/） | [`notas/`](notas/) | 打开链接的文件夹或文件，并按其 README 或指南操作。 |
| 面板与运维 | [`operacion/`](operacion/) | 打开链接的文件夹或文件，并按其 README 或指南操作。 |
| 面板与运维 | [`panel/`](panel/) | 打开链接的文件夹或文件，并按其 README 或指南操作。 |
| Telegram 机器人 | [`runner/`](runner/) | 打开链接的文件夹或文件，并按其 README 或指南操作。 |
| 验证与证据 | [`tests/`](tests/) | 打开链接的文件夹或文件，并按其 README 或指南操作。 |

### 真实的形态、平台与版本

| 形态／平台 | 在哪里 | 诚实说明 |
|---|---|---|
| Docker aislado | [docker/](docker/) | 本 README 上方章节有逐步详情。 |
| Ejemplos | [ejemplos/](ejemplos/) | 本 README 上方章节有逐步详情。 |

作者：**Lucas Mateo Tabares Franco** · 许可证 MIT · 仓库：[`iglm/bot-host-casa`](https://github.com/iglm/bot-host-casa)

<!-- donaciones-lucas-mateo -->
## 支持本项目

本项目在其许可证下免费且开源，并将一直如此。如果你觉得它有用，并想支持 Lucas Mateo Tabares Franco 的工作，可以自愿捐赠。捐赠不是使用它的前提，不购买功能或支持，也不改变许可证。

- **Binance Pay ID（Binance UID）：** `73300140`

<details>
<summary>加密货币捐赠</summary>

- **USDT（BEP20 / BNB Smart Chain 网络）：** `0x21a82b85832c9bd69f09481ade36322aff25d125`
- **BTC（Bitcoin 网络）：** `16QGQmpUQBnkSLtwcQQk8oYvLP9Er6EJQT`
- **TRX（Tron / TRC20 网络；最低存款 >0.99 TRX）：** `TT3zts896npdPcZgv8wTtJRQV7TJzSxaxv`

请只使用每个资产所示的网络；通过其他网络发送可能导致资金损失。
</details>
