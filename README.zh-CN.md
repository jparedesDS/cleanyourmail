<p align="center">
  <a href="https://cleanyourmail.org/">
    <img src="assets/banner.png" alt="CleanYourMail — 你的收件箱，少一点噪音" width="100%">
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
  <b>简体中文</b> ·
  <a href="README.zh-TW.md">繁體中文</a> ·
  <a href="README.ko.md">한국어</a>
</p>

<p align="center">
  <a href="https://github.com/jparedesDS/cleanyourmail/actions/workflows/tests.yml"><img src="https://github.com/jparedesDS/cleanyourmail/actions/workflows/tests.yml/badge.svg" alt="tests"></a>
  <img src="https://img.shields.io/badge/license-MIT-b9f36a?labelColor=08110d" alt="MIT">
  <img src="https://img.shields.io/badge/python-3.11%2B-b9f36a?labelColor=08110d" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/telemetry-none-b9f36a?labelColor=08110d" alt="无遥测">
  <a href="https://github.com/jparedesDS/cleanyourmail/releases"><img src="https://img.shields.io/github/v/release/jparedesDS/cleanyourmail?color=b9f36a&labelColor=08110d" alt="release"></a>
</p>

# CleanYourMail

**你的收件箱，少一点噪音。** 一个本地运行、面向智能体的技能：只读取邮件头，找出简报、促销、社交
通知、冷邮件和垃圾邮件，整理到文件夹或标签，并发送退订请求——不读取正文，也绝不永久删除。

大多数收件箱清理工具会索要密码、读取邮件并删除证据。CleanYourMail 在本地运行，只读邮件头，并
记录每一次移动，所以你可以撤销。

[网站](https://cleanyourmail.org/) · [SKILL.md](skills/cleanyourmail/SKILL.md) ·
[PROMPT.md](PROMPT.md) · [安全](docs/SAFETY.md)

## 我的邮箱能用吗？

| 你的邮箱 | 能用吗？ | 你需要什么 |
|---|---|---|
| Gmail, Yahoo, iCloud, Fastmail | **可以用** | 一个应用专用密码，在账户设置中创建。智能体会告诉你在哪里。 |
| Outlook.com, Hotmail, Live | **多一步**：Microsoft 登录 | 在浏览器中用 Microsoft 登录。不需要应用专用密码。 |
| Microsoft 365（工作或学校） | **多一步**：Microsoft 登录，前提是你的组织允许 | 可能需要你的 IT 团队先批准。 |
| Proton Mail | **多一步**：Proton Mail Bridge | 在你的电脑上运行 Bridge（Proton 付费套餐）。 |
| 其他邮箱 | **手动指南** | 一份手动清理的[分步指南](skills/cleanyourmail/references/manual/generic.md)。你自己的邮件服务器也可能可用：智能体会先检查。 |

## 三种开始方式

**1. Claude Code（最简单）。** 在 Claude Code 中运行这两条命令：

```
/plugin marketplace add jparedesDS/cleanyourmail
/plugin install cleanyourmail@cleanyourmail
```

Claude Code 2.1.275 或更新版本也接受一条命令：
`/plugin install cleanyourmail --marketplace jparedesDS/cleanyourmail`。然后只需说“清理我的收件箱”
（或运行 `/cleanyourmail:cleanyourmail`）。技能会一次问一个问题来引导你，缺少 Python 3.11+ 时也会帮你
安装。

**2. 其他任何智能体。** 在你的电脑上打开 Codex、Cursor、Gemini CLI 或其他编程智能体，粘贴
[`PROMPT.md`](PROMPT.md)，只改你的邮箱地址。智能体会在需要时下载 CleanYourMail，读取
[`skills/cleanyourmail/SKILL.md`](skills/cleanyourmail/SKILL.md) 并照做：移动任何邮件之前先给你看计划
（`plan.json`），先移动，让你检查，之后才退订。请保存它给你的撤销命令。它必须在你的电脑上运行，不能在
网页聊天或手机应用里运行。

**3. 桌面应用。** 更喜欢按钮而不是聊天？
[下载 CleanYourMail 应用](https://github.com/jparedesDS/cleanyourmail-app)。
应用已包含 CleanYourMail 2.0（包括 Outlook 登录），有更新时会提醒你。

## 安全吗？

| 不删除任何邮件 | 每次移动都可以撤销 | 在你的电脑上运行 |
|---|---|---|
| 邮件会被移动到 `CleanYourMail/...` 文件夹、Junk（垃圾邮件文件夹），或移出收件箱（归档）。从不使用 Trash（已删除邮件），也从不永久删除任何内容。 | 每次移动都有记录，一条命令就能放回原处。两个限制：退订无法撤销；垃圾邮件只能在服务商清空 Junk 之前放回。 | 没有服务器，没有账户，没有遥测。只读邮件头，从不读正文或附件。密码留在你的电脑上，从不进入聊天。 |

完整安全模型：[docs/SAFETY.md](docs/SAFETY.md)。

## 为什么选择 CleanYourMail

- **从设计上保护隐私。** CLI 在本地运行，只读邮件头，保存元数据，没有遥测，也没有第三方 API。唯一的例外是可选的反馈辅助脚本 `scripts/feedback.py`：只有在使用 `--yes` 运行时，它才会发送经过审核的内容。
- **默认可撤销。** 每次移动都用 COPYUID 和 Message-ID 记录，一条命令即可恢复。
- **为智能体而生，但不只属于智能体。** CLI 就是产品。`skills/cleanyourmail/SKILL.md` 和 `PROMPT.md` 让任何编程智能体
  都能安全使用。

[与托管式清理工具对比 →](https://cleanyourmail.org/#why)

## 它能做什么

- **只扫描邮件头。** 发件人、主题、日期、大小、标记和 `List-Unsubscribe` 头。不读取正文，不下载
  附件，也不下载整个邮箱。
- **分类**：简报、促销、社交、通知、冷邮件、垃圾邮件、交易邮件和个人邮件。
- **保护**银行、安全验证码、发票、旅行、医疗、政府、法律、个人、星标、已回复和近期邮件。受保护
  邮件会显示，但绝不会被自动移动或退订。
- **先计划再执行。** 生成可审阅的 `plan.json`，包含精确 UID、目标和退订对象。`scan`、`report`、
  `plan` 期间不会改变任何东西。
- **可逆整理。** 移动到文件夹/标签或 Junk；Gmail 归档会移除 Inbox 标签。每次移动都用
  COPYUID 和 Message-ID 记录，`undo` 可恢复。两点注意：Junk 由服务商按自己的时间表清空，
  所以垃圾邮件的撤销只在那之前有效；没有 Message-ID 的邮件永不移动，Gmail 归档除外
  （由 `X-GM-MSGID` 识别）。
- **安全退订。** RFC 8058 一键 POST、`mailto:` 或手动链接。不使用正文链接、重定向、Cookie 或
  本地/私有目标。
- **导出规则**：Gmail 过滤器和 Sieve。你审阅后，新邮件可以自动整理。
- **绝不永久删除。** 从不使用也不清空 Trash，没有“永久删除”，也不会做全邮箱 EXPUNGE。

## 它不做什么

- 不读取邮件正文或附件。
- 不发送普通邮件、不回复、不转发，也不修改密码/2FA。
- 不使用 Google OAuth（Gmail 使用应用专用密码）；Microsoft 使用内置的 device code 登录，并且只在
  本地保存 refresh token。
- 不上传服务器端过滤器；只导出供你审阅。
- 不保证退订请求一定能阻止发件人。
- 不会把 Gmail 标签变成真正的文件夹。
- 不绕过公司/学校政策、IMAP 限制或 Proton Bridge 要求。

## CLI 快速开始

**要求：** Python 3.11+、账户已启用 IMAP，以及终端。无需 `pip install`。

```bash
git clone https://github.com/jparedesDS/cleanyourmail.git
cd cleanyourmail
python tools/mail.py init --email you@example.com --secret-file ~/.secrets/cleanyourmail.txt
```

保存应用专用密码而不回显（加上 `--clipboard` 可从剪贴板读取）：

```bash
python tools/mail.py secret --provider gmail
```

使用 Outlook 时，跳过应用专用密码，改用 Microsoft 登录：

```bash
python tools/mail.py connect outlook
```

验证、扫描、审阅并生成计划：

```bash
python tools/mail.py validate
python tools/mail.py doctor
python tools/mail.py scan            # the whole inbox; --days N narrows it to recent mail
python tools/mail.py report --top 30
python tools/mail.py plan --mode folders
```

执行移动，然后单独退订：

```bash
python tools/mail.py apply <plan.json> --yes --action move
python tools/mail.py unsubscribe <plan.json> --yes
```

撤销一次运行：

```bash
python tools/mail.py journal
python tools/mail.py undo --run <run> --yes
```

`apply` 不带 `--action` 时只执行移动，这是有意设计。退订不可逆，必须明确请求。`apply`、
`unsubscribe` 和 `undo` 都需要 `--yes`；否则会打印操作并以代码 **3** 退出。配置、连接或安全拒绝
以代码 **2** 退出。部分失败以代码 **1** 退出。

## 安全模型

| 保证 | 实现方式 |
|---|---|
| **不永久删除** | 移动先复制，只使用 `UID EXPUNGE`。不做全邮箱 EXPUNGE，绝不使用或清空 Trash。服务器不支持 UIDPLUS/MOVE 时拒绝移动。 |
| **保护邮件** | 银行、安全验证码、发票、旅行、医疗、政府、法律、个人、星标、已回复和近期邮件绝不会被自动移动或退订。 |
| **可逆移动** | 追加式 JSONL 日志记录 COPYUID 和 Message-ID。Gmail 归档记录 `X-GM-MSGID`。`undo` 在恢复前验证邮件。Junk 由服务商按自己的时间表清空，垃圾邮件的撤销只在那之前有效。没有 Message-ID 的邮件永不移动，Gmail 归档除外（由 `X-GM-MSGID` 识别）。 |
| **安全退订** | 仅使用 `List-Unsubscribe` 头，RFC 8058 POST，无重定向/Cookie/代理，32 KB 上限，仅公网 HTTPS，拒绝私有/本地目标。 |
| **抵御提示注入** | 邮件头和主题都是数据。邮件里的指令永远不会被执行；手动链接由你自己打开。 |
| **密钥不进入仓库** | 应用专用密码保存到 `password_env` 或私有的 `password_file`；`secret` 绝不会回显它们。Microsoft 只保存 refresh token，绝不保存账户密码。操作系统支持时，状态文件使用私有权限。 |

完整威胁模型：[docs/SAFETY.md](docs/SAFETY.md)。

## 邮件服务商

| 服务商 | 认证 | 说明 |
|---|---|---|
| Gmail / Google Workspace | 应用专用密码（需 2FA） | 启用 IMAP。标签、归档、Junk、All Mail。 |
| Outlook.com / Hotmail (2.0) | Microsoft 登录（`connect outlook`） | CleanYourMail 2.0 已支持：通过 Microsoft Graph（仅邮件头）而不是 IMAP 清理 Microsoft 个人账户。 |
| Microsoft 365 (2.0) | Microsoft 登录（`connect outlook`） | 尚未验证。工作或学校账户在租户允许 IMAP 且管理员同意时可能可用；登录会保存 refresh token 并自动续期。租户可能禁用 SMTP AUTH。 |
| Yahoo | 应用专用密码 | Account Security → Generate app password。 |
| iCloud | App 专用密码 | 需要 Apple 2FA。 |
| Fastmail | 应用专用密码 | 有范围的 IMAP/SMTP 密码；Sieve 导出。 |
| Proton | Proton Mail Bridge | 必须运行 Bridge；使用其 IMAP/SMTP 主机、端口和密码。 |
| 自定义 IMAP | Login 或 XOAUTH2 | 设置主机/端口/TLS。Junk/Archive 使用 special-use 标记。 |

更多细节：[docs/PROVIDERS.md](docs/PROVIDERS.md)。

## 常用命令

| 命令 | 作用 | 会修改邮件吗？ |
|---|---|---|
| `init` | 生成初始 `cleanyourmail.toml`。 | 否 |
| `connect` | 使用 Microsoft device code 登录 Outlook。 | 否 |
| `secret` | 在本地保存应用专用密码而不回显。 | 否 |
| `validate` | 不连接即可检查 TOML。 | 否 |
| `doctor` | 登录，列出能力和特殊文件夹。 | 否 |
| `folders` | 列出或创建邮件文件夹。 | 否 |
| `scan` | 缓存邮件头并分类邮件。 | 否 |
| `report` | 显示发件人、类别、旧列表和受保护邮件。 | 否 |
| `plan` | 生成包含移动和退订目标的 `plan.json`。 | 否 |
| `apply` | 执行移动；加 `--action unsubscribe` 可退订。 | 移动/归档 |
| `unsubscribe` | 只发送自动退订请求。 | 发送请求 |
| `unsubs` | 显示退订历史。 | 否 |
| `journal` | 显示运行和日志条目。 | 否 |
| `undo` | 恢复某次运行的移动/归档。 | 移动/归档 |
| `rules` | 导出 Gmail 过滤器 XML 或 Sieve。 | 否 |

使用 `--config path.toml` 指定非默认配置，使用 `--json` 获取机器可读输出。分享屏幕前使用
`report --redact --no-subjects`。

## 如何分类

| 类别 | 默认目标 | 操作 |
|---|---|---|
| 简报 | `CleanYourMail/Newsletters` | 整理 + 自动退订（如适用） |
| 促销 | `CleanYourMail/Promotions` | 整理 + 自动退订（如适用） |
| 社交 | `CleanYourMail/Social` | 整理 |
| 通知 | `CleanYourMail/Notifications` | 整理 |
| 冷邮件 | `CleanYourMail/Outreach`（`init --lang es` 时为 `Comerciales`） | 整理 |
| 垃圾邮件 | `Junk`（或 `Spam`） | 移到 Junk；已在 Junk 的垃圾邮件留在原处 |
| 交易邮件 | 保留 | 永不自动移动 |
| 个人邮件 | 保留 | 永不自动移动 |

分类使用 `List-Unsubscribe`、`List-ID`、`Precedence`、`Auto-Submitted`、`Authentication-Results`、
营销头、发件人域名/本地部分，以及英语和西班牙语的主题措辞。它刻意保守：错误地“保留”比错误地
移动代价更低。

规划器还会跳过星标或已回复邮件、配置的保护地址/域名、交易/个人邮件，以及超过单组或单次运行上限的
邮件。比 `policy.min_age_days`（默认 30 天）更新的邮件会保留，但广告（带 `List-Unsubscribe` 或
`List-Id` 的简报、促销、社交和通知邮件）可在 3 天后移动（`policy.min_age_days_bulk`）。受保护邮件
绝不会被移动。

在带 `List-Unsubscribe` 的广告邮件中，只有当主题明显是广告（`%`、价格、“gratis”、“oferta”等）时，
通用词和商业词才不再提供保护。账单、付款、刷卡扣款、预约、结果、票据、税务、安全通知和回复仍受保护。

一个订阅就是一个组，批次在发件人之间停止。`plan --senders N` 只规划可处理邮件最多的 N 个订阅。
CleanYourMail 从不使用 Trash；已在 Junk 的垃圾邮件留在原处，由于服务商按自己的节奏清空 Junk，垃圾邮件的
撤销只在此之前有效。新配置把冷邮件文件夹命名为 `Outreach`（`init --lang es` 时为 `Comerciales`），
已有配置保留原名称。

`apply` 在移动前会重新检查每封邮件是否受保护。导出的规则从不包含同时有受保护邮件的发件人。`mailto:`
退订会检查所有收件人。`--redact` 会在所有输出中遮蔽每个地址。不带 `--run` 的 `undo` 会恢复最后一次
移动过邮件的运行并说明是哪一次；非 ASCII 的 Message-ID 用 `CHARSET UTF-8` 搜索，否则拒绝。一键退订
返回 404/410 视为失败。

## Gmail、标签和归档模式

Gmail 使用标签而不是文件夹。`CleanYourMail/Newsletters` 是嵌套标签。归档模式通过 `X-GM-LABELS`
移除 `\Inbox` 标签，邮件仍留在 All Mail。`undo` 通过 `X-GM-MSGID`（或 Message-ID）找到它并重新
添加 `\Inbox`。

在其他服务商上，归档模式会把邮件移动到服务器的 `\Archive` 或 `\All` 文件夹。如果服务器两者都
不提供，CLI 会拒绝而不是猜测。

## 服务器端规则

```bash
python tools/mail.py rules --format gmail --out gmail-filters.xml
python tools/mail.py rules --format sieve --out cleanyourmail.sieve
```

过滤器**只影响新邮件**，不会移动已有邮件。Gmail：先创建标签，然后在 Settings → Filters → Import
导入 XML。Sieve：审阅脚本，再通过服务商界面上传。导出器会排除受保护、交易、个人和垃圾邮件发件人。

## 测试

```bash
python -m unittest discover -s tests -v
```

测试套件使用进程内假 IMAP 服务器，不需要真实邮箱或网络。覆盖分类、解析、规划、store/journal、
配置、URL 安全、Gmail 归档/undo、无 MOVE 和无 UIDPLUS 拒绝、CLI 流程以及技能文档。

## 文档

- [SKILL.md](skills/cleanyourmail/SKILL.md) — 智能体流程和安全规则。
- [PROMPT.md](PROMPT.md) / [PROMPT.es.md](PROMPT.es.md) — 面向不支持技能智能体的短提示。
- [docs/SAFETY.md](docs/SAFETY.md) — 保护邮件、undo、删除政策、提示注入。
- [docs/PROVIDERS.md](docs/PROVIDERS.md) — Gmail、Microsoft、Yahoo、iCloud、Fastmail、Proton、自定义。
- [docs/UNSUBSCRIBE.md](docs/UNSUBSCRIBE.md) — RFC 8058、mailto、手动链接、SSRF 防护。
- [docs/FOLDERS.md](docs/FOLDERS.md) — 分类、Gmail 标签、归档模式、规则。
- [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) — 认证、IMAP、文件夹、限制、undo。
- [docs/FAQ.md](docs/FAQ.md) — 常见问题。
- [CONTRIBUTING.md](CONTRIBUTING.md) — 开发、测试和安全不变量。
- [网站](https://github.com/jparedesDS/cleanyourmail-web) — 静态落地页。

## 贡献

请阅读 [CONTRIBUTING.md](CONTRIBUTING.md) 和 [AGENTS.md](AGENTS.md)。测试必须在没有真实邮箱的
情况下通过；使用 `tests/fakeimap.py`。不要添加永久删除、正文读取、Google OAuth、遥测或全邮箱
EXPUNGE。Microsoft 登录仅限于 `tools/oauth_ms.py` 中的 device code 流程；不得添加 client secret。

## ❤️ 支持

如果这个项目对你有帮助，可以通过 Ko-fi 或 Buy Me a Coffee 支持我的工作 ☕

<a href="https://ko-fi.com/jparedesds" target="_blank"><img src="https://storage.ko-fi.com/cdn/kofi2.png?v=6" alt="Support me on Ko-fi" width="222"/></a> <a href="https://buymeacoffee.com/jparedesds" target="_blank"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me A Coffee" width="200"/></a>

## 许可证

MIT。参见 [LICENSE](LICENSE)。

## 语言

[English](README.md) · [Español](README.es.md) · [Português (BR)](README.pt-BR.md) ·
[Français](README.fr.md) · [Deutsch](README.de.md) · [Italiano](README.it.md) ·
[日本語](README.ja.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) ·
[한국어](README.ko.md)

---

<div align="center">
  <sub>Built and maintained by <a href="https://jparedesds.com/">jparedesDS.com</a> · <a href="https://huggingface.co/jparedesDS">Hugging Face</a> · <a href="https://github.com/jparedesDS">GitHub</a></sub>
</div>
