# Provider validation

The automated suite uses an in-process fake IMAP server. It proves the logic, not that a real provider
accepts the commands. Before claiming a provider works, run this smoke test on a **dedicated test
account**. Never use a production mailbox for the first run.

## Safety

- Use a test account with harmless mail and a list you own or can discard.
- Do not paste passwords, OAuth tokens, real addresses, Message-IDs or screenshots of a real inbox into
  this file, an issue or a pull request.
- Start with `--limit 5`. Verify the journal and undo before sending any unsubscribe request.
- Unsubscribe is irreversible. Test it last, with `--limit 1`.

## Test sequence

```bash
python tools/mail.py doctor
python tools/mail.py scan --days 90
python tools/mail.py report --top 30 --redact --no-subjects
python tools/mail.py plan --mode folders
python tools/mail.py apply <plan.json> --yes --action move --limit 5
python tools/mail.py journal
python tools/mail.py undo --run <run> --yes
python tools/mail.py unsubscribe <plan.json> --yes --limit 1
python tools/mail.py rules --format sieve --out cleanyourmail.sieve
```

Expected result:

- `doctor` logs in, reports capabilities and finds Trash/Junk/Archive (or refuses clearly).
- `scan` and `report` change nothing and show metadata only.
- `plan` writes `plan.json`; protected and recent mail are excluded.
- `apply` moves at most five messages and prints the undo command.
- `journal` shows the run and its Message-IDs.
- `undo` restores the moved messages and verifies identity before restoring.
- `unsubscribe` sends one request or produces a manual link; spam is never selected.
- `rules` exports a reviewable file and does not upload it.

For Outlook, complete the Microsoft sign-in before the sequence:

```bash
python tools/mail.py init --email you@outlook.com --secret-file ~/.secrets/cleanyourmail.txt
python tools/mail.py connect outlook
```

For Outlook.com through Graph (2.0), use a throwaway
mailbox and follow this order. `init` writes `transport = "graph"` for the address:

1. `python tools/mail.py connect outlook`, then `doctor`: it shows the Graph scopes and whether
   `Mail.Send` is granted.
2. `scan` and `report`: headers only; protected and header-less mail is kept.
3. `plan`, then `apply <plan.json> --yes --action move --limit 5`. Keep `--limit 5`.
4. `journal`, then `undo --run <run> --yes`. Confirm the five messages are back in the inbox.
5. Only after undo works, run `unsubscribe <plan.json> --yes --limit 1`. Undo comes before
   unsubscribe because an unsubscribe cannot be reversed. To test a `mailto:` request, set
   `mailto = true` under `[unsubscribe]` and run `connect outlook` again first (`init` writes
   `mailto = false`, so `Mail.Send` is not requested by default).
6. Check that `rules --format sieve` is refused on the Graph account.

For Gmail, save the App Password locally before the sequence:

```bash
python tools/mail.py init --email you@gmail.com --secret-file ~/.secrets/cleanyourmail.txt
python tools/mail.py secret --provider gmail
```

## Record

Mark a provider as tested only after `undo` succeeds. Record the result here without personal data.

| Provider | Auth | Version | Date | Result | Notes |
|---|---|---|---|---|---|
| Gmail / Google Workspace | App Password | 1.2.0 | 2026-11-10 | pass | Folders and archive verified; undo restored both. One-click tested against a synthetic target; no real sender was unsubscribed. |
| Outlook.com / Microsoft 365 | Microsoft sign-in (`connect outlook`) | 1.2.0 | 2026-11-10 | partial | Implementation and offline tests pass. Real IMAP is blocked: Microsoft 365 may need tenant admin consent; for Outlook.com personal, sign-in succeeds but Microsoft's IMAP servers refuse the session (`User is authenticated but not connected`, measured 2026-11-29, reported since October 2026, no confirmed fix). 2.0 moves personal accounts to Microsoft Graph; that result is the pending "Outlook.com personal via Graph (2.0)" row below. |
| Yahoo | App Password | | | pending | |
| iCloud | App-specific password | | | pending | |
| Fastmail | App Password | | | pending | |
| Proton Bridge | Bridge password | | | pending | |
| Custom IMAP | Login / XOAUTH2 | | | pending | |
| Gmail regression (2.0) | App Password | 2.0.0 | 2026-11-30 | pass | See the 2.0 live results below. |
| Outlook.com personal via Graph (2.0) | Microsoft sign-in | 2.0.0 | 2026-11-30 | pass | See the 2.0 live results below. |
| Microsoft 365 work account (2.0) | Microsoft sign-in | | | pending | Record the consent behavior and whether the admin-consent message and link are clear. |
| Yahoo / iCloud (2.0), if available | App Password | | | pending | |
| Non-technical Spanish walkthrough (2.0) | Guided skill | | | pending | From a fresh profile, with someone who does not use a terminal. |
| Plugin install from GitHub (2.0) | `/plugin marketplace add` + `/plugin install cleanyourmail@cleanyourmail` | 2.0.0 | 2026-11-30 | pass | See the 2.0 live results below. |

`partial` for Outlook means the device-code flow, token refresh and IMAP XOAUTH2 code pass the offline
suite, but no real mailbox completed the sequence. The test tenant requires administrator consent; the
personal test accounts sign in, then Microsoft's IMAP servers refuse the session. Personal
accounts were re-tested through Microsoft Graph in 2.0 (pass, below); still to test: IMAP with an admin-consented Microsoft 365 mailbox.

### Outlook.com personal via Graph (2.0), live results (2026-11-30)

A dedicated personal Hotmail test account, the project's Microsoft app. Counts only; no addresses or
sender names are recorded.

- **Sign-in:** device code with the project app. The consent screen warns that the publisher is unverified
  (expected for personal accounts). Scopes granted: `email`, `Mail.ReadWrite`, `openid`, `profile`.
  `Mail.Send` was not requested because `mailto` is `false` by default.
- **doctor:** OK, after a fix this run found (commit 842c33b): the connection check used `GET /me`,
  which needs `User.Read` and returned 403; it now checks the inbox. Special folders were found by
  well-known name in a Spanish-localized mailbox (Correo no deseado, Archivo, Elementos eliminados).
- **scan:** 784 inbox messages, headers only, about 28 s.
- **Messages without headers:** 90 messages from 2018-2019 came with empty `internetMessageHeaders`.
  After commit 97e17fa, 17 are classified from Graph properties; 73 are Outlook calendar agenda
  notices with no sender address and stay protected (`no_headers`).
- **plan --senders 3:** 124 messages from 3 newsletter senders. Social and account senders stayed
  protected. 0 unsubscribe actions: those senders offer no one-click `List-Unsubscribe-Post`, and
  plain links are manual by design.
- **apply --limit 5:** 5 messages moved to `CleanYourMail/Boletines`; the owner verified it in Outlook
  on the web, and the read state was unchanged.
- **undo:** 5 restored, verified by `internetMessageId`; the owner verified it.
- **One-click unsubscribe on Graph:** the dry run listed 1 automatic one-click request; with
  `--group` it was sent and the sender answered 200 ("request accepted").
- **`mailto:` unsubscribe through Graph `sendMail`:** after `mailto = true` and `connect outlook`
  again, the consent screen added "send mail as you" and `doctor` showed `Mail.Send` granted. One
  `mailto:` request to a known mailing provider was sent with `--group`; the owner saw it in Sent
  Items. SMTP was not used.
- **Not yet validated:** a Microsoft 365 work account (consent behavior).

### Gmail regression (2.0), live results (2026-11-30)

The dedicated Gmail test account, App Password, folders mode with Spanish folder names.

- **doctor:** OK (UIDPLUS, MOVE, X-GM-EXT-1; special folders found).
- **scan:** 107 inbox messages, whole inbox (no `--days`).
- **plan --senders 3:** 56 messages from 3 newsletter groups (one sender uses two lists, so it
  appears twice); recent mail kept (`too_recent`), important mail kept.
- **apply --limit 5:** 5 messages labeled `CleanYourMail/Boletines` and removed from the inbox; the
  owner verified it in Gmail, unread state unchanged.
- **undo:** 5 restored, verified by Message-ID; the owner verified it.
- **One-click unsubscribe:** 1 request sent with `--group`; the sender answered 200.

### Plugin install from GitHub (2.0), live results (2026-11-30)

On an isolated, empty Claude Code configuration (`CLAUDE_CONFIG_DIR`):
`claude plugin marketplace add jparedesDS/cleanyourmail@release/2.0.0` cloned and validated the
marketplace; `claude plugin install cleanyourmail@cleanyourmail` installed it. The installed copy
has `skills/cleanyourmail/SKILL.md` and its references; `tools/mail.py --version` printed 2.0.0 and
`status` from another folder suggested `init --user-config`.

Use `pending`, `pass`, `fail` or `partial` in **Result**. A failure is useful: open an issue with the
redacted command and error, then add the regression test before changing the safety rules.
