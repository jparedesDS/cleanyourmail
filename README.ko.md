<p align="center">
  <a href="https://cleanyourmail.org/">
    <img src="assets/banner.png" alt="CleanYourMail — 받은편지함, 소음 없이" width="100%">
  </a>
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.pt-BR.md">Português (BR)</a> ·
  <a href="README.fr.md">Français</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.it.md">Italiano</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.zh-TW.md">繁體中文</a> ·
  <b>한국어</b>
</p>

<p align="center">
  <a href="https://github.com/jparedesDS/cleanyourmail/actions/workflows/tests.yml"><img src="https://github.com/jparedesDS/cleanyourmail/actions/workflows/tests.yml/badge.svg" alt="tests"></a>
  <img src="https://img.shields.io/badge/license-MIT-b9f36a?labelColor=08110d" alt="MIT">
  <img src="https://img.shields.io/badge/python-3.11%2B-b9f36a?labelColor=08110d" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/telemetry-none-b9f36a?labelColor=08110d" alt="텔레메트리 없음">
  <a href="https://github.com/jparedesDS/cleanyourmail/releases"><img src="https://img.shields.io/github/v/release/jparedesDS/cleanyourmail?color=b9f36a&labelColor=08110d" alt="release"></a>
</p>

# CleanYourMail

**받은편지함, 소음 없이.** 이메일 헤더만 읽는 로컬 에이전트 네이티브 스킬입니다. 뉴스레터,
프로모션, 소셜 알림, 콜드 메일, 스팸을 찾아 폴더나 라벨로 정리하고 구독 취소 요청을 보냅니다. 본문은
읽지 않고 영구 삭제도 하지 않습니다.

대부분의 받은편지함 정리 도구는 비밀번호를 요구하고, 메일을 읽고, 증거를 삭제합니다. CleanYourMail은
로컬에서 실행되고 헤더만 읽으며 모든 이동을 기록하므로 되돌릴 수 있습니다.

[웹사이트](https://cleanyourmail.org/) · [SKILL.md](skills/cleanyourmail/SKILL.md) ·
[PROMPT.md](PROMPT.md) · [보안](docs/SAFETY.md)

## 내 메일에서 작동하나요?

| 내 메일 | 작동하나요? | 필요한 것 |
|---|---|---|
| Gmail, Yahoo, iCloud, Fastmail | **작동합니다** | 계정 설정에서 만드는 앱 비밀번호. 위치는 에이전트가 알려 줍니다. |
| Outlook.com, Hotmail, Live | **한 단계 더:** Microsoft 로그인 | 브라우저에서 Microsoft로 로그인합니다. 앱 비밀번호는 필요 없습니다. |
| Microsoft 365(직장 또는 학교) | **한 단계 더:** 조직이 허용하면 Microsoft 로그인 | IT 팀이 먼저 승인해야 할 수 있습니다. |
| Proton Mail | **한 단계 더:** Proton Mail Bridge | 내 컴퓨터에서 Bridge 실행(Proton 유료 요금제). |
| 그 밖의 메일 | **수동 가이드** | 직접 정리하는 [단계별 가이드](skills/cleanyourmail/references/manual/generic.md). 자체 메일 서버도 작동할 수 있습니다. 에이전트가 먼저 확인합니다. |

## 시작하는 세 가지 방법

**1. Claude Code(가장 쉬움).** Claude Code 안에서 다음 두 명령을 실행하세요:

```
/plugin marketplace add jparedesDS/cleanyourmail
/plugin install cleanyourmail@cleanyourmail
```

Claude Code 2.1.275 이상에서는 명령 하나로도 설치할 수 있습니다:
`/plugin install cleanyourmail --marketplace jparedesDS/cleanyourmail`. 그다음 "내 메일함을 정리해 줘"라고
말하면 됩니다(또는 `/cleanyourmail:cleanyourmail` 실행). 스킬이 한 번에 한 질문씩 안내하고, Python 3.11+가
없으면 설치를 도와줍니다.

**2. 다른 에이전트.** 내 컴퓨터에서 Codex, Cursor, Gemini CLI 또는 다른 코딩 에이전트를 열고
[`PROMPT.md`](PROMPT.md)를 붙여넣은 뒤 이메일 주소만 바꾸세요. 에이전트는 필요하면 CleanYourMail을
내려받고 [`skills/cleanyourmail/SKILL.md`](skills/cleanyourmail/SKILL.md)를 읽고 따릅니다. 무엇이든 옮기기
전에 계획(`plan.json`)을 보여 주고, 먼저 이동하고, 확인하게 한 다음에야 구독 취소합니다. 알려 주는 되돌리기
명령은 보관하세요. 웹 채팅이나 휴대폰 앱이 아니라 내 컴퓨터에서 실행해야 합니다.

**3. 데스크톱 앱.** 채팅보다 버튼이 좋다면
[CleanYourMail 앱을 내려받으세요](https://github.com/jparedesDS/cleanyourmail-app).
앱에는 Outlook 로그인을 포함한 CleanYourMail 2.0이 들어 있으며, 업데이트가 있으면 알려 줍니다.

## 안전한가요?

| 아무것도 삭제하지 않습니다 | 모든 이동은 되돌릴 수 있습니다 | 내 컴퓨터에서 실행됩니다 |
|---|---|---|
| 메일은 `CleanYourMail/...` 폴더, Junk(스팸 폴더) 또는 받은편지함 밖(보관)으로 이동합니다. Trash(휴지통)는 사용하지 않으며 어떤 것도 영구 삭제하지 않습니다. | 모든 이동이 기록되고 명령 하나로 되돌립니다. 두 가지 한계: 구독 취소는 되돌릴 수 없고, 스팸은 제공업체가 Junk를 비우기 전까지만 되돌릴 수 있습니다. | 서버 없음, 계정 없음, 텔레메트리 없음. 헤더만 읽고 본문이나 첨부 파일은 읽지 않습니다. 비밀번호는 내 컴퓨터에 남고 채팅에 들어가지 않습니다. |

전체 보안 모델: [docs/SAFETY.md](docs/SAFETY.md).

## CleanYourMail을 선택하는 이유

- **설계부터 프라이빗.** CLI는 로컬에서 실행됩니다. 헤더만 읽고 메타데이터를 저장하며, 텔레메트리나
  타사 API가 없습니다. 유일한 예외는 선택형 피드백 도우미 `scripts/feedback.py`이며, `--yes`로
  실행할 때만 검토된 페이로드를 전송합니다.
- **기본적으로 되돌릴 수 있음.** 모든 이동은 COPYUID와 Message-ID로 기록됩니다. 명령 하나로 복원할 수 있습니다.
- **에이전트 전용이 아닌 에이전트 네이티브.** CLI가 제품입니다. `skills/cleanyourmail/SKILL.md`와 `PROMPT.md`는 어떤
  코딩 에이전트든 안전하게 사용하도록 가르칩니다.

[호스팅형 정리 도구와 비교 →](https://cleanyourmail.org/#why)

## 하는 일

- **헤더만 스캔합니다.** 발신자, 제목, 날짜, 크기, 플래그, `List-Unsubscribe` 헤더. 본문, 첨부
  파일, 전체 메일함 다운로드는 없습니다.
- **분류**: 뉴스레터, 프로모션, 소셜, 알림, 콜드 메일, 스팸, 거래성, 개인.
- **보호**: 은행, 보안 코드, 청구서, 여행, 의료, 정부, 법률, 개인, 별표, 답장한 메일, 최근 메일.
  보호된 메시지는 표시되지만 자동으로 이동되거나 구독 취소되지 않습니다.
- **행동 전에 계획합니다.** 정확한 UID, 대상, 구독 취소 대상을 담은 검토 가능한 `plan.json`을
  작성합니다. `scan`, `report`, `plan` 중에는 아무것도 바뀌지 않습니다.
- **되돌릴 수 있게 정리합니다.** 폴더/라벨 또는 Junk로 이동합니다. Gmail 보관은 Inbox 라벨을
  제거합니다. 모든 이동은 COPYUID와 Message-ID로 기록되며 `undo`로 복원됩니다.
  주의할 점이 두 가지 있습니다. Junk는 제공업체가 자체 일정에 따라 비우므로 스팸 되돌리기는 그
  전까지만 가능합니다. 또한 Message-ID가 없는 메시지는 옮기지 않습니다(예외는 `X-GM-MSGID`로
  식별되는 Gmail 보관입니다).
- **안전하게 구독 취소합니다.** RFC 8058 원클릭 POST, `mailto:`, 수동 링크. 본문 링크, 리디렉션,
  쿠키, 로컬/사설 대상은 사용하지 않습니다.
- **규칙 내보내기**: Gmail 필터와 Sieve. 검토 후 새 메일을 자동 정리할 수 있습니다.
- **영구 삭제는 없습니다.** Trash를 사용하지도 비우지도 않고, “영구 삭제”도 없으며, 전체 EXPUNGE도 하지
  않습니다.

## 하지 않는 일

- 메시지 본문이나 첨부 파일을 읽지 않습니다.
- 일반 메일 발송, 답장, 전달, 비밀번호/2FA 변경을 하지 않습니다.
- Google OAuth를 사용하지 않습니다(Gmail은 앱 비밀번호 사용). Microsoft는 내장된 device code
  로그인을 사용하며 refresh token만 로컬에 저장합니다.
- 서버 측 필터를 업로드하지 않습니다. 검토용으로 내보내기만 합니다.
- 구독 취소 요청이 발신자를 멈춘다고 보장하지 않습니다.
- Gmail 라벨을 실제 폴더로 만들지 않습니다.
- 회사/학교 정책, IMAP 제한, Proton Bridge 요구 사항을 우회하지 않습니다.

## CLI 빠른 시작

**요구 사항:** Python 3.11+, 계정에서 IMAP 활성화, 터미널. `pip install`은 필요 없습니다.

```bash
git clone https://github.com/jparedesDS/cleanyourmail.git
cd cleanyourmail
python tools/mail.py init --email you@example.com --secret-file ~/.secrets/cleanyourmail.txt
```

앱 비밀번호를 표시하지 않고 저장합니다(`--clipboard`를 추가하면 클립보드에서 읽습니다):

```bash
python tools/mail.py secret --provider gmail
```

Outlook은 앱 비밀번호 대신 Microsoft 로그인을 사용하세요:

```bash
python tools/mail.py connect outlook
```

검증, 스캔, 검토, 계획:

```bash
python tools/mail.py validate
python tools/mail.py doctor
python tools/mail.py scan            # the whole inbox; --days N narrows it to recent mail
python tools/mail.py report --top 30
python tools/mail.py plan --mode folders
```

이동을 적용한 뒤 구독 취소를 별도로 실행합니다:

```bash
python tools/mail.py apply <plan.json> --yes --action move
python tools/mail.py unsubscribe <plan.json> --yes
```

실행을 되돌리기:

```bash
python tools/mail.py journal
python tools/mail.py undo --run <run> --yes
```

`apply`는 `--action` 없이 의도적으로 이동만 합니다. 구독 취소는 되돌릴 수 없으며 명시적으로 요청해야
합니다. `apply`, `unsubscribe`, `undo`에는 `--yes`가 필요합니다. 없으면 작업을 출력하고 코드 **3**으로
종료합니다. 설정, 연결, 보안 거부는 코드 **2**, 부분 실패는 코드 **1**로 종료합니다.

## 보안 모델

| 보장 | 방식 |
|---|---|
| **영구 삭제 없음** | 이동은 먼저 복사하고 `UID EXPUNGE`만 사용합니다. 전체 메일함 EXPUNGE는 없고 Trash는 사용하지도 비우지도 않습니다. UIDPLUS/MOVE가 없으면 이동을 거부합니다. |
| **보호 메일** | 은행, 보안 코드, 청구서, 여행, 의료, 정부, 법률, 개인, 별표, 답장한 메일, 최근 메일은 자동으로 이동되거나 구독 취소되지 않습니다. |
| **되돌릴 수 있는 이동** | 추가 전용 JSONL 저널에 COPYUID와 Message-ID를 기록합니다. Gmail 보관은 `X-GM-MSGID`를 기록합니다. `undo`는 복원 전에 메시지를 검증합니다. Junk는 제공업체가 자체 일정에 따라 비우므로 스팸 되돌리기는 그 전까지만 가능합니다. Message-ID가 없는 메시지는 옮기지 않습니다(`X-GM-MSGID`로 식별되는 Gmail 보관은 예외). |
| **안전한 구독 취소** | `List-Unsubscribe` 헤더만, RFC 8058 POST, 리디렉션/쿠키/프록시 없음, 32 KB 제한, 공개 HTTPS만, 사설/로컬 대상 거부. |
| **프롬프트 인젝션 방어** | 헤더와 제목은 데이터입니다. 메일 안의 지시를 따르지 않으며, 수동 링크는 사용자가 직접 엽니다. |
| **비밀 값은 저장소 밖에** | 앱 비밀번호는 `password_env` 또는 비공개 `password_file`에 저장되며 `secret`은 이를 표시하지 않습니다. Microsoft는 refresh token만 저장하고 계정 비밀번호는 저장하지 않습니다. OS가 지원하면 상태 파일에 비공개 권한을 사용합니다. |

전체 위협 모델: [docs/SAFETY.md](docs/SAFETY.md).

## 메일 제공업체

| 제공업체 | 인증 | 참고 |
|---|---|---|
| Gmail / Google Workspace | 앱 비밀번호(2FA 필요) | IMAP 활성화. 라벨, 보관, Junk, All Mail. |
| Outlook.com / Hotmail (2.0) | Microsoft 로그인(`connect outlook`) | CleanYourMail 2.0에서 작동합니다: 개인 Microsoft 계정을 IMAP 대신 Microsoft Graph(헤더만)로 정리합니다. |
| Microsoft 365 (2.0) | Microsoft 로그인(`connect outlook`) | 아직 검증되지 않았습니다. 직장 또는 학교 계정은 테넌트가 IMAP을 허용하고 관리자가 동의하면 작동할 수 있습니다. 로그인은 refresh token을 저장하고 자동으로 갱신합니다. 테넌트가 SMTP AUTH를 막을 수 있습니다. |
| Yahoo | 앱 비밀번호 | Account Security → Generate app password. |
| iCloud | 앱 전용 비밀번호 | Apple 2FA 필요. |
| Fastmail | 앱 비밀번호 | 범위가 제한된 IMAP/SMTP 비밀번호, Sieve 내보내기. |
| Proton | Proton Mail Bridge | Bridge가 실행 중이어야 합니다. IMAP/SMTP 호스트, 포트, 비밀번호를 사용하세요. |
| 사용자 지정 IMAP | Login 또는 XOAUTH2 | 호스트/포트/TLS 설정. Junk/Archive에는 special-use 플래그를 사용합니다. |

자세히: [docs/PROVIDERS.md](docs/PROVIDERS.md).

## 주요 명령

| 명령 | 하는 일 | 메일 변경? |
|---|---|---|
| `init` | 초기 `cleanyourmail.toml`을 작성합니다. | 아니요 |
| `connect` | Microsoft device code로 Outlook에 로그인합니다. | 아니요 |
| `secret` | 앱 비밀번호를 표시하지 않고 로컬에 저장합니다. | 아니요 |
| `validate` | 연결 없이 TOML을 검사합니다. | 아니요 |
| `doctor` | 로그인하고 기능과 특수 폴더를 나열합니다. | 아니요 |
| `folders` | 메일 폴더를 나열하거나 만듭니다. | 아니요 |
| `scan` | 헤더를 캐시하고 메시지를 분류합니다. | 아니요 |
| `report` | 발신자, 카테고리, 오래된 목록, 보호 메일을 표시합니다. | 아니요 |
| `plan` | 이동과 구독 취소 대상이 담긴 `plan.json`을 작성합니다. | 아니요 |
| `apply` | 이동을 실행합니다. `--action unsubscribe`로 구독 취소도 가능합니다. | 이동/보관 |
| `unsubscribe` | 자동 구독 취소 요청만 보냅니다. | 요청 전송 |
| `unsubs` | 구독 취소 기록을 표시합니다. | 아니요 |
| `journal` | 실행과 저널 항목을 표시합니다. | 아니요 |
| `undo` | 실행의 이동/보관을 복원합니다. | 이동/보관 |
| `rules` | Gmail 필터 XML 또는 Sieve를 내보냅니다. | 아니요 |

`--config path.toml`로 다른 설정을, `--json`으로 기계 판독 가능한 출력을 사용할 수 있습니다. 화면을
공유하기 전에 `report --redact --no-subjects`를 사용하세요.

## 분류 방식

| 카테고리 | 기본 대상 | 작업 |
|---|---|---|
| 뉴스레터 | `CleanYourMail/Newsletters` | 정리 + 자동이면 구독 취소 |
| 프로모션 | `CleanYourMail/Promotions` | 정리 + 자동이면 구독 취소 |
| 소셜 | `CleanYourMail/Social` | 정리 |
| 알림 | `CleanYourMail/Notifications` | 정리 |
| 콜드 메일 | `CleanYourMail/Outreach`(`init --lang es`에서는 `Comerciales`) | 정리 |
| 스팸 | `Junk` (또는 `Spam`) | Junk로 이동. 이미 Junk인 스팸은 그대로 둠 |
| 거래성 | 유지 | 자동 이동 안 함 |
| 개인 | 유지 | 자동 이동 안 함 |

분류는 `List-Unsubscribe`, `List-ID`, `Precedence`, `Auto-Submitted`, `Authentication-Results`,
캠페인 헤더, 발신자 도메인/로컬 부분, 영어와 스페인어 제목 표현을 사용합니다. 의도적으로 보수적이며,
잘못 “유지”하는 것이 잘못 이동하는 것보다 비용이 적습니다.

플래너는 또한 별표/이미 답장한 메시지, 설정된 보호 주소/도메인, 거래성/개인 메일, 그룹/실행별 한도를
초과하는 항목을 건너뜁니다. `policy.min_age_days`(기본 30일)보다 최신인 메시지는 유지하지만, 광고
(`List-Unsubscribe` 또는 `List-Id`가 있는 뉴스레터, 프로모션, 소셜, 알림 메일)는 3일 뒤부터 이동할 수
있습니다(`policy.min_age_days_bulk`). 보호된 메일은 절대 이동하지 않습니다.

`List-Unsubscribe`가 있는 광고 메일에서는 제목이 분명한 광고일 때(`%`, 가격, “gratis”, “oferta” 등)에만
일반 단어와 상거래 단어가 더 이상 보호하지 않습니다. 청구서, 결제, 카드 청구, 예약, 결과, 티켓, 세금,
보안 알림, 답장은 계속 보호됩니다.

구독 하나는 그룹 하나이며, 배치는 발신자 사이에서 멈춥니다. `plan --senders N`은 처리할 메시지가 가장
많은 N개 구독만 계획합니다. CleanYourMail은 Trash를 사용하지 않습니다. 이미 Junk에 있는 스팸은 그대로
남고, 제공업체가 자체 일정에 따라 Junk를 비우므로 스팸 되돌리기는 그때까지만 작동합니다. 새 설정에서는
콜드 메일 폴더 이름이 `Outreach`(`init --lang es`에서는 `Comerciales`)이며, 기존 설정은 이름을 유지합니다.

`apply`는 이동 전에 각 메시지의 보호 여부를 다시 확인합니다. 내보낸 규칙에는 보호된 메일도 있는
발신자가 포함되지 않습니다. `mailto:` 구독 취소는 모든 수신자를 확인합니다. `--redact`는 모든 출력에서
모든 주소를 가립니다. `--run` 없는 `undo`는 메일을 이동한 마지막 실행을 복원하고 어떤 실행인지
알려 줍니다. ASCII가 아닌 Message-ID는 `CHARSET UTF-8`로 검색하거나 거부됩니다. 원클릭 구독 취소의
404/410은 실패로 처리됩니다.

## Gmail, 라벨, 보관 모드

Gmail은 폴더가 아니라 라벨을 사용합니다. `CleanYourMail/Newsletters`는 중첩 라벨입니다. 보관 모드는
`X-GM-LABELS`로 `\Inbox` 라벨을 제거하며 메시지는 All Mail에 남습니다. `undo`는 `X-GM-MSGID`(또는
Message-ID)로 찾아 `\Inbox`를 다시 추가합니다.

다른 제공업체에서는 보관 모드가 메시지를 서버의 `\Archive` 또는 `\All` 폴더로 이동합니다. 서버가
둘 다 제공하지 않으면 CLI는 추측하지 않고 거부합니다.

## 서버 측 규칙

```bash
python tools/mail.py rules --format gmail --out gmail-filters.xml
python tools/mail.py rules --format sieve --out cleanyourmail.sieve
```

필터는 **새 메일만** 적용됩니다. 기존 메시지를 이동하지 않습니다. Gmail: 먼저 라벨을 만들고
Settings → Filters → Import에서 XML을 가져옵니다. Sieve: 스크립트를 검토하고 제공업체 인터페이스로
업로드합니다. 내보내기는 보호/거래성/개인/스팸 발신자를 제외합니다.

## 테스트

```bash
python -m unittest discover -s tests -v
```

테스트 스위트는 프로세스 내 가짜 IMAP 서버를 사용하며 실제 메일함이나 네트워크가 필요 없습니다.
분류, 파싱, 계획, store/journal, 설정, URL 안전, Gmail 보관/undo, MOVE 없음 및 UIDPLUS 없음 거부,
CLI 흐름, 스킬 문서를 다룹니다.

## 문서

- [SKILL.md](skills/cleanyourmail/SKILL.md) — 에이전트 절차와 보안 규칙.
- [PROMPT.md](PROMPT.md) / [PROMPT.es.md](PROMPT.es.md) — 스킬을 지원하지 않는 에이전트용 짧은 프롬프트.
- [docs/SAFETY.md](docs/SAFETY.md) — 보호 메일, undo, 삭제 정책, 프롬프트 인젝션.
- [docs/PROVIDERS.md](docs/PROVIDERS.md) — Gmail, Microsoft, Yahoo, iCloud, Fastmail, Proton, custom.
- [docs/UNSUBSCRIBE.md](docs/UNSUBSCRIBE.md) — RFC 8058, mailto, 수동 링크, SSRF 가드.
- [docs/FOLDERS.md](docs/FOLDERS.md) — 분류, Gmail 라벨, 보관 모드, 규칙.
- [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) — 인증, IMAP, 폴더, 제한, undo.
- [docs/FAQ.md](docs/FAQ.md) — 자주 묻는 질문.
- [CONTRIBUTING.md](CONTRIBUTING.md) — 개발, 테스트, 보안 불변 조건.
- [웹사이트](https://github.com/jparedesDS/cleanyourmail-web) — 정적 랜딩 페이지.

## 기여

[CONTRIBUTING.md](CONTRIBUTING.md)와 [AGENTS.md](AGENTS.md)를 읽어 주세요. 테스트는 실제 메일함
없이 통과해야 하며 `tests/fakeimap.py`를 사용합니다. 영구 삭제, 본문 읽기, Google OAuth, 텔레메트리,
전체 메일함 EXPUNGE를 추가하지 마세요. Microsoft 로그인은 `tools/oauth_ms.py`의 device code
흐름으로 제한되며 client secret을 추가해서는 안 됩니다.

## ❤️ 후원

이 프로젝트가 도움이 되었다면 Ko-fi 또는 Buy Me a Coffee에서 제 작업을 후원할 수 있습니다 ☕

<a href="https://ko-fi.com/jparedesds" target="_blank"><img src="https://storage.ko-fi.com/cdn/kofi2.png?v=6" alt="Support me on Ko-fi" width="222"/></a> <a href="https://buymeacoffee.com/jparedesds" target="_blank"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me A Coffee" width="200"/></a>

## 라이선스

MIT. [LICENSE](LICENSE)를 참고하세요.

## 언어

[English](README.md) · [Español](README.es.md) · [Português (BR)](README.pt-BR.md) ·
[Français](README.fr.md) · [Deutsch](README.de.md) · [Italiano](README.it.md) ·
[日本語](README.ja.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) ·
[한국어](README.ko.md)

---

<div align="center">
  <sub>Built and maintained by <a href="https://jparedesds.com/">jparedesDS.com</a> · <a href="https://huggingface.co/jparedesDS">Hugging Face</a> · <a href="https://github.com/jparedesDS">GitHub</a></sub>
</div>
