# Providers

CleanYourMail speaks IMAP for reading and SMTP for `mailto:` unsubscribe. Personal Outlook.com
accounts use Microsoft Graph instead (see below). It uses the provider's
special-use folders for Junk and Archive; if a folder is missing and cannot be resolved by a known
name, it refuses rather than guessing. It resolves the Trash only to report it in `doctor` and never
moves mail there.

The `init` command fills the common host/port presets from the email domain. You can always override
them in `[account]`.

## Settings at a glance

| Provider | IMAP | SMTP | Auth | Notes |
|---|---|---|---|---|
| Gmail / Google Workspace | `imap.gmail.com:993` TLS | `smtp.gmail.com:587` STARTTLS | App Password | 2FA required; IMAP must be enabled. Labels, All Mail, Junk. |
| Outlook.com | Microsoft Graph (`transport = "graph"`), no IMAP host | `Mail.Send` via Graph | OAuth2 (`oauth = "microsoft"`) | `connect outlook`; works in 2.0 (validated 2026-11-30 on a personal account). |
| Microsoft 365 (work/school) | `outlook.office365.com:993` TLS | `smtp.office365.com:587` STARTTLS | OAuth2 (`xoauth2`) | `connect outlook`; admin must consent and allow IMAP. |
| Yahoo | `imap.mail.yahoo.com:993` TLS | `smtp.mail.yahoo.com:465` TLS | App Password | Generate in Account Security. |
| iCloud | `imap.mail.me.com:993` TLS | `smtp.mail.me.com:587` STARTTLS | App-specific password | Apple 2FA required. |
| Fastmail | `imap.fastmail.com:993` TLS | `smtp.fastmail.com:465` TLS | App Password | Scope the password to IMAP/SMTP. Sieve export. |
| Proton | `127.0.0.1:1143` STARTTLS | `127.0.0.1:1025` STARTTLS | Bridge password | Bridge must run; plan must allow IMAP. |
| Custom | your host:port | your host:port | login or XOAUTH2 | Set SSL/STARTTLS explicitly. |

## Gmail / Google Workspace

1. Enable 2-Step Verification on the Google account.
2. Create an **App Password** (Google Account → Security → App passwords). Use it as
   `CYM_PASSWORD`, not the normal password.
3. Enable IMAP in Gmail settings (Settings → See all settings → Forwarding and POP/IMAP).
4. Run `doctor`. You should see `X-GM-EXT-1`, `MOVE` and `UIDPLUS` in the capabilities.

What is different:

- **Folders are labels.** `CleanYourMail/Newsletters` is a nested label. Creating it does not move
  anything.
- **Archive is a label removal.** The message stays in All Mail. The tool removes `\Inbox` with
  `X-GM-LABELS` and records `X-GM-MSGID` for undo.
- **Junk/Spam** is a special-use folder. The planner sends spam there; spam already in Junk stays
  there. CleanYourMail never uses the Trash. Providers empty Junk on their own schedule, so undo for
  spam works only until then.
- **Gmail filters** can be exported as XML. Create the labels first, then import the XML in Settings →
  Filters → Import. Filters affect new mail only.
- **Rate limits** exist. Keep the first runs small; Gmail may throttle IMAP after a large batch.

Google Workspace administrators can disable IMAP or app passwords. If `doctor` fails with
authentication or "IMAP disabled", stop; do not try to bypass the administrator.

## Outlook.com / Microsoft 365

**Outlook.com, Hotmail, Live and MSN (personal) use Microsoft Graph.** `init` writes
`transport = "graph"` and `oauth = "microsoft"` for these domains, including regional ones.
`init --transport graph` opts a work/school account in; a config without `transport` means IMAP.
This works in CleanYourMail 2.0 with the project's Microsoft app (validated on a personal account on
2026-11-30; the consent screen warns that the publisher is unverified, which is expected). Microsoft 365
work/school accounts may work if your organization allows it; that is not validated yet. See [MICROSOFT-OAUTH.md](MICROSOFT-OAUTH.md) for the scopes and
[SAFETY.md](SAFETY.md) for what Graph may and may not do.

```toml
[account]
email = "you@outlook.com"
transport = "graph"
oauth = "microsoft"
```

Graph differences:

- Special folders are found by Graph's well-known names only (`inbox`, `junkemail`, `archive`,
  `deleteditems`, `sentitems`); localized display names are fine. If one is missing, the CLI
  refuses. Trash (Deleted Items) is only reported, never used.
- `mailto:` unsubscribe is opt-in on Graph: `init` writes `mailto = false`, so the sign-in does not
  ask for `Mail.Send`. To opt in, set `mailto = true` under `[unsubscribe]` and run
  `python tools/mail.py connect outlook` again. It is then sent through Graph `sendMail`, and only
  when `Mail.Send` was granted; otherwise it is a manual step. SMTP is never used with Graph.
- `rules --format sieve` is refused on a Graph account (an Outlook rules guide comes later). Gmail
  XML is unaffected.

The IMAP settings below apply to `transport = "imap"` (work/school accounts by default).

Microsoft has retired basic authentication for IMAP/POP/SMTP. Use the built-in Microsoft sign-in:

```bash
python tools/mail.py init --email you@outlook.com --secret-file ~/.secrets/cleanyourmail.txt
python tools/mail.py connect outlook
python tools/mail.py doctor
```

`init` writes:

```toml
[account]
email = "you@outlook.com"
imap_host = "outlook.office365.com"
imap_port = 993
imap_ssl = true
imap_starttls = false
auth = "xoauth2"
oauth = "microsoft"
# oauth_client_id = "..."   # or set CYM_MS_CLIENT_ID
```

For a work/school Microsoft 365 account with a custom domain, pass the host and auth explicitly:

```bash
python tools/mail.py init --email you@company.com --host outlook.office365.com --auth xoauth2
```

`connect` prints a Microsoft URL and a short code. The person approves it in the browser; the CLI
stores only a refresh token in `~/.secrets/cleanyourmail-oauth.json` (override with `CYM_OAUTH_STORE`)
and refreshes the access token when a command runs. The project's public client ID is not
published yet; until it ships, end users cannot complete the Outlook sign-in. A self-hoster
sets `oauth_client_id` or `CYM_MS_CLIENT_ID`. See [MICROSOFT-OAUTH.md](MICROSOFT-OAUTH.md) only if you
are the maintainer or a self-hoster.

- A work/school tenant may require administrator consent, conditional access, MFA, or block IMAP
  entirely. If `doctor` fails, stop and ask the administrator; do not attempt a bypass.
- **Outlook.com/Hotmail/Live personal:** sign-in works, then Microsoft's IMAP servers refuse the
  session with `User is authenticated but not connected` (measured 2026-11-29; reported since October
  2026; Microsoft-side, no confirmed IMAP fix). Publisher verification does not apply to personal
  accounts. CleanYourMail 2.0 moves them to Microsoft Graph (above). Microsoft 365 work/school
  accounts may need administrator consent; see [MICROSOFT-OAUTH.md](MICROSOFT-OAUTH.md).
- SMTP AUTH is often disabled for Microsoft 365 tenants. A `mailto:` unsubscribe may fail; use the
  sender's manual preference page instead.
- One-click HTTPS unsubscribe still works because it does not use SMTP.

Do not put a client secret or a token in this repository. The CLI does not accept or store a client
secret; the refresh token stays on the person's machine.

## Yahoo

1. Enable 2-Step Verification.
2. Generate an app password in Account Security.
3. Use it as `CYM_PASSWORD`.

Yahoo's IMAP special-use folders are usually `Trash`, `Junk`/`Spam`, and `Archive`. The CLI resolves
known names if the flags are missing.

## iCloud

1. Enable two-factor authentication.
2. Create an **app-specific password** at appleid.apple.com.
3. Use it as `CYM_PASSWORD`.

iCloud IMAP uses `imap.mail.me.com:993` TLS; SMTP uses `smtp.mail.me.com:587` STARTTLS. The special
folders are usually `Deleted Messages`, `Junk`, and `Archive`; the CLI resolves those names.

## Fastmail

1. Create an app password with IMAP/SMTP access.
2. Use it as `CYM_PASSWORD`.
3. Optional: export Sieve and upload it in Fastmail's filter settings.

Fastmail supports Sieve natively. The exporter writes `require ["fileinto"];` and `fileinto` rules;
review before uploading.

## Proton Mail Bridge

Proton does not expose IMAP directly. Run **Proton Mail Bridge** on the same computer:

1. Install Bridge and log in.
2. Enable the account in Bridge and note the IMAP/SMTP host, ports and Bridge password.
3. Use the Bridge password, not the Proton login password.
4. Default local settings are usually:
   - IMAP `127.0.0.1:1143`, STARTTLS
   - SMTP `127.0.0.1:1025`, STARTTLS

```toml
[account]
email = "you@proton.me"
imap_host = "127.0.0.1"
imap_port = 1143
imap_ssl = false
imap_starttls = true
smtp_host = "127.0.0.1"
smtp_port = 1025
smtp_ssl = false
smtp_starttls = true
auth = "login"
password_env = "CYM_PASSWORD"
```

Bridge must be running for every command. If the Bridge certificate is self-signed, the Python SSL
context may reject it; use the certificate instructions from Proton Bridge, or a Bridge version that
installs a trusted local certificate. Do not disable certificate verification globally.

## Custom IMAP

```toml
[account]
email = "you@example.com"
imap_host = "mail.example.com"
imap_port = 993
imap_ssl = true          # implicit TLS, usually 993
imap_starttls = false    # STARTTLS on a plain connection, usually 143
auth = "login"
password_env = "CYM_PASSWORD"

smtp_host = "mail.example.com"
smtp_port = 587
smtp_ssl = false
smtp_starttls = true
```

Rules:

- `imap_ssl = true` uses implicit TLS (`IMAP4_SSL`).
- `imap_ssl = false` + `imap_starttls = true` upgrades a plain connection with STARTTLS before login.
- `imap_ssl = false` + `imap_starttls = false` sends the password in clear text. Use only for a local
  Bridge or a trusted LAN; never over the internet.
- The CLI refuses to set both `imap_ssl` and `imap_starttls`.
- SMTP has the same `smtp_ssl` / `smtp_starttls` pair.
- Special folders: the CLI uses `\Junk`, `\Archive` and `\All`; if the server does not
  advertise them, it tries common names (`Junk`, `Spam`, `Bulk Mail`, `Junk Email`, `Archive`,
  `Archives`, `All Mail`). If none match, it refuses. `doctor` also reports the `\Trash` folder;
  mail is never moved there.

## OAuth2 in more detail

The CLI supports the IMAP `XOAUTH2` SASL mechanism. It builds:

```text
user=<email>\x01auth=Bearer <token>\x01\x01
```

and sends it with `AUTHENTICATE XOAUTH2`. The token must have IMAP scope. For Microsoft, the usual
scope is `https://outlook.office.com/IMAP.AccessAsUser.All` (and SMTP scope if you use mailto). Token
acquisition is intentionally out of scope: it requires a client registration, a redirect URI and a
secret store. Use your organization's tooling or a trusted local OAuth helper, then pass the access
token through `CYM_PASSWORD`.

Do not commit tokens. Do not paste them into chat. If a token is exposed, revoke it at the provider.

## Provider behavior that surprises people

- **Gmail archive is not a folder move.** It removes the Inbox label. The message is still in All
  Mail and in any other labels.
- **Gmail "Trash" is a label.** This tool never moves mail there and never empties it.
- **Outlook "Deleted Items"** is the Trash folder. The CLI only reports it; it never moves mail
  there.
- **Some servers do not support MOVE.** The CLI falls back to COPY + `\Deleted` + `UID EXPUNGE` when
  UIDPLUS is available. If the server has neither UIDPLUS nor MOVE, it refuses to move rather than run
  a mailbox-wide expunge.
- **Some servers rate-limit.** A large scan or a burst of unsubscribes can trigger a temporary block.
  Use smaller `--days`, `--limit` and `delay_seconds`.
- **Some providers rewrite Message-IDs** or do not preserve them across folders. The journal keeps
  both COPYUID and Message-ID; undo verifies what it can. If a provider rewrites both, undo may report
  a message it cannot find; restore manually from the journal.
