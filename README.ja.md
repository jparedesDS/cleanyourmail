<p align="center">
  <a href="https://cleanyourmail.org/">
    <img src="assets/banner.png" alt="CleanYourMail — あなたの受信箱を、ノイズなしで" width="100%">
  </a>
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.pt-BR.md">Português (BR)</a> ·
  <a href="README.fr.md">Français</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.it.md">Italiano</a> ·
  <b>日本語</b> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.zh-TW.md">繁體中文</a> ·
  <a href="README.ko.md">한국어</a>
</p>

<p align="center">
  <a href="https://github.com/jparedesDS/cleanyourmail/actions/workflows/tests.yml"><img src="https://github.com/jparedesDS/cleanyourmail/actions/workflows/tests.yml/badge.svg" alt="tests"></a>
  <img src="https://img.shields.io/badge/license-MIT-b9f36a?labelColor=08110d" alt="MIT">
  <img src="https://img.shields.io/badge/python-3.11%2B-b9f36a?labelColor=08110d" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/telemetry-none-b9f36a?labelColor=08110d" alt="テレメトリなし">
  <a href="https://github.com/jparedesDS/cleanyourmail/releases"><img src="https://img.shields.io/github/v/release/jparedesDS/cleanyourmail?color=b9f36a&labelColor=08110d" alt="release"></a>
</p>

# CleanYourMail

**あなたの受信箱を、ノイズなしで。** メールのヘッダーだけを読む、ローカルで動くエージェント向け
スキルです。ニュースレター、プロモーション、SNS 通知、コールドメール、スパムを見つけ、フォルダーや
ラベルに整理し、配信停止リクエストを送ります。本文は読まず、完全削除は行いません。

ほとんどの受信箱クリーナーはパスワードを求め、メールを読み、証拠を消します。CleanYourMail は
ローカルで動き、ヘッダーだけを読み、すべての移動を記録するので、元に戻せます。

[ウェブサイト](https://cleanyourmail.org/) · [SKILL.md](skills/cleanyourmail/SKILL.md) ·
[PROMPT.md](PROMPT.md) · [安全性](docs/SAFETY.md)

## 自分のメールで使えますか？

| あなたのメール | 使える？ | 必要なもの |
|---|---|---|
| Gmail, Yahoo, iCloud, Fastmail | **使えます** | アカウント設定で作るアプリパスワード。場所はエージェントが案内します。 |
| Outlook.com, Hotmail, Live | **ひと手間必要**：Microsoft サインイン | ブラウザーで Microsoft にサインインします。アプリパスワードは不要です。 |
| Microsoft 365（職場・学校） | **ひと手間必要**：組織が許可していれば Microsoft サインイン | 先に IT 部門の承認が必要な場合があります。 |
| Proton Mail | **ひと手間必要**：Proton Mail Bridge | お使いのコンピューターで Bridge を起動しておきます（Proton の有料プラン）。 |
| その他 | **手動ガイド** | 手作業で整理するための[ステップごとのガイド](skills/cleanyourmail/references/manual/generic.md)。独自のメールサーバーでも使える場合があります。エージェントが先に確認します。 |

## 始め方は 3 通り

**1. Claude Code（いちばん簡単）。** Claude Code の中で次の 2 つのコマンドを実行します：

```
/plugin marketplace add jparedesDS/cleanyourmail
/plugin install cleanyourmail@cleanyourmail
```

Claude Code 2.1.275 以降では 1 つのコマンドでも構いません：
`/plugin install cleanyourmail --marketplace jparedesDS/cleanyourmail`。あとは「受信箱を整理して」と
言うだけです（または `/cleanyourmail:cleanyourmail` を実行）。スキルが 1 問ずつ案内し、Python 3.11+
がなければインストールを手伝います。

**2. ほかのエージェント。** お使いのコンピューターで Codex、Cursor、Gemini CLI などのコーディング
エージェントを開き、[`PROMPT.md`](PROMPT.md) を貼り付けて、メールアドレスだけを書き換えます。
エージェントは必要なら CleanYourMail をダウンロードし、
[`skills/cleanyourmail/SKILL.md`](skills/cleanyourmail/SKILL.md) を読んでそれに従います。何かを
移動する前に計画（`plan.json`）を見せ、まず移動し、あなたに確認してもらってから、配信停止を行います。
渡された元に戻すためのコマンドは保管してください。Web チャットやスマホアプリではなく、あなたの
コンピューター上で動かす必要があります。

**3. デスクトップアプリ。** チャットよりボタンがいいなら
[CleanYourMail アプリをダウンロード](https://github.com/jparedesDS/cleanyourmail-app)してください。
アプリには Outlook のサインインを含む CleanYourMail 2.0 が入っていて、更新があるとお知らせします。

## 安全ですか？

| 何も削除しません | すべての移動は元に戻せます | あなたのコンピューターで動きます |
|---|---|---|
| メールは `CleanYourMail/...` フォルダー、Junk（迷惑メール）、または受信箱の外（アーカイブ）へ移動されます。Trash（ゴミ箱）は使わず、完全削除も一切しません。 | すべての移動は記録され、1 つのコマンドで元に戻せます。制限は 2 つ：配信停止は元に戻せません。スパムはプロバイダーが Junk を空にするまでしか戻せません。 | サーバーなし、アカウントなし、テレメトリなし。ヘッダーだけを読み、本文や添付ファイルは読みません。パスワードはあなたのコンピューターに残り、チャットには入りません。 |

安全モデルの全体：[docs/SAFETY.md](docs/SAFETY.md)。

## CleanYourMail を選ぶ理由

- **設計からプライベート。** CLI はローカルで動きます。ヘッダーだけを読み、メタデータを保存し、
  テレメトリやサードパーティ API はありません。唯一の例外は、オプションのフィードバック補助
  ツール `scripts/feedback.py` です。`--yes` を付けて実行したときにだけ、レビュー済みの
  ペイロードを送信します。
- **デフォルトで元に戻せる。** すべての移動は COPYUID と Message-ID で記録されます。1 つの
  コマンドで復元できます。
- **エージェント専用ではなく、エージェントネイティブ。** CLI が製品です。`skills/cleanyourmail/SKILL.md` と
  `PROMPT.md` が、どのコーディングエージェントでも安全に使えるようにします。

[ホスト型クリーナーとの比較 →](https://cleanyourmail.org/#why)

## できること

- **ヘッダーだけをスキャン。** 送信者、件名、日付、サイズ、フラグ、`List-Unsubscribe`
  ヘッダー。本文、添付ファイル、メールボックス全体のダウンロードはありません。
- **分類**：ニュースレター、プロモーション、ソーシャル、通知、コールドメール、スパム、
  トランザクション、パーソナル。
- **保護**：銀行、セキュリティコード、請求書、旅行、医療、行政、法務、個人、スター付き、返信済み、
  最近のメール。保護されたメッセージは表示されますが、自動で移動・配信停止されることはありません。
- **実行前に計画。** 正確な UID、移動先、配信停止対象を含むレビュー可能な `plan.json` を書き出します。
  `scan`、`report`、`plan` の間は何も変更されません。
- **元に戻せる整理。** フォルダー/ラベルまたは Junk に移動します。Gmail のアーカイブは Inbox
  ラベルを外します。すべての移動は COPYUID と Message-ID で記録され、`undo` で復元できます。
  注意点が 2 つあります。Junk はプロバイダーが独自のスケジュールで空にするため、スパムを元に戻せるのは
  それまでです。また Message-ID のないメッセージは移動しません（例外は Gmail の
  アーカイブで、`X-GM-MSGID` で識別できます）。
- **安全な配信停止。** RFC 8058 のワンクリック POST、`mailto:`、または手動リンク。本文内リンク、
  リダイレクト、Cookie、ローカル/プライベート宛先は使いません。
- **ルールのエクスポート**：Gmail フィルターと Sieve。レビュー後に新しいメールを自動整理できます。
- **完全削除はしません。** Trash は使わず空にもせず、「完全に削除」もなく、一括 EXPUNGE も
  行いません。

## できないこと

- メッセージ本文や添付ファイルは読みません。
- 通常のメール送信、返信、転送、パスワード/2FA の変更はしません。
- Google OAuth は使いません（Gmail はアプリパスワードを使用）。Microsoft は組み込みの device code
  サインインを使い、refresh token のみをローカルに保存します。
- サーバー側フィルターのアップロードはしません。レビュー用にエクスポートするだけです。
- 配信停止リクエストが送信者を止めることを保証しません。
- Gmail のラベルを実際のフォルダーにはしません。
- 会社/学校のポリシー、IMAP 制限、Proton Bridge の要件を回避しません。

## CLI でのクイックスタート

**要件：** Python 3.11+、アカウントで IMAP 有効、ターミナル。`pip install` は不要です。

```bash
git clone https://github.com/jparedesDS/cleanyourmail.git
cd cleanyourmail
python tools/mail.py init --email you@example.com --secret-file ~/.secrets/cleanyourmail.txt
```

アプリパスワードを表示せずに保存します（`--clipboard` を付けるとクリップボードから読み取れます）：

```bash
python tools/mail.py secret --provider gmail
```

Outlook の場合はアプリパスワードを省略し、Microsoft サインインを使います：

```bash
python tools/mail.py connect outlook
```

検証、スキャン、レビュー、計画：

```bash
python tools/mail.py validate
python tools/mail.py doctor
python tools/mail.py scan            # the whole inbox; --days N narrows it to recent mail
python tools/mail.py report --top 30
python tools/mail.py plan --mode folders
```

移動を適用し、その後で配信停止を別々に実行します：

```bash
python tools/mail.py apply <plan.json> --yes --action move
python tools/mail.py unsubscribe <plan.json> --yes
```

実行を元に戻す：

```bash
python tools/mail.py journal
python tools/mail.py undo --run <run> --yes
```

`apply` は `--action` なしだと意図的に移動だけを行います。配信停止は不可逆なので、明示的に
要求する必要があります。`apply`、`unsubscribe`、`undo` には `--yes` が必要です。ない場合は
アクションを表示してコード **3** で終了します。設定・接続・安全上の拒否はコード **2**、部分的な
失敗はコード **1** で終了します。

## 安全モデル

| 保証 | 仕組み |
|---|---|
| **完全削除なし** | 移動はまずコピーし、`UID EXPUNGE` のみを使います。メールボックス全体の EXPUNGE はなく、Trash は使用も空にもしません。UIDPLUS/MOVE がない場合は移動を拒否します。 |
| **保護メール** | 銀行、セキュリティコード、請求書、旅行、医療、行政、法務、個人、スター付き、返信済み、最近のメールは自動で移動・配信停止されません。 |
| **元に戻せる移動** | 追記専用の JSONL ジャーナルに COPYUID と Message-ID を記録します。Gmail アーカイブは `X-GM-MSGID` を記録します。`undo` は復元前にメッセージを検証します。Junk はプロバイダーが独自のスケジュールで空にするため、スパムを元に戻せるのはそれまでです。Message-ID のないメッセージは移動しません（Gmail のアーカイブは `X-GM-MSGID` で識別するため例外）。 |
| **安全な配信停止** | `List-Unsubscribe` ヘッダーのみ、RFC 8058 POST、リダイレクト/Cookie/プロキシなし、32 KB 上限、公開 HTTPS のみ、プライベート/ローカル宛先は拒否。 |
| **プロンプトインジェクション耐性** | ヘッダーと件名はデータです。メール内の指示には従いません。手動リンクはあなたが開くものです。 |
| **秘密情報をリポジトリに入れない** | アプリパスワードは `password_env` または非公開の `password_file` に保存され、`secret` が表示することはありません。Microsoft が保存するのは refresh token のみで、アカウントのパスワードは保存しません。状態ファイルは OS が対応する場合にプライベート権限を使います。 |

完全な脅威モデル：[docs/SAFETY.md](docs/SAFETY.md)。

## プロバイダー

| プロバイダー | 認証 | メモ |
|---|---|---|
| Gmail / Google Workspace | アプリパスワード（2FA 必須） | IMAP を有効化。ラベル、アーカイブ、Junk、All Mail。 |
| Outlook.com / Hotmail (2.0) | Microsoft サインイン（`connect outlook`） | CleanYourMail 2.0 で利用できます。個人の Microsoft アカウントを IMAP ではなく Microsoft Graph（ヘッダーのみ）で整理します。 |
| Microsoft 365 (2.0) | Microsoft サインイン（`connect outlook`） | まだ検証されていません。職場・学校アカウントは、テナントが IMAP を許可し管理者が同意すれば動作する場合があります。サインインは refresh token を保存し、自動で更新します。テナントが SMTP AUTH を無効化する場合があります。 |
| Yahoo | アプリパスワード | Account Security → Generate app password。 |
| iCloud | アプリ専用パスワード | Apple の 2FA が必要。 |
| Fastmail | アプリパスワード | スコープ付き IMAP/SMTP パスワード。Sieve エクスポート。 |
| Proton | Proton Mail Bridge | Bridge の起動が必要。IMAP/SMTP のホスト、ポート、パスワードを使用。 |
| カスタム IMAP | Login または XOAUTH2 | ホスト/ポート/TLS を設定。Junk/Archive には special-use フラグを使用。 |

詳細：[docs/PROVIDERS.md](docs/PROVIDERS.md)。

## よく使うコマンド

| コマンド | 内容 | メールを変更？ |
|---|---|---|
| `init` | 初期 `cleanyourmail.toml` を書き出します。 | いいえ |
| `connect` | Microsoft の device code で Outlook にサインインします。 | いいえ |
| `secret` | アプリパスワードを表示せずにローカルへ保存します。 | いいえ |
| `validate` | 接続せずに TOML を検証します。 | いいえ |
| `doctor` | ログインし、機能と特殊フォルダーを一覧表示します。 | いいえ |
| `folders` | メールフォルダーを一覧表示または作成します。 | いいえ |
| `scan` | ヘッダーをキャッシュし、メッセージを分類します。 | いいえ |
| `report` | 送信者、カテゴリ、古いリスト、保護メールを表示します。 | いいえ |
| `plan` | 移動と配信停止対象を含む `plan.json` を書き出します。 | いいえ |
| `apply` | 移動を実行。`--action unsubscribe` で配信停止も。 | 移動/アーカイブ |
| `unsubscribe` | 自動配信停止リクエストのみ送信します。 | リクエスト送信 |
| `unsubs` | 配信停止の履歴を表示します。 | いいえ |
| `journal` | 実行とジャーナル項目を表示します。 | いいえ |
| `undo` | 実行の移動/アーカイブを復元します。 | 移動/アーカイブ |
| `rules` | Gmail フィルター XML または Sieve を書き出します。 | いいえ |

`--config path.toml` で別の設定、`--json` で機械可読出力を使えます。画面を共有する前に
`report --redact --no-subjects` を使ってください。

## 振り分けの決め方

| カテゴリ | 既定の移動先 | アクション |
|---|---|---|
| ニュースレター | `CleanYourMail/Newsletters` | 整理 + 自動なら配信停止 |
| プロモーション | `CleanYourMail/Promotions` | 整理 + 自動なら配信停止 |
| ソーシャル | `CleanYourMail/Social` | 整理 |
| 通知 | `CleanYourMail/Notifications` | 整理 |
| コールドメール | `CleanYourMail/Outreach`（`init --lang es` では `Comerciales`） | 整理 |
| スパム | `Junk`（または `Spam`） | Junk へ移動。既に Junk のスパムはそのまま残す |
| トランザクション | 保持 | 自動移動しない |
| パーソナル | 保持 | 自動移動しない |

分類には `List-Unsubscribe`、`List-ID`、`Precedence`、`Auto-Submitted`、
`Authentication-Results`、キャンペーンヘッダー、送信者ドメイン/ローカル部、英語とスペイン語の
件名表現を使います。意図的に保守的で、誤って「保持」する方が誤って移動するより安く済みます。

プランナーはさらに、スター付き/返信済み、設定された保護アドレス/ドメイン、
トランザクション/パーソナルメール、グループ/実行ごとの上限を超えるものをスキップします。
`policy.min_age_days`（既定 30）より新しいメッセージは残しますが、広告（`List-Unsubscribe` または
`List-Id` を持つニュースレター、プロモーション、ソーシャル、通知メール）は 3 日後から移動できます
（`policy.min_age_days_bulk`）。保護されたメールは決して移動しません。

`List-Unsubscribe` を持つ広告メールでは、件名が明らかに広告である場合（`%`、価格、「gratis」、
「oferta」など）にだけ、一般的な語や商取引の語が保護しなくなります。請求書、支払い、カード請求、
予約、結果、チケット、税金、セキュリティ通知、返信は引き続き保護されます。

1 つの購読は 1 つのグループで、バッチは送信者の間で止まります。`plan --senders N` は、対象メッセージが
最も多い N 件の購読だけを計画します。CleanYourMail は Trash を使いません。既に Junk にあるスパムは
そのまま残り、プロバイダーは独自のスケジュールで Junk を空にするため、スパムを元に戻せるのはそれまでの間だけ
です。新しい設定ではコールドメール用フォルダーは `Outreach`（`init --lang es` では `Comerciales`）になり、
既存の設定は名前を維持します。

`apply` は移動前に各メッセージの保護判定を再確認します。エクスポートされるルールには、保護メールも
ある送信者は含まれません。`mailto:` の配信停止はすべての宛先を確認します。`--redact` はすべての出力で
全アドレスをマスクします。`--run` なしの `undo` は、メールを移動した最後の実行を復元し、どの実行かを
表示します。ASCII 以外の Message-ID は `CHARSET UTF-8` で検索するか、拒否されます。ワンクリック配信停止の
404/410 は失敗として扱います。

## Gmail、ラベル、アーカイブモード

Gmail にはフォルダーではなくラベルがあります。`CleanYourMail/Newsletters` はネストしたラベルです。アーカイブ
モードは `X-GM-LABELS` で `\Inbox` ラベルを外し、メッセージは All Mail に残ります。`undo` は
`X-GM-MSGID`（または Message-ID）で見つけ、`\Inbox` を戻します。

他のプロバイダーでは、アーカイブモードはサーバーの `\Archive` または `\All` フォルダーへ移動します。
どちらも通知されない場合、CLI は推測せず拒否します。

## サーバー側のルール

```bash
python tools/mail.py rules --format gmail --out gmail-filters.xml
python tools/mail.py rules --format sieve --out cleanyourmail.sieve
```

フィルターは**新着メールのみ**に適用されます。既存メッセージは移動しません。Gmail：先にラベルを
作成し、Settings → Filters → Import で XML をインポートします。Sieve：スクリプトを確認し、
プロバイダーの画面からアップロードします。エクスポーターは保護・トランザクション・パーソナル・
スパムの送信者を除外します。

## テスト

```bash
python -m unittest discover -s tests -v
```

テストスイートはプロセス内の偽 IMAP サーバーを使い、実際のメールボックスやネットワークは不要です。
分類、パース、計画、store/journal、設定、URL 安全性、Gmail アーカイブ/undo、MOVE なし・UIDPLUS
なしの拒否、CLI フロー、スキル文書をカバーします。

## ドキュメント

- [SKILL.md](skills/cleanyourmail/SKILL.md) — エージェント手順と安全ルール。
- [PROMPT.md](PROMPT.md) / [PROMPT.es.md](PROMPT.es.md) — スキル非対応エージェント向けの短いプロンプト。
- [docs/SAFETY.md](docs/SAFETY.md) — 保護メール、undo、削除ポリシー、プロンプトインジェクション。
- [docs/PROVIDERS.md](docs/PROVIDERS.md) — Gmail、Microsoft、Yahoo、iCloud、Fastmail、Proton、custom。
- [docs/UNSUBSCRIBE.md](docs/UNSUBSCRIBE.md) — RFC 8058、mailto、手動リンク、SSRF ガード。
- [docs/FOLDERS.md](docs/FOLDERS.md) — 分類、Gmail ラベル、アーカイブモード、ルール。
- [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) — 認証、IMAP、フォルダー、制限、undo。
- [docs/FAQ.md](docs/FAQ.md) — よくある質問。
- [CONTRIBUTING.md](CONTRIBUTING.md) — 開発、テスト、安全不変条件。
- [ウェブサイト](https://github.com/jparedesDS/cleanyourmail-web) — 静的ランディングページ。

## コントリビュート

[CONTRIBUTING.md](CONTRIBUTING.md) と [AGENTS.md](AGENTS.md) を読んでください。テストスイートは
実際のメールボックスなしで通る必要があります。`tests/fakeimap.py` を使ってください。完全削除、
本文読み取り、Google OAuth、テレメトリ、メールボックス全体の EXPUNGE を追加しないでください。
Microsoft サインインは `tools/oauth_ms.py` の device code フローに限定され、client secret を
追加してはいけません。

## ❤️ サポート

このプロジェクトが役に立ったら、Ko-fi または Buy Me a Coffee で活動を支援できます ☕

<a href="https://ko-fi.com/jparedesds" target="_blank"><img src="https://storage.ko-fi.com/cdn/kofi2.png?v=6" alt="Support me on Ko-fi" width="222"/></a> <a href="https://buymeacoffee.com/jparedesds" target="_blank"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me A Coffee" width="200"/></a>

## ライセンス

MIT。[LICENSE](LICENSE) を参照してください。

## 言語

[English](README.md) · [Español](README.es.md) · [Português (BR)](README.pt-BR.md) ·
[Français](README.fr.md) · [Deutsch](README.de.md) · [Italiano](README.it.md) ·
[日本語](README.ja.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) ·
[한국어](README.ko.md)

---

<div align="center">
  <sub>Built and maintained by <a href="https://jparedesds.com/">jparedesDS.com</a> · <a href="https://huggingface.co/jparedesDS">Hugging Face</a> · <a href="https://github.com/jparedesDS">GitHub</a></sub>
</div>
