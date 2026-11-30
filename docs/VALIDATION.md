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

For Outlook.com through Graph (2.0; it needs `PROJECT_CLIENT_ID`, see RELEASING.md), use a throwaway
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
| Gmail regression (2.0) | App Password | | | pending | Repeat the full sequence on 2.0; check the whole-inbox scan and that advertising moves after 3 days. |
| Outlook.com personal via Graph (2.0) | Microsoft sign-in | | | pending | Needs `PROJECT_CLIENT_ID` set in `tools/oauth_ms.py` first. |
| Microsoft 365 work account (2.0) | Microsoft sign-in | | | pending | Record the consent behavior and whether the admin-consent message and link are clear. |
| Yahoo / iCloud (2.0), if available | App Password | | | pending | |
| Non-technical Spanish walkthrough (2.0) | Guided skill | | | pending | From a fresh profile, with someone who does not use a terminal. |
| Plugin install from GitHub (2.0) | `/plugin marketplace add` + `/plugin install cleanyourmail@cleanyourmail` | | | pending | On a clean Claude Code; confirm the skill appears and `init --user-config` works. |

`partial` for Outlook means the device-code flow, token refresh and IMAP XOAUTH2 code pass the offline
suite, but no real mailbox completed the sequence. The test tenant requires administrator consent; the
personal test accounts sign in, then Microsoft's IMAP servers refuse the session. Re-test personal
accounts through Microsoft Graph in 2.0, and IMAP with an admin-consented Microsoft 365 mailbox.

Use `pending`, `pass`, `fail` or `partial` in **Result**. A failure is useful: open an issue with the
redacted command and error, then add the regression test before changing the safety rules.
