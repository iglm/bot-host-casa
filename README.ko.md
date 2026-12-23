<p align="center"><a href="README.md">Español</a> · <a href="README.en.md">English</a> · <a href="README.zh-CN.md">中文简体</a> · <a href="README.pt.md">Português</a> · <a href="README.fr.md">Français</a> · <a href="README.de.md">Deutsch</a> · <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a> · <a href="README.ru.md">Русский</a> · <a href="README.hi.md">हिन्दी</a></p>

# BotHost Casa — 나만의 Telegram 봇 호스팅을 세우는 가이드

**당신의 VPS에 나만의 «봇 호스팅» 서비스를 세우세요: 사용자들은 Telegram 봇(Python 또는 JavaScript)을 올리고, 서버는 각각을 격리된 Docker 컨테이너 안에서 돌리며, 각 사용자는 당신의 Telegram 안내 봇에서 자기 봇을 제어합니다.**

이 가이드는 **안전하게** 세우는 법을 가르칩니다. 찾을 수 있는 Telegram 봇 호스팅 봇 대부분은 소유자 권한으로 사용자 코드를 호스트에서 직접 실행합니다 —악성 업로드 하나면 서버도 SSH 키도 데이터도 사라집니다. 이 가이드의 요점 전체는 격리 층입니다: 사용자 코드는 결코 호스트에 닿지 않습니다.

### 필요한 것

- 빈 RAM 최소 2 GB인 Linux VPS(Debian/Ubuntu)(봇은 작습니다; 한계는 호스팅하고 싶은 수입니다).
- Docker + Docker Compose 설치됨.
- @BotFather로 **두 개**의 봇을 만들 Telegram 계정: **안내 봇**(사람들이 쓰는 것)과 설치를 검증할 테스트 봇.
- 터미널 기초 지식.

### 빠른 아키텍처

```
Telegram 사용자 ──▶ 안내 봇(당신의 VPS)
                      │  상태 읽기/쓰기(SQLite)
                      │  Docker 데몬과 대화(unix 소켓, 범위 제한)
                      ▼
        ┌─────────────────────────────┐
        │  사용자별 컨테이너          │  호스트 네트워크 없음, 루트 read-only,
        │  python:3.12-slim / node:20 │  cpu/mem/pids 한계, 전용 볼륨
        │  사용자 봇을 돌림           │  api.telegram.org와만 대화
        └─────────────────────────────┘
```

각 사용자 봇은 자기 컨테이너에서 돕니다: 비root 사용자, read-only 파일 시스템, CPU/메모리/프로세스 한계, 전용 네트워크와 볼륨. 안내 봇이 유일한 다리이며 호스트 비밀을 어떤 컨테이너에도 결코 넘기지 않습니다.

### 가이드(단계별)

1. [보안 모델 — 각 장벽이 왜 존재하는가](docs/security-model.md)
2. [서버 준비 — Docker, 네트워크, 사용자](docs/01-preparar-servidor.md)
3. [사용자 봇용 컨테이너 템플릿](docker/README.md)
4. [러너 — 사용자 컨테이너 만들기/시작/멈추기/지우기](runner/README.md)
5. [안내 봇 — 완전한 코드](mostrador/README.md)
6. [요금제, 한계, 청구(선택)](docs/planes.md)
7. [워치독, 백업, 유지 관리](docs/operacion.md)
8. [인수 테스트 — 당신의 설치가 안전한지 검증](docs/pruebas-aceptacion.md)
9. [nftables로 나가는 허용 목록](docs/egress-allowlist.md)
10. [위협 모델](docs/amenazas-y-practicas.md)
11. [적용된 개선과 변경 기록](docs/mejoras-aplicadas.md)
12. [고객과 소유자를 위한 웹 패널](panel/README.md)
13. [묶인 운영 노트](notas/README.md)
14. [실행 가능 예제: compose + 표본 고객](ejemplos/docker-compose.yml)

### 보안 규칙(협상 불가)

- 사용자 코드는 컨테이너 안에서 비root로 돕니다. 결코 당신의 사용자로는 아닙니다.
- 사용자 컨테이너는 호스트 파일 시스템, SSH 키, Docker 소켓(범위 제한 안내 프록시를 넘어), 다른 사용자 데이터에 접근할 수 없습니다.
- 컨테이너별 자원 한계(cpus/memory/pids). 굶주린 봇 하나가 서버를 쓰러뜨리지 않습니다.
- 안내 봇은 날것의 Docker 소켓이 아니라 **범위 제한 소켓 프록시**를 통해 Docker와 대화합니다.
- 비밀(사용자 봇 토큰)은 저장 시 암호화되고 컨테이너 환경 변수로 주입됩니다.
- 매일 백업; 복원은 매달 테스트. 결코 복원한 적 없는 백업은 백업이 아닙니다.
- 나가는 허용 목록: 고객 컨테이너는 api.telegram.org에만 닿습니다(nftables).
- 워치독 v2: 안티플래핑 상태, JSONL 로그, webhook 경고, dry-run 모드.
- 웹 패널: 브라우저에서 봇 관리(chat_id + 웹 키 로그인, CSRF, 속도 제한, PBKDF2 비밀번호). 선택: TLS 뒤에 두세요.
- 허용 목록: `BH_ALLOWLIST_IDS` / `BH_ALLOWLIST_FILE`은 등록된 고객 chat_id만 받아들입니다(고객을 위한 관리 에이전트); 소유자는 항상 통과합니다.
- 배포 전에 검증되는 요금제별 디스크 쿼터; 각 고객 컨테이너에 cap-drop ALL, no-new-privileges, 로그 회전.
- SHA-256 매니페스트 있는 매일 백업(`operacion/respaldo-diario.sh`, 14일 회전)과 읽기 전용 모니터링(`operacion/monitoreo.py`).
- 감사와 생성 인덱스가 있는 묶인 운영 노트(`notas/`).
- Docker나 Telegram 없는 테스트 + CI: `python3 -m unittest discover -s tests`.

### 상태

테스트와 CI로 유지 관리되는 활성 가이드와 참고 코드. 예제는 가공입니다; 이 저장소에는 실제 고객, 자격 증명, 비공개 데이터가 없습니다.

### 라이선스

MIT — 쓰고, 바꾸고, 그것으로 서비스를 돌리세요. 출처 표기는 고맙지만 필수는 아닙니다.

---

## 상태와 개인정보

고객을 위한 관리 에이전트에 쓰이는 가이드와 참고 코드. 이 저장소에는 자격 증명도 비공개 데이터도 실제 고객도 없습니다: 예제는 가공이며 비밀은 밖, 서버에 삽니다. 저자: Lucas Mateo Tabares Franco.


---

<!-- m374-mapa-visual -->
## 🗺️ 저장소 비주얼 맵

[![Last commit](https://img.shields.io/github/last-commit/iglm/bot-host-casa?style=flat-square)](https://github.com/iglm/bot-host-casa/commits) [![Repo size](https://img.shields.io/github/repo-size/iglm/bot-host-casa?style=flat-square)](https://github.com/iglm/bot-host-casa) [![Top language](https://img.shields.io/github/languages/top/iglm/bot-host-casa?style=flat-square)](https://github.com/iglm/bot-host-casa) [![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg?style=flat-square)](LICENSE) [![CI](https://github.com/iglm/bot-host-casa/actions/workflows/ci.yml/badge.svg)](https://github.com/iglm/bot-host-casa/actions/workflows/ci.yml)

이 맵은 저장소가 오늘 실제로 담고 있는 것만 요약합니다: 트리의 파일 70개, 주 언어 Python, 라이선스 MIT. 위 배지는 손으로 쓴 숫자가 아니라 GitHub 동적 배지(마지막 커밋, 크기, 언어)이며, 저장소가 바뀌면 배지도 자동으로 바뀝니다.

### 아키텍처와 흐름 한눈에 보기

```mermaid
flowchart LR
  U["사용자"]
  B["Telegram 봇"]
  D["격리된 Docker 컨테이너"]
  P["패널과 운영"]
  V["검증과 증거"]
  U --> B
  B --> D
  D --> P
  P --> V
```

| 찾는 것 | 어디에 있는지 | 사용법/들어가는 법 |
|---|---|---|
| 격리된 Docker 컨테이너 | [`docker/`](docker/) | 링크된 폴더나 파일을 열고 그 README나 가이드를 따르세요. |
| 문서(docs/) | [`docs/`](docs/) | 링크된 폴더나 파일을 열고 그 README나 가이드를 따르세요. |
| 예제 | [`ejemplos/`](ejemplos/) | 링크된 폴더나 파일을 열고 그 README나 가이드를 따르세요. |
| 패널과 운영 | [`mostrador/`](mostrador/) | 링크된 폴더나 파일을 열고 그 README나 가이드를 따르세요. |
| 문서(docs/) | [`notas/`](notas/) | 링크된 폴더나 파일을 열고 그 README나 가이드를 따르세요. |
| 패널과 운영 | [`operacion/`](operacion/) | 링크된 폴더나 파일을 열고 그 README나 가이드를 따르세요. |
| 패널과 운영 | [`panel/`](panel/) | 링크된 폴더나 파일을 열고 그 README나 가이드를 따르세요. |
| Telegram 봇 | [`runner/`](runner/) | 링크된 폴더나 파일을 열고 그 README나 가이드를 따르세요. |
| 검증과 증거 | [`tests/`](tests/) | 링크된 폴더나 파일을 열고 그 README나 가이드를 따르세요. |

### 실제 형태, 플랫폼, 버전

| 형태/플랫폼 | 어디에 있는지 | 솔직한 메모 |
|---|---|---|
| Docker aislado | [docker/](docker/) | 이 README 위쪽 섹션에 단계별 설명이 있습니다. |
| Ejemplos | [ejemplos/](ejemplos/) | 이 README 위쪽 섹션에 단계별 설명이 있습니다. |

저자: **Lucas Mateo Tabares Franco** · 라이선스 MIT · 저장소: [`iglm/bot-host-casa`](https://github.com/iglm/bot-host-casa)

<!-- donaciones-lucas-mateo -->
## 이 프로젝트 후원하기

이 프로젝트는 그 라이선스 아래 무료이며 오픈 소스이고, 앞으로도 그럴 것입니다. 유용하다고 느끼고 Lucas Mateo Tabares Franco의 일을 후원하고 싶다면 자발적으로 기부할 수 있습니다. 기부는 사용의 요건이 아니며, 기능이나 지원을 사지 않고, 라이선스를 바꾸지 않습니다.

- **Binance Pay ID(Binance UID):** `73300140`

<details>
<summary>암호화폐 기부</summary>

- **USDT(BEP20 / BNB Smart Chain 네트워크):** `0x21a82b85832c9bd69f09481ade36322aff25d125`
- **BTC(Bitcoin 네트워크):** `16QGQmpUQBnkSLtwcQQk8oYvLP9Er6EJQT`
- **TRX(Tron / TRC20 네트워크; 최소 입금 >0.99 TRX):** `TT3zts896npdPcZgv8wTtJRQV7TJzSxaxv`

각 자산에 표시된 네트워크만 사용하세요; 다른 네트워크로 보내면 자금을 잃을 수 있습니다.
</details>
