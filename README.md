<p align="center">
  <a href="https://cleanyourmail.org/">
    <img src="assets/banner.png" alt="CleanYourMail — your inbox, minus the noise" width="100%">
  </a>
</p>

<p align="center">
  <b>English</b> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.pt-BR.md">Português (BR)</a> ·
  <a href="README.fr.md">Français</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.it.md">Italiano</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.zh-TW.md">繁體中文</a> ·
  <a href="README.ko.md">한국어</a>
</p>

<p align="center">
  <a href="https://github.com/jparedesDS/cleanyourmail/actions/workflows/tests.yml"><img src="https://github.com/jparedesDS/cleanyourmail/actions/workflows/tests.yml/badge.svg" alt="tests"></a>
  <img src="https://img.shields.io/badge/license-MIT-b9f36a?labelColor=08110d" alt="MIT">
  <img src="https://img.shields.io/badge/python-3.11%2B-b9f36a?labelColor=08110d" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/telemetry-none-b9f36a?labelColor=08110d" alt="No telemetry">
  <a href="https://github.com/jparedesDS/cleanyourmail/releases"><img src="https://img.shields.io/github/v/release/jparedesDS/cleanyourmail?color=b9f36a&labelColor=08110d" alt="release"></a>
</p>

# CleanYourMail

**Your inbox, minus the noise.** A local, agent-native skill that reads email headers, finds
newsletters, promotions, social notifications, cold outreach and spam, files them into folders or
labels, and sends unsubscribe requests — without reading message bodies and without permanently
deleting anything.

Most inbox cleaners ask for your password, read your mail and delete the evidence. CleanYourMail
runs locally, reads headers only and journals every move, so you can undo it.

[Website](https://cleanyourmail.org/) · [SKILL.md](skills/cleanyourmail/SKILL.md) ·
[PROMPT.md](PROMPT.md) · [Safety](docs/SAFETY.md)

## Does it work with my email?

| Your email | Does it work? | What you need |
|---|---|---|
| Gmail, Yahoo, iCloud, Fastmail | **Works** | An app password, made in your account settings. The agent shows you where. |
| Outlook.com, Hotmail, Live | **One extra step:** Microsoft sign-in | You sign in with Microsoft in your browser. No app password. |
| Microsoft 365 (work or school) | **One extra step:** Microsoft sign-in, if your organization allows it | Your IT team may have to approve it first. |
| Proton Mail | **One extra step:** Proton Mail Bridge | Bridge running on your computer (paid Proton plans). |
| Anything else | **Manual guide** | A [step-by-step guide](skills/cleanyourmail/references/manual/generic.md) to clean up by hand. Your own mail server may also work: the agent checks first. |

## Three ways to start

**1. Claude Code (easiest).** Run these two commands inside Claude Code:

```
/plugin marketplace add jparedesDS/cleanyourmail
/plugin install cleanyourmail@cleanyourmail
```

Claude Code 2.1.275 or newer also accepts one command:
`/plugin install cleanyourmail --marketplace jparedesDS/cleanyourmail`. Then just say "Clean my inbox"
(or run `/cleanyourmail:cleanyourmail`). The skill guides you one question at a time and helps you
install Python 3.11+ if it is missing.

**2. Any other agent.** Open Codex, Cursor, Gemini CLI or another coding agent on your computer, paste
[`PROMPT.md`](PROMPT.md) and change only your email address. The agent downloads CleanYourMail if
needed, reads [`skills/cleanyourmail/SKILL.md`](skills/cleanyourmail/SKILL.md) and follows it: it
shows you the plan (`plan.json`) before anything moves, moves first, lets you check, and only then
unsubscribes. Keep the undo command it gives you. It must run on your computer, not in a web chat or
the phone app.

**3. The desktop app.** Prefer buttons to chat?
[Download the CleanYourMail app](https://github.com/jparedesDS/cleanyourmail-app).
The app includes CleanYourMail 2.0, Outlook sign-in too, and tells you when an update is ready.

## Is it safe?

| Nothing is deleted | Every move can be undone | Runs on your computer |
|---|---|---|
| Mail is moved into `CleanYourMail/...` folders, into Junk or out of the inbox (archive). The Trash is never used, and nothing is ever permanently deleted. | Every move is recorded, and one command puts it back. Two limits: unsubscribing cannot be undone, and spam can be put back only until the provider empties Junk. | No server, no account, no telemetry. It reads headers only, never message bodies or attachments. Passwords stay on your computer and never go into the chat. |

Full safety model: [docs/SAFETY.md](docs/SAFETY.md).

## Why CleanYourMail

- **Private by construction.** The CLI runs locally. It reads headers only, stores metadata, and has
  no telemetry or third-party API of its own. The separate opt-in feedback helper is the only
  exception: it posts a reviewed payload only when run with `--yes`.
- **Reversible by default.** Every move is journaled with COPYUID and Message-ID. One command
  restores it.
- **Agent-native, not agent-only.** The CLI is the product. `skills/cleanyourmail/SKILL.md` and `PROMPT.md` teach any
  coding agent to use it safely.

[Compare with hosted inbox cleaners →](https://cleanyourmail.org/#why)

## What it does

- **Scans headers only.** Sender, subject, date, size, flags and `List-Unsubscribe` headers. No
  bodies, no attachments, no full-mailbox download.
- **Classifies** mail into newsletter, promotion, social, notification, cold outreach, spam,
  transactional and personal.
- **Protects** bank, security, invoice, travel, medical, government, legal, personal, starred,
  answered and recent mail. Protected messages are shown but never auto-moved or auto-unsubscribed.
- **Plans before acting.** Writes a reviewable `plan.json` with exact UIDs, destinations and
  unsubscribe targets. Nothing changes during `scan`, `report` or `plan`.
- **Files reversibly.** Moves to folders/labels or Junk; Gmail archive removes the Inbox label.
  Every move is journaled with COPYUID and Message-ID, and `undo` restores it. Two caveats: your
  provider empties Junk on its own schedule, so undo for spam works only until then; and a message
  without a Message-ID is never moved, except by Gmail archive, where `X-GM-MSGID` identifies it.
- **Unsubscribes safely.** RFC 8058 one-click POST, `mailto:`, or a manual link. No body links, no
  redirects, no cookies, no local/private targets.
- **Exports rules** for Gmail filters and Sieve, so new mail can be filed automatically after you
  review the rules.
- **Never permanently deletes.** It never uses the Trash, never empties it, has no “delete
  forever”, and never runs a bare expunge.

## What it does not do

- It does not read message bodies or attachments.
- It does not send normal email, reply, forward, or change passwords/2FA.
- It does not acquire Google OAuth tokens; Gmail uses an App Password. Microsoft uses a built-in
  device-code sign-in and stores only a refresh token locally.
- It does not upload server-side filters; it exports them for review.
- It does not guarantee that an unsubscribe request stops a sender.
- It does not make Gmail folders into real folders: Gmail labels are labels.
- It does not bypass a work/school tenant policy, IMAP restrictions, or Proton Bridge requirements.

## CLI quick start

**Requirements:** Python 3.11+, IMAP enabled on the account, and a terminal. No `pip install`.

```bash
git clone https://github.com/jparedesDS/cleanyourmail.git
cd cleanyourmail
python tools/mail.py init --email you@example.com --secret-file ~/.secrets/cleanyourmail.txt
```

Save the app password without echoing it (add `--clipboard` to read it from the clipboard):

```bash
python tools/mail.py secret --provider gmail
```

For Outlook, skip the app password and use the Microsoft sign-in:

```bash
python tools/mail.py connect outlook
```

Validate, scan, review and plan:

```bash
python tools/mail.py validate
python tools/mail.py doctor
python tools/mail.py scan            # the whole inbox; --days N narrows it to recent mail
python tools/mail.py report --top 30
python tools/mail.py plan --mode folders
```

Apply moves, then unsubscribe separately:

```bash
python tools/mail.py apply <plan.json> --yes --action move
python tools/mail.py unsubscribe <plan.json> --yes
```

Undo a run:

```bash
python tools/mail.py journal
python tools/mail.py undo --run <run> --yes
```

`apply` without `--action` is moves-only on purpose. Unsubscribe is irreversible and must be requested
explicitly. `apply`, `unsubscribe` and `undo` require `--yes`; without it they print the actions and
exit with code **3**. A config, connection or safety refusal exits with code **2**. Partial failures
exit with code **1**.

## Safety model

| Guarantee | How it works |
|---|---|
| **No permanent deletion** | Moves copy first and use `UID EXPUNGE` only. No mailbox-wide expunge; the Trash is never used or emptied. If the server lacks UIDPLUS/MOVE, moves are refused. |
| **Protected mail** | Banks, security codes, invoices, travel, medical, government, legal, personal, starred, answered and recent mail are never auto-moved or auto-unsubscribed. |
| **Reversible moves** | An append-only JSONL journal records COPYUID and Message-ID. Gmail archive records `X-GM-MSGID`. `undo` verifies the message before restoring. The provider empties Junk on its own schedule, so spam undo works only until then. A message without a Message-ID is never moved, except by Gmail archive, where `X-GM-MSGID` identifies it. |
| **Safe unsubscribe** | `List-Unsubscribe` headers only, RFC 8058 POST, no redirects/cookies/proxies, 32 KB cap, public HTTPS only, private/local targets rejected. |
| **Prompt-injection resistant** | Headers and subjects are data. Instructions inside email are never followed; manual links are for you to open. |
| **Secrets stay out** | App passwords go to `password_env` or a private `password_file`; `secret` never echoes them. Microsoft stores only a refresh token, never the account password. State files use private permissions where the OS supports it. |

Full threat model: [docs/SAFETY.md](docs/SAFETY.md).

## Providers

| Provider | Authentication | Notes |
|---|---|---|
| Gmail / Google Workspace | App Password (2FA required) | Enable IMAP. Labels; archive; Junk; All Mail. |
| Outlook.com / Hotmail (2.0) | Microsoft sign-in (`connect outlook`) | Works in CleanYourMail 2.0, which cleans personal Microsoft accounts through Microsoft Graph (headers only) instead of IMAP. |
| Microsoft 365 (2.0) | Microsoft sign-in (`connect outlook`) | Not yet validated. Work/school accounts may work if the tenant allows IMAP and an administrator grants consent; the sign-in stores a refresh token and renews it automatically. SMTP AUTH may be disabled by the tenant. |
| Yahoo | App password | Account Security → Generate app password. |
| iCloud | App-specific password | Apple 2FA required. |
| Fastmail | App password | Scoped IMAP/SMTP password; Sieve export. |
| Proton | Proton Mail Bridge | Bridge must run; use its IMAP/SMTP host, port and password. |
| Custom IMAP | Login or XOAUTH2 | Set host/port/TLS. Special-use flags are used for Junk/Archive. |

More detail: [docs/PROVIDERS.md](docs/PROVIDERS.md).

## Common commands

| Command | What it does | Changes mail? |
|---|---|---|
| `init` | Write a starter `cleanyourmail.toml`. | No |
| `connect` | Sign in to Outlook with Microsoft (device code). | No |
| `secret` | Save an app password locally without echoing it. | No |
| `validate` | Check the TOML without connecting. | No |
| `doctor` | Log in, list capabilities and special folders. | No |
| `folders` | List or create mail folders. | No |
| `scan` | Cache headers and classify messages. | No |
| `report` | Show senders, categories, stale lists and protected mail. | No |
| `plan` | Write `plan.json` with moves and unsubscribe targets. | No |
| `apply` | Execute moves; add `--action unsubscribe` for requests. | Moves/archives |
| `unsubscribe` | Send automatic unsubscribe requests only. | Sends requests |
| `unsubs` | Show unsubscribe history. | No |
| `journal` | Show runs and journal entries. | No |
| `undo` | Restore a run's moves/archives. | Moves/archives |
| `rules` | Export Gmail filter XML or Sieve. | No |

Use `--config path.toml` for a non-default config and `--json` for machine-readable output. Use
`report --redact --no-subjects` before sharing a screen.

## How it decides

| Category | Destination by default | Action |
|---|---|---|
| newsletter | `CleanYourMail/Newsletters` | file + unsubscribe if automatic |
| promotion | `CleanYourMail/Promotions` | file + unsubscribe if automatic |
| social | `CleanYourMail/Social` | file |
| notification | `CleanYourMail/Notifications` | file |
| cold | `CleanYourMail/Outreach` (`Comerciales` with `init --lang es`) | file |
| spam | `Junk` (or `Spam`) | move to Junk; spam already in Junk stays there |
| transactional | kept | never auto-moved |
| personal | kept | never auto-moved |

Classification uses `List-Unsubscribe`, `List-ID`, `Precedence`, `Auto-Submitted`,
`Authentication-Results`, campaign headers, sender domains/local parts, and subject wording in
English and Spanish. It is deliberately conservative: a false “keep” is cheaper than a false move.

The planner also skips starred or already answered messages, configured protected addresses/domains,
transactional/personal mail, and anything over the per-group or per-run limits. Messages younger than
`policy.min_age_days` (default 30) are kept, except advertising (newsletter, promotion, social or
notification mail with `List-Unsubscribe` or `List-Id`), which can move after 3 days
(`policy.min_age_days_bulk`). Protected mail is never moved.

In advertising mail with `List-Unsubscribe`, generic and commerce words stop protecting only when the
subject is clearly advertising (a `%`, a price, “gratis”, “oferta”...). Bills, payments, card charges,
appointments, results, tickets, tax, security notices and replies stay protected.

One subscription is one group, and batches stop between senders. `plan --senders N` plans only the
N subscriptions with the most actionable messages. CleanYourMail never uses the Trash; spam already
in Junk stays there, and because providers empty Junk on their own schedule, undo for spam works only
until then. New configs name the cold-outreach folder `Outreach` (`Comerciales` with `init --lang es`);
existing configs keep their names.

`apply` re-checks the protected verdict of each message before moving it. Exported rules never include
a sender that also has protected mail. A `mailto:` unsubscribe checks every recipient. `--redact` masks
every address in all output. `undo` without `--run` restores the last run that moved mail and says
which run; non-ASCII Message-IDs are searched with `CHARSET UTF-8` or refused. A 404/410 on a one-click
unsubscribe counts as a failure.

## Gmail, labels and archive mode

Gmail has labels, not folders. `CleanYourMail/Newsletters` is a nested label. Archive mode removes the
`\Inbox` label with `X-GM-LABELS`; the message remains in All Mail. Undo finds it by `X-GM-MSGID` (or
Message-ID) and re-adds `\Inbox`.

On other providers, archive mode moves messages to the server's `\Archive` or `\All` folder. If the
server advertises neither, the CLI refuses rather than guessing.

## Server-side rules

```bash
python tools/mail.py rules --format gmail --out gmail-filters.xml
python tools/mail.py rules --format sieve --out cleanyourmail.sieve
```

Filters affect **new mail only**. They do not move existing messages. Gmail: create the labels first,
then import the XML in Settings → Filters → Import. Sieve: review the script and upload it through the
provider's interface. The exporter excludes protected, transactional, personal and spam senders.

## Tests

```bash
python -m unittest discover -s tests -v
```

The suite uses an in-process fake IMAP server; it does not need a real mailbox or network. It covers
classification, parsing, planning, store/journal, config, URL safety, Gmail archive/undo, no-MOVE and
no-UIDPLUS refusals, CLI flows and the skill document.

## Documentation

- [SKILL.md](skills/cleanyourmail/SKILL.md) — the agent procedure and safety rules.
- [PROMPT.md](PROMPT.md) / [PROMPT.es.md](PROMPT.es.md) — short prompts for agents without skills.
- [docs/SAFETY.md](docs/SAFETY.md) — protected mail, undo, deletion policy, prompt injection.
- [docs/PROVIDERS.md](docs/PROVIDERS.md) — Gmail, Microsoft, Yahoo, iCloud, Fastmail, Proton, custom.
- [docs/UNSUBSCRIBE.md](docs/UNSUBSCRIBE.md) — RFC 8058, mailto, manual links, SSRF guard.
- [docs/FOLDERS.md](docs/FOLDERS.md) — taxonomy, Gmail labels, archive mode, rules.
- [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) — auth, IMAP, folders, rate limits, undo.
- [docs/FAQ.md](docs/FAQ.md) - the questions people ask.
- [docs/BRAND-SPECTRUM.md](docs/BRAND-SPECTRUM.md) - primary identity; [docs/BRAND-FAMILY.md](docs/BRAND-FAMILY.md) and [docs/BRAND.md](docs/BRAND.md) - alternate colorways.
- [CONTRIBUTING.md](CONTRIBUTING.md) — development setup, tests and safety invariants.
- [Website](https://github.com/jparedesDS/cleanyourmail-web) — the static landing page.

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md) and [AGENTS.md](AGENTS.md). The suite must pass without a
real mailbox; use `tests/fakeimap.py`. Do not add permanent deletion, body reading, Google OAuth,
telemetry or a mailbox-wide EXPUNGE. Microsoft sign-in is limited to the device-code flow in
`tools/oauth_ms.py`; never add a client secret.

## ❤️ Support

If this project is useful to you, you can support my work on Ko-fi or Buy Me a Coffee ☕

<a href="https://ko-fi.com/jparedesds" target="_blank"><img src="https://storage.ko-fi.com/cdn/kofi2.png?v=6" alt="Support me on Ko-fi" width="222"/></a> <a href="https://buymeacoffee.com/jparedesds" target="_blank"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me A Coffee" width="200"/></a>

## License

MIT. See [LICENSE](LICENSE).

## Languages

[English](README.md) · [Español](README.es.md) · [Português (BR)](README.pt-BR.md) ·
[Français](README.fr.md) · [Deutsch](README.de.md) · [Italiano](README.it.md) ·
[日本語](README.ja.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) ·
[한국어](README.ko.md)

---

<div align="center">
  <sub>Built and maintained by <a href="https://jparedesds.com/">jparedesDS.com</a> · <a href="https://huggingface.co/jparedesDS">Hugging Face</a> · <a href="https://github.com/jparedesDS">GitHub</a></sub>
</div>
