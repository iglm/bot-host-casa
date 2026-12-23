<p align="center"><a href="README.md">Español</a> · <a href="README.en.md">English</a> · <a href="README.zh-CN.md">中文简体</a> · <a href="README.pt.md">Português</a> · <a href="README.fr.md">Français</a> · <a href="README.de.md">Deutsch</a> · <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a> · <a href="README.ru.md">Русский</a> · <a href="README.hi.md">हिन्दी</a></p>

# BotHost Casa — 自分専用のTelegramボットホスティングを構築するガイド

**あなたのVPSに自分専用の「ボットホスティング」サービスを構築しましょう：ユーザーはTelegramボット（PythonまたはJavaScript）をアップロードし、サーバーはそれぞれを隔離されたDockerコンテナの中で動かし、各ユーザーはあなたのTelegram受付ボットから自分のボットを制御します。**

このガイドは**安全に**構築する方法を教えます。見つかるTelegramボットホスティングボットの大半は、所有者の権限でユーザーのコードを直接ホストで実行します —悪意あるアップロード1つで、サーバーもSSHキーもデータも失われます。このガイドの要点全体は隔離層です：ユーザーのコードは決してホストに触れません。

### 必要なもの

- 空きRAM少なくとも2 GBのLinux VPS（Debian/Ubuntu）（ボットは小さいです。限度はホストしたい数です）。
- Docker + Docker Composeがインストール済み。
- @BotFatherで**2つ**のボットを作るためのTelegramアカウント：**受付ボット**（人々が使うもの）と、インストールを検証するテストボット。
- ターミナルの基礎知識。

### 速いアーキテクチャ

```
Telegramユーザー ──▶ 受付ボット（あなたのVPS）
                       │  状態を読み書き（SQLite）
                       │  Dockerデーモンと話す（unixソケット、範囲限定）
                       ▼
        ┌─────────────────────────────┐
        │  ユーザーごとのコンテナ     │  ホストネットワークなし、ルートread-only、
        │  python:3.12-slim / node:20 │  cpu/mem/pids限度、専用ボリューム
        │  ユーザーのボットを動かす   │  api.telegram.orgとのみ話す
        └─────────────────────────────┘
```

各ユーザーのボットは自分のコンテナで動きます：非rootユーザー、read-onlyファイルシステム、CPU/メモリ/プロセス限度、専用ネットワークとボリューム。受付ボットが唯一の橋で、ホストの秘密をどのコンテナにも決して渡しません。

### ガイド（ステップバイステップ）

1. [セキュリティモデル — 各障壁がなぜ存在するか](docs/security-model.md)
2. [サーバー準備 — Docker、ネットワーク、ユーザー](docs/01-preparar-servidor.md)
3. [ユーザーボット用コンテナテンプレート](docker/README.md)
4. [ランナー — ユーザーコンテナの作成/起動/停止/削除](runner/README.md)
5. [受付ボット — 完全なコード](mostrador/README.md)
6. [プラン、限度、請求（任意）](docs/planes.md)
7. [ウォッチドッグ、バックアップ、保守](docs/operacion.md)
8. [受入テスト — あなたのインストールが安全か検証](docs/pruebas-aceptacion.md)
9. [nftablesによる出口許可リスト](docs/egress-allowlist.md)
10. [脅威モデル](docs/amenazas-y-practicas.md)
11. [適用済み改善と変更履歴](docs/mejoras-aplicadas.md)
12. [顧客と所有者のためのウェブパネル](panel/README.md)
13. [結ばれた運用ノート](notas/README.md)
14. [実行可能例：compose + サンプル顧客](ejemplos/docker-compose.yml)

### セキュリティルール（交渉不可）

- ユーザーのコードはコンテナの中で非rootとして動きます。決してあなたのユーザーとしてではありません。
- ユーザーコンテナはホストのファイルシステム、SSHキー、Dockerソケット（範囲限定の受付プロキシを超えて）、他ユーザーのデータにアクセスできません。
- コンテナごとのリソース限度（cpus/memory/pids）。飢えたボット1つでサーバーを倒しません。
- 受付ボットは生のDockerソケットではなく、**範囲限定ソケットプロキシ**を通じてDockerと話します。
- 秘密（ユーザーボットのトークン）は保存時に暗号化され、コンテナ環境変数として注入されます。
- 毎日のバックアップ。復元は毎月テスト。決して復元したことのないバックアップはバックアップではありません。
- 出口許可リスト：顧客コンテナはapi.telegram.orgにのみ到達します（nftables）。
- ウォッチドッグv2：アンチフラッピング状態、JSONLログ、webhookによる警告、dry-runモード。
- ウェブパネル：ブラウザからボットを管理（chat_id + ウェブキーでログイン、CSRF、レート制限、PBKDF2パスワード）。任意：TLSの後ろに置きます。
- 許可リスト：`BH_ALLOWLIST_IDS` / `BH_ALLOWLIST_FILE` は登録された顧客chat_idのみ受け入れます（顧客のための管理エージェント）。所有者は常に入れます。
- デプロイ前に検証されるプランごとのディスククォータ。各顧客コンテナにcap-drop ALL、no-new-privileges、ログローテーション。
- SHA-256マニフェスト付き毎日バックアップ（`operacion/respaldo-diario.sh`、14日ローテーション）と読み取り専用監視（`operacion/monitoreo.py`）。
- 監査と生成インデックス付きの結ばれた運用ノート（`notas/`）。
- DockerやTelegramなしのテスト + CI：`python3 -m unittest discover -s tests`。

### 状態

テストとCIで保守される、アクティブなガイドと参考コード。例は架空です。このリポジトリには実顧客、認証情報、プライベートデータはありません。

### ライセンス

MIT — 使って、変えて、それでサービスを動かしてください。帰属は歓迎しますが必須ではありません。

---

## 状態とプライバシー

顧客のための管理エージェントに使われるガイドと参考コード。このリポジトリには認証情報もプライベートデータも実顧客もありません：例は架空で、秘密は外、サーバーにあります。著者：Lucas Mateo Tabares Franco。


---

<!-- m374-mapa-visual -->
## 🗺️ リポジトリのビジュアルマップ

[![Last commit](https://img.shields.io/github/last-commit/iglm/bot-host-casa?style=flat-square)](https://github.com/iglm/bot-host-casa/commits) [![Repo size](https://img.shields.io/github/repo-size/iglm/bot-host-casa?style=flat-square)](https://github.com/iglm/bot-host-casa) [![Top language](https://img.shields.io/github/languages/top/iglm/bot-host-casa?style=flat-square)](https://github.com/iglm/bot-host-casa) [![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg?style=flat-square)](LICENSE) [![CI](https://github.com/iglm/bot-host-casa/actions/workflows/ci.yml/badge.svg)](https://github.com/iglm/bot-host-casa/actions/workflows/ci.yml)

このマップは、リポジトリが今日実際に含むものだけをまとめます：ツリー内の 70 ファイル、主言語 Python、ライセンス MIT。上のバッジはGitHubの動的バッジ（最終コミット、サイズ、言語）で、手書きの数字ではありません。リポジトリが変わればバッジも自動で変わります。

### アーキテクチャと流れの概要

```mermaid
flowchart LR
  U["ユーザー"]
  B["Telegramボット"]
  D["分離されたDockerコンテナ"]
  P["パネルと運用"]
  V["検証と証拠"]
  U --> B
  B --> D
  D --> P
  P --> V
```

| 探しているもの | どこにあるか | 使い方／入り方 |
|---|---|---|
| 分離されたDockerコンテナ | [`docker/`](docker/) | リンク先のフォルダやファイルを開き、そのREADMEやガイドに従ってください。 |
| ドキュメント（docs/） | [`docs/`](docs/) | リンク先のフォルダやファイルを開き、そのREADMEやガイドに従ってください。 |
| 例 | [`ejemplos/`](ejemplos/) | リンク先のフォルダやファイルを開き、そのREADMEやガイドに従ってください。 |
| パネルと運用 | [`mostrador/`](mostrador/) | リンク先のフォルダやファイルを開き、そのREADMEやガイドに従ってください。 |
| ドキュメント（docs/） | [`notas/`](notas/) | リンク先のフォルダやファイルを開き、そのREADMEやガイドに従ってください。 |
| パネルと運用 | [`operacion/`](operacion/) | リンク先のフォルダやファイルを開き、そのREADMEやガイドに従ってください。 |
| パネルと運用 | [`panel/`](panel/) | リンク先のフォルダやファイルを開き、そのREADMEやガイドに従ってください。 |
| Telegramボット | [`runner/`](runner/) | リンク先のフォルダやファイルを開き、そのREADMEやガイドに従ってください。 |
| 検証と証拠 | [`tests/`](tests/) | リンク先のフォルダやファイルを開き、そのREADMEやガイドに従ってください。 |

### 実際の形態・プラットフォーム・バージョン

| 形態／プラットフォーム | どこにあるか | 正直な注記 |
|---|---|---|
| Docker aislado | [docker/](docker/) | このREADMEの上のセクションに手順の詳細があります。 |
| Ejemplos | [ejemplos/](ejemplos/) | このREADMEの上のセクションに手順の詳細があります。 |

著者：**Lucas Mateo Tabares Franco** · ライセンス MIT · リポジトリ：[`iglm/bot-host-casa`](https://github.com/iglm/bot-host-casa)

<!-- donaciones-lucas-mateo -->
## このプロジェクトを支援する

このプロジェクトはそのライセンスの下で無料かつオープンソースであり、今後もそうあり続けます。役に立つと感じ、Lucas Mateo Tabares Franco の仕事を支援したい場合は、任意の寄付ができます。寄付は使用の条件ではなく、機能やサポートを買うものでもなく、ライセンスを変更するものでもありません。

- **Binance Pay ID（Binance UID）：** `73300140`

<details>
<summary>暗号資産での寄付</summary>

- **USDT（BEP20 / BNB Smart Chain ネットワーク）：** `0x21a82b85832c9bd69f09481ade36322aff25d125`
- **BTC（Bitcoin ネットワーク）：** `16QGQmpUQBnkSLtwcQQk8oYvLP9Er6EJQT`
- **TRX（Tron / TRC20 ネットワーク；最低入金 >0.99 TRX）：** `TT3zts896npdPcZgv8wTtJRQV7TJzSxaxv`

各資産に示されたネットワークのみを使用してください。別のネットワークで送ると資金を失う可能性があります。
</details>
