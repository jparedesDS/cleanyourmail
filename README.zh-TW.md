<p align="center">
  <a href="https://cleanyourmail.org/">
    <img src="assets/banner.png" alt="CleanYourMail — 你的收件匣，少一點噪音" width="100%">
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
  <b>繁體中文</b> ·
  <a href="README.ko.md">한국어</a>
</p>

<p align="center">
  <a href="https://github.com/jparedesDS/cleanyourmail/actions/workflows/tests.yml"><img src="https://github.com/jparedesDS/cleanyourmail/actions/workflows/tests.yml/badge.svg" alt="tests"></a>
  <img src="https://img.shields.io/badge/license-MIT-b9f36a?labelColor=08110d" alt="MIT">
  <img src="https://img.shields.io/badge/python-3.11%2B-b9f36a?labelColor=08110d" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/telemetry-none-b9f36a?labelColor=08110d" alt="無遙測">
  <a href="https://github.com/jparedesDS/cleanyourmail/releases"><img src="https://img.shields.io/github/v/release/jparedesDS/cleanyourmail?color=b9f36a&labelColor=08110d" alt="release"></a>
</p>

# CleanYourMail

**你的收件匣，少一點噪音。** 一個在本機執行、面向代理的 skill：只讀取郵件標頭，找出電子報、促銷、
社群通知、冷郵件和垃圾郵件，整理到資料夾或標籤，並送出退訂請求——不讀取郵件本文，也絕不
永久刪除。

大多數收件匣清理工具會要求你的密碼、讀取你的郵件並刪除證據。CleanYourMail 在本機執行，只讀標頭，
並記錄每一次移動，所以你可以復原。

[網站](https://cleanyourmail.org/) · [SKILL.md](skills/cleanyourmail/SKILL.md) ·
[PROMPT.md](PROMPT.md) · [安全性](docs/SAFETY.md)

## 我的信箱能用嗎？

| 你的信箱 | 能用嗎？ | 你需要什麼 |
|---|---|---|
| Gmail, Yahoo, iCloud, Fastmail | **可以用** | 一組應用程式密碼，在帳戶設定中建立。代理會告訴你在哪裡。 |
| Outlook.com, Hotmail, Live | **多一步**：Microsoft 登入 | 在瀏覽器中用 Microsoft 登入。不需要應用程式密碼。 |
| Microsoft 365（工作或學校） | **多一步**：Microsoft 登入，前提是你的組織允許 | 可能需要你的 IT 團隊先核准。 |
| Proton Mail | **多一步**：Proton Mail Bridge | 在你的電腦上執行 Bridge（Proton 付費方案）。 |
| 其他信箱 | **手動指南** | 一份手動清理的[逐步指南](skills/cleanyourmail/references/manual/generic.md)。你自己的郵件伺服器也可能可用：代理會先檢查。 |

## 三種開始方式

**1. Claude Code（最簡單）。** 在 Claude Code 中執行這兩個指令：

```
/plugin marketplace add jparedesDS/cleanyourmail
/plugin install cleanyourmail@cleanyourmail
```

Claude Code 2.1.275 或更新版本也接受一個指令：
`/plugin install cleanyourmail --marketplace jparedesDS/cleanyourmail`。然後只要說「清理我的收件匣」
（或執行 `/cleanyourmail:cleanyourmail`）。skill 會一次問一個問題來引導你，缺少 Python 3.11+ 時也會幫你
安裝。

**2. 其他任何代理。** 在你的電腦上開啟 Codex、Cursor、Gemini CLI 或其他程式設計代理，貼上
[`PROMPT.md`](PROMPT.md)，只改你的電子郵件地址。代理會在需要時下載 CleanYourMail，讀取
[`skills/cleanyourmail/SKILL.md`](skills/cleanyourmail/SKILL.md) 並照做：移動任何郵件之前先給你看計畫
（`plan.json`），先移動，讓你檢查，之後才退訂。請保存它給你的復原指令。它必須在你的電腦上執行，不能在
網頁聊天或手機 App 裡執行。

**3. 桌面 App。** 比起聊天更喜歡按鈕？
[下載 CleanYourMail App](https://github.com/jparedesDS/cleanyourmail-app)。
App 已包含 CleanYourMail 2.0（包括 Outlook 登入），有更新時會提醒你。

## 安全嗎？

| 不刪除任何郵件 | 每次移動都可以復原 | 在你的電腦上執行 |
|---|---|---|
| 郵件會被移動到 `CleanYourMail/...` 資料夾、Junk（垃圾郵件資料夾），或移出收件匣（封存）。從不使用 Trash（垃圾桶），也從不永久刪除任何內容。 | 每次移動都有記錄，一個指令就能放回原處。兩個限制：退訂無法復原；垃圾郵件只能在服務商清空 Junk 之前放回。 | 沒有伺服器，沒有帳戶，沒有遙測。只讀郵件標頭，從不讀本文或附件。密碼留在你的電腦上，從不進入聊天。 |

完整安全模型：[docs/SAFETY.md](docs/SAFETY.md)。

## 為什麼選擇 CleanYourMail

- **從設計上保護隱私。** CLI 在本機執行，只讀標頭，儲存中繼資料，沒有遙測，也沒有第三方 API。唯一的例外是選用的意見回饋輔助程式 `scripts/feedback.py`：只有在加上 `--yes` 執行時，才會傳送經過審閱的內容。
- **預設可復原。** 每次移動都用 COPYUID 和 Message-ID 記錄，一個指令即可還原。
- **為代理而生，但不只屬於代理。** CLI 就是產品。`skills/cleanyourmail/SKILL.md` 和 `PROMPT.md` 讓任何程式設計代理都
  能安全使用。

[與託管式清理工具比較 →](https://cleanyourmail.org/#why)

## 它能做什麼

- **只掃描標頭。** 寄件者、主旨、日期、大小、旗標和 `List-Unsubscribe` 標頭。不讀本文、不下載
  附件，也不下載整個信箱。
- **分類**：電子報、促銷、社群、通知、冷郵件、垃圾郵件、交易郵件和個人郵件。
- **保護**銀行、安全驗證碼、發票、旅行、醫療、政府、法律、個人、星號、已回覆和近期郵件。受保護
  郵件會顯示，但絕不會被自動移動或退訂。
- **先計畫再執行。** 產生可審閱的 `plan.json`，包含精確 UID、目標和退訂對象。`scan`、`report`、
  `plan` 期間不會改變任何東西。
- **可逆整理。** 移動到資料夾/標籤或 Junk；Gmail 封存會移除 Inbox 標籤。每次移動都用
  COPYUID 和 Message-ID 記錄，`undo` 可還原。兩點注意：Junk 由服務商依自己的時程清空，
  所以垃圾郵件的復原只在那之前有效；沒有 Message-ID 的郵件永不移動，Gmail 封存除外
  （由 `X-GM-MSGID` 識別）。
- **安全退訂。** RFC 8058 一鍵 POST、`mailto:` 或手動連結。不使用本文連結、重新導向、Cookie 或
  本機/私有目標。
- **匯出規則**：Gmail 篩選器和 Sieve。你審閱後，新郵件可以自動整理。
- **絕不永久刪除。** 從不使用也不清空 Trash，沒有「永久刪除」，也不會做全信箱 EXPUNGE。

## 它不做什麼

- 不讀取郵件本文或附件。
- 不寄送一般郵件、不回覆、不轉寄，也不修改密碼/2FA。
- 不使用 Google OAuth（Gmail 使用應用程式密碼）；Microsoft 使用內建的 device code 登入，且
  只在本機儲存 refresh token。
- 不上傳伺服器端篩選器；只匯出供你審閱。
- 不保證退訂請求一定能阻止寄件者。
- 不會把 Gmail 標籤變成真正的資料夾。
- 不繞過公司/學校政策、IMAP 限制或 Proton Bridge 要求。

## CLI 快速開始

**需求：** Python 3.11+、帳戶已啟用 IMAP，以及終端機。不需要 `pip install`。

```bash
git clone https://github.com/jparedesDS/cleanyourmail.git
cd cleanyourmail
python tools/mail.py init --email you@example.com --secret-file ~/.secrets/cleanyourmail.txt
```

儲存應用程式密碼而不顯示（加上 `--clipboard` 可從剪貼簿讀取）：

```bash
python tools/mail.py secret --provider gmail
```

使用 Outlook 時，略過應用程式密碼，改用 Microsoft 登入：

```bash
python tools/mail.py connect outlook
```

驗證、掃描、審閱並產生計畫：

```bash
python tools/mail.py validate
python tools/mail.py doctor
python tools/mail.py scan            # the whole inbox; --days N narrows it to recent mail
python tools/mail.py report --top 30
python tools/mail.py plan --mode folders
```

執行移動，然後另外退訂：

```bash
python tools/mail.py apply <plan.json> --yes --action move
python tools/mail.py unsubscribe <plan.json> --yes
```

復原一次執行：

```bash
python tools/mail.py journal
python tools/mail.py undo --run <run> --yes
```

`apply` 不加 `--action` 時只執行移動，這是刻意設計。退訂不可逆，必須明確要求。`apply`、
`unsubscribe` 和 `undo` 都需要 `--yes`；否則會印出動作並以代碼 **3** 結束。設定、連線或安全拒絕
以代碼 **2** 結束。部分失敗以代碼 **1** 結束。

## 安全模型

| 保證 | 實作方式 |
|---|---|
| **不永久刪除** | 移動先複製，只使用 `UID EXPUNGE`。不做全信箱 EXPUNGE，絕不使用或清空 Trash。伺服器不支援 UIDPLUS/MOVE 時拒絕移動。 |
| **保護郵件** | 銀行、安全驗證碼、發票、旅行、醫療、政府、法律、個人、星號、已回覆和近期郵件絕不會被自動移動或退訂。 |
| **可逆移動** | 附加式 JSONL 日誌記錄 COPYUID 和 Message-ID。Gmail 封存記錄 `X-GM-MSGID`。`undo` 在還原前驗證郵件。Junk 由服務商依自己的時程清空，垃圾郵件的復原只在那之前有效。沒有 Message-ID 的郵件永不移動，Gmail 封存除外（由 `X-GM-MSGID` 識別）。 |
| **安全退訂** | 僅使用 `List-Unsubscribe` 標頭，RFC 8058 POST，無重新導向/Cookie/代理，32 KB 上限，僅公開 HTTPS，拒絕私有/本機目標。 |
| **抵禦提示注入** | 郵件標頭和主旨都是資料。郵件裡的指令永遠不會被執行；手動連結由你自己開啟。 |
| **密鑰不進入儲存庫** | 應用程式密碼會存入 `password_env` 或私有的 `password_file`；`secret` 絕不顯示它們。Microsoft 只儲存 refresh token，絕不儲存帳戶密碼。作業系統支援時，狀態檔案使用私有權限。 |

完整威脅模型：[docs/SAFETY.md](docs/SAFETY.md)。

## 郵件服務商

| 服務商 | 驗證 | 說明 |
|---|---|---|
| Gmail / Google Workspace | 應用程式密碼（需 2FA） | 啟用 IMAP。標籤、封存、Junk、All Mail。 |
| Outlook.com / Hotmail (2.0) | Microsoft 登入（`connect outlook`） | CleanYourMail 2.0 已支援：透過 Microsoft Graph（僅標頭）而非 IMAP 清理 Microsoft 個人帳戶。 |
| Microsoft 365 (2.0) | Microsoft 登入（`connect outlook`） | 尚未驗證。工作或學校帳戶在租用戶允許 IMAP 且管理員同意時可能可用；登入會儲存 refresh token 並自動更新。租用戶可能停用 SMTP AUTH。 |
| Yahoo | 應用程式密碼 | Account Security → Generate app password。 |
| iCloud | App 專用密碼 | 需要 Apple 2FA。 |
| Fastmail | 應用程式密碼 | 有範圍的 IMAP/SMTP 密碼；Sieve 匯出。 |
| Proton | Proton Mail Bridge | 必須執行 Bridge；使用其 IMAP/SMTP 主機、連接埠和密碼。 |
| 自訂 IMAP | Login 或 XOAUTH2 | 設定主機/連接埠/TLS。Junk/Archive 使用 special-use 旗標。 |

更多細節：[docs/PROVIDERS.md](docs/PROVIDERS.md)。

## 常用指令

| 指令 | 作用 | 會修改郵件嗎？ |
|---|---|---|
| `init` | 產生初始 `cleanyourmail.toml`。 | 否 |
| `connect` | 使用 Microsoft device code 登入 Outlook。 | 否 |
| `secret` | 在本機儲存應用程式密碼而不顯示。 | 否 |
| `validate` | 不連線即可檢查 TOML。 | 否 |
| `doctor` | 登入，列出能力和特殊資料夾。 | 否 |
| `folders` | 列出或建立郵件資料夾。 | 否 |
| `scan` | 快取標頭並分類郵件。 | 否 |
| `report` | 顯示寄件者、類別、舊清單和受保護郵件。 | 否 |
| `plan` | 產生包含移動和退訂目標的 `plan.json`。 | 否 |
| `apply` | 執行移動；加 `--action unsubscribe` 可退訂。 | 移動/封存 |
| `unsubscribe` | 只送出自動退訂請求。 | 送出請求 |
| `unsubs` | 顯示退訂歷史。 | 否 |
| `journal` | 顯示執行和日誌項目。 | 否 |
| `undo` | 還原某次執行的移動/封存。 | 移動/封存 |
| `rules` | 匯出 Gmail 篩選器 XML 或 Sieve。 | 否 |

使用 `--config path.toml` 指定非預設設定，使用 `--json` 取得機器可讀輸出。分享畫面前使用
`report --redact --no-subjects`。

## 如何分類

| 類別 | 預設目標 | 動作 |
|---|---|---|
| 電子報 | `CleanYourMail/Newsletters` | 整理 + 自動退訂（如適用） |
| 促銷 | `CleanYourMail/Promotions` | 整理 + 自動退訂（如適用） |
| 社群 | `CleanYourMail/Social` | 整理 |
| 通知 | `CleanYourMail/Notifications` | 整理 |
| 冷郵件 | `CleanYourMail/Outreach`（`init --lang es` 時為 `Comerciales`） | 整理 |
| 垃圾郵件 | `Junk`（或 `Spam`） | 移到 Junk；已在 Junk 的垃圾郵件留在原處 |
| 交易郵件 | 保留 | 永不自動移動 |
| 個人郵件 | 保留 | 永不自動移動 |

分類使用 `List-Unsubscribe`、`List-ID`、`Precedence`、`Auto-Submitted`、`Authentication-Results`、
行銷標頭、寄件者網域/本機部分，以及英語和西班牙語的主旨措辭。它刻意保守：錯誤地「保留」比錯誤地
移動代價更低。

規劃器也會跳過星號或已回覆郵件、設定的保護地址/網域、交易/個人郵件，以及超過單組或單次執行上限的
郵件。比 `policy.min_age_days`（預設 30 天）更新的郵件會保留，但廣告（帶 `List-Unsubscribe` 或
`List-Id` 的電子報、促銷、社群和通知郵件）可在 3 天後移動（`policy.min_age_days_bulk`）。受保護郵件
絕不會被移動。

在帶 `List-Unsubscribe` 的廣告郵件中，只有當主旨明顯是廣告（`%`、價格、「gratis」、「oferta」等）時，
通用詞和商業詞才不再提供保護。帳單、付款、刷卡扣款、預約、結果、票券、稅務、安全通知和回覆仍受保護。

一個訂閱就是一個群組，批次在寄件者之間停止。`plan --senders N` 只規劃可處理郵件最多的 N 個訂閱。
CleanYourMail 從不使用 Trash；已在 Junk 的垃圾郵件留在原處，由於服務商按自己的節奏清空 Junk，垃圾郵件的
復原只在此之前有效。新設定把冷郵件資料夾命名為 `Outreach`（`init --lang es` 時為 `Comerciales`），
既有設定保留原名稱。

`apply` 在移動前會重新檢查每封郵件是否受保護。匯出的規則從不包含同時有受保護郵件的寄件者。`mailto:`
退訂會檢查所有收件者。`--redact` 會在所有輸出中遮蔽每個地址。不帶 `--run` 的 `undo` 會還原最後一次
移動過郵件的執行並說明是哪一次；非 ASCII 的 Message-ID 用 `CHARSET UTF-8` 搜尋，否則拒絕。一鍵退訂
回傳 404/410 視為失敗。

## Gmail、標籤和封存模式

Gmail 使用標籤而不是資料夾。`CleanYourMail/Newsletters` 是巢狀標籤。封存模式透過 `X-GM-LABELS`
移除 `\Inbox` 標籤，郵件仍留在 All Mail。`undo` 透過 `X-GM-MSGID`（或 Message-ID）找到它並重新
加入 `\Inbox`。

在其他服務商上，封存模式會把郵件移動到伺服器的 `\Archive` 或 `\All` 資料夾。如果伺服器兩者都
不提供，CLI 會拒絕而不是猜測。

## 伺服器端規則

```bash
python tools/mail.py rules --format gmail --out gmail-filters.xml
python tools/mail.py rules --format sieve --out cleanyourmail.sieve
```

篩選器**只影響新郵件**，不會移動既有郵件。Gmail：先建立標籤，然後在 Settings → Filters → Import
匯入 XML。Sieve：審閱腳本，再透過服務商介面上傳。匯出器會排除受保護、交易、個人和垃圾郵件寄件者。

## 測試

```bash
python -m unittest discover -s tests -v
```

測試套件使用程序內假 IMAP 伺服器，不需要真實信箱或網路。涵蓋分類、解析、規劃、store/journal、
設定、URL 安全、Gmail 封存/undo、無 MOVE 和無 UIDPLUS 拒絕、CLI 流程以及 skill 文件。

## 文件

- [SKILL.md](skills/cleanyourmail/SKILL.md) — 代理流程和安全規則。
- [PROMPT.md](PROMPT.md) / [PROMPT.es.md](PROMPT.es.md) — 給不支援 skill 的代理的短提示。
- [docs/SAFETY.md](docs/SAFETY.md) — 保護郵件、undo、刪除政策、提示注入。
- [docs/PROVIDERS.md](docs/PROVIDERS.md) — Gmail、Microsoft、Yahoo、iCloud、Fastmail、Proton、自訂。
- [docs/UNSUBSCRIBE.md](docs/UNSUBSCRIBE.md) — RFC 8058、mailto、手動連結、SSRF 防護。
- [docs/FOLDERS.md](docs/FOLDERS.md) — 分類、Gmail 標籤、封存模式、規則。
- [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) — 驗證、IMAP、資料夾、限制、undo。
- [docs/FAQ.md](docs/FAQ.md) — 常見問題。
- [CONTRIBUTING.md](CONTRIBUTING.md) — 開發、測試和安全不變量。
- [網站](https://github.com/jparedesDS/cleanyourmail-web) — 靜態著陸頁。

## 貢獻

請閱讀 [CONTRIBUTING.md](CONTRIBUTING.md) 和 [AGENTS.md](AGENTS.md)。測試必須在沒有真實信箱的
情況下通過；使用 `tests/fakeimap.py`。不要加入永久刪除、本文讀取、Google OAuth、遙測或全信箱
EXPUNGE。Microsoft 登入僅限於 `tools/oauth_ms.py` 中的 device code 流程；不得加入 client secret。

## ❤️ 支持

如果這個專案對你有幫助，可以透過 Ko-fi 或 Buy Me a Coffee 支持我的工作 ☕

<a href="https://ko-fi.com/jparedesds" target="_blank"><img src="https://storage.ko-fi.com/cdn/kofi2.png?v=6" alt="Support me on Ko-fi" width="222"/></a> <a href="https://buymeacoffee.com/jparedesds" target="_blank"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me A Coffee" width="200"/></a>

## 授權

MIT。參見 [LICENSE](LICENSE)。

## 語言

[English](README.md) · [Español](README.es.md) · [Português (BR)](README.pt-BR.md) ·
[Français](README.fr.md) · [Deutsch](README.de.md) · [Italiano](README.it.md) ·
[日本語](README.ja.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) ·
[한국어](README.ko.md)

---

<div align="center">
  <sub>Built and maintained by <a href="https://jparedesds.com/">jparedesDS.com</a> · <a href="https://huggingface.co/jparedesDS">Hugging Face</a> · <a href="https://github.com/jparedesDS">GitHub</a></sub>
</div>
