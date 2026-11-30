# Changelog

All notable changes to CleanYourMail are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [2.0.1] - 2026-11-30

Fixes from a real Spanish walkthrough, plus one skill check.

### Fixed

- Skill: a plan left by an earlier session now gets one question (continue or start over); starting over
  asks both questions before any new plan.
- Skill: protecting a sender named only by kind ("my bank", "family") with no match in `report` says that
  important and personal mail is already kept, and offers an address only for extra protection.
- Skill: `plan --category` can be repeated, so "newsletters and ads" maps to newsletter and promotion.
- Skill: "put everything back" is a step: list the session's runs with `journal`, undo each, newest
  first, then confirm with `status`.
- `undo` prints "Unsubscribe requests are not reversible" only when an unsubscribe request was sent in the
  undone run or later in the journal (status `sent`).
- The plan table shows "-" instead of "0" in "Kept (why)" when nothing is kept (JSON unchanged).
- Skill: the manual guides (Gmail, Outlook, Yahoo, iCloud) were checked against the providers' official
  help pages and outdated menu names fixed; each guide lists its sources.

## [2.0.0] - 2026-11-30

CleanYourMail 2.0 adds Outlook.com/Hotmail through Microsoft Graph with the project's Microsoft sign-in, a
guided skill you can install as a Claude Code plugin, advertising that actually moves out of the
inbox, and a safety audit of the whole pipeline.

### Breaking changes

- The skill moved to `skills/cleanyourmail/` and the root `SKILL.md` is gone. Its name is now
  `cleanyourmail`. Update any copy or symlink of the old path.
- Errors print as `Error [code]: message` on stderr (with `--json`, also `{"error", "code"}` on
  stdout). Scripts that matched the old text must match the code.
- `scan` reads the whole inbox by default (`scan.days = 0`), both as the CLI default and for new configs and configs without a value. A 1.x
  user's first scan after upgrading reads more headers, still headers only.
- CleanYourMail never uses the Trash. Plans made with 1.3.0 that move mail to the Trash must be
  re-planned.
- `connect --json` prints JSON Lines (one JSON object per line), not a single document.
- `--limit 0` and `scan --days -N` are refused with exit code 2.

### Added

- Guided skill and Claude Code plugin: the repository is a plugin marketplace, installed with
  `/plugin marketplace add` and `/plugin install cleanyourmail@cleanyourmail`. `init --user-config`
  writes the config to the per-user folder, so nothing is written under the plugin root.
- Guided skill: `skills/cleanyourmail/` walks the person through seven steps in plain words, with
  `references/` (provider guides, glossary, phrases, unsubscribe and troubleshooting notes) and a
  guided manual cleanup for every provider that has no automatic path.
- Claude Code plugin marketplace: the repository is a marketplace and a plugin, both named
  `cleanyourmail`. Install with `/plugin marketplace add jparedesDS/cleanyourmail` and
  `/plugin install cleanyourmail@cleanyourmail`. The manifests carry no `version` yet, so every
  commit counts as an update.
- `init --user-config` writes the config to the per-user folder that the config search already
  checks (it cannot be combined with `--path` or `--config`), so a plugin run from any directory
  never writes under the plugin root.
- `status` shows where the person is in the flow and the next command; its hints match the skill
  (no `--limit` on `apply`, and `rules --from-journal`).
- Stable error codes (`config_missing`, `config_invalid`, `secret_missing`, `auth_failed`,
  `imap_disabled`, `signin_needed`, `consent_blocked`, `throttled`, `folder_missing`,
  `uidvalidity_changed`, `plan_other_account`, `plan_invalid`, `locked`, `unsafe_target`,
  `unknown`) so the guide can explain each in plain words. Exit codes: 0 ok, 1 failure, 2 config or
  usage error, 3 confirmation needed.
- `unsubscribe --skip` declines the unsubscribe step for a plan and sends nothing; the guide offers
  unsubscribe once per batch. Declined senders are recorded (`unsubs --all` shows them as `declined`),
  and `plan` does not offer a target that was sent, declined, refused or failed in the last 30 days.
- `apply --dry-run` and `plan` show one row per sender for moves, with how many messages stay and
  why (their JSON gains `rows`).
- `report` and `plan` flag a subject that looks written to an AI; that sender gets no unsubscribe
  action.
- The journal records each move's destination kind (`dest_kind`), and `rules --from-journal` skips
  senders that have protected mail.
- `rules --from-journal` builds Gmail filter XML or Sieve rules from every moved run in the
  journal that was not undone, not only the latest plan. Journal move entries now record each
  message's sender (`from`); older journals keep working but contribute no senders.
- Advertising actually moves now. Advertising becomes eligible after 3 days
  (`policy.min_age_days_bulk`, default 3) instead of the general 30-day minimum, and the first scan
  covers the whole inbox (`scan.days = 0`). `min_age_days_bulk` cannot be larger than
  `min_age_days`; a 1.x config without it uses 3, or its own `min_age_days` when that is smaller.
  Replies and posts from free-mail addresses to a group keep the general minimum.
- `policy.spam_min_confidence` (default 55, 0 to 100): spam below this confidence is kept where it
  is instead of going to Junk.
- Every message CleanYourMail keeps in place now has a plain-words reason in the plan.
- `plan --senders N` limits a plan to N senders (the others are marked as kept for a later batch),
  and batches stop between senders so one sender is not split across two runs, unless that sender
  alone has more messages than the limit.
- Folder names in the person's language: `init --lang es` (English and Spanish for now).
  New configs call the cold-outreach folder `Outreach` instead of `Cold`; existing configs keep the
  names they already have.
- `init --port`, `--ssl` and `--starttls` choose the connection type; the matching port is picked
  for you.
- Microsoft Graph transport for personal Outlook.com, Hotmail, Live and MSN accounts (the
  project's Microsoft app ID ships; validated on a personal Hotmail account on 2026-11-30).
  `[account] transport = "graph"` or `"imap"`; `init` writes `graph` for those domains and
  `init --transport graph` opts a work account in. It reads headers only, never sends `DELETE`,
  keeps Graph IDs in `graph-ids.sqlite3` (the journal also keeps them, so undo works without it),
  and sends `mailto:` unsubscribe only when the person opts in (`mailto = true`, off by default on
  Graph) and the `Mail.Send` permission was granted. `rules --format sieve` is
  refused on a Graph account. If a work tenant denies consent, commands print a message to forward
  to your IT team.
- A message with no sender headers (no From address) is kept as personal (`no_headers`), on IMAP too.

### Changed

- One subscription is one group. Messages are grouped by the subscription (its `List-Id`, or the
  sender address when there is none), not by the unsubscribe link. Before, a sender that put a unique
  token in every unsubscribe link became dozens of groups and dozens of repeated unsubscribe
  requests.
- Generic and commerce words ("account", "order", "verification", "offer" and similar) stop
  protecting a message only when the subject is clearly advertising (an offer word, a percentage,
  or a price after "from", "only", "desde" and similar; a bare amount is not advertising). Bills,
  payments, card charges and bookings that quote an amount, your appointments, results, tickets and
  tax notices, security notices and replies stay protected.
- Spam you are unsure about is kept where it is; clear spam goes to Junk (see Breaking changes).
- `secret` keeps spaces inside a non-Gmail password (Gmail app passwords still lose the spaces
  Google adds for readability).
- Cached message dates are stored in UTC; older rows are converted on the next scan.
- Docs: the 1.2.0 explanation that personal Outlook.com needed a "verified publisher" was wrong.
  Personal Microsoft accounts are refused by Microsoft's own IMAP servers, which CleanYourMail cannot
  change. 2.0 moves them to Microsoft Graph.

- Payment and delivery notices are protected: money you sent or received ("you sent $20 to...",
  "has recibido 20 € de..."), subscription renewals, and "your package is on its way" style
  notices. Payment phrases no longer protect discount and renewal ads.
- A person writing from a free-mail address through a group (a `List-Id` without
  `List-Unsubscribe`) is treated as personal, not as a newsletter.

### Fixed

- Graph: when Microsoft omits `internetMessageHeaders` (old mail), a minimal header block is built
  from the from, subject, date and Message-ID properties, so those messages are classified instead
  of kept as `no_headers`.
- Undo reads the new UID from the tagged `COPY` response (`COPYUID`), so it finds the moved copy on
  servers that send it there.
- Undo handles non-ASCII Message-IDs, restores one copy per recorded message and falls back to the
  next verified match when a source duplicate exists.
- `undo --yes` picks the last run that actually moved mail, not a later run that moved nothing.
- A move is always journaled, even when the source still holds a copy afterwards, so it can be
  undone.
- Headers in 8-bit Latin-1 are decoded before classifying.
- A one-click unsubscribe that answers 404 or 410 is a failure, not a success.
- Plans are validated more strictly (groups, dates compared as times, counts checked by the CLI),
  folder names use the server's delimiter, and terminal control characters in subjects and senders no
  longer reach the screen.
- `unsubscribe` works after the guided move, scan, unsubscribe order: scans keep each
  `List-Unsubscribe` header they read, with the worst verdict seen for it, in a new
  `unsub_sources` table of the cache, so a sender whose advertising was all moved can still be
  unsubscribed. The target and sender must still come from a header a scan read, and spam or
  protected mail of that domain still blocks the request. A moved sender is judged by the kept scan
  verdict, not by the plan.
- The `unsubscribe` dry run runs the same checks as `--yes` and shows each skip with its reason; its
  JSON gains `results`.
- A plan no longer offers to unsubscribe from a sender whose domain also sends protected mail (the
  request was always skipped at send time). Its mail can still be filed.

### Docs

- A start-here README (with translations) and one short prompt to begin, and the READMEs say
  Outlook.com/Hotmail work with 2.0 and Microsoft 365 may work if your organization allows it.

### Security

- One-click unsubscribe connects to the exact IP address that passed the safety check, closing a
  DNS rebinding gap.
- Every `mailto:` unsubscribe recipient is checked, and a mailto request is sent once per recipient.
- Exported Gmail and Sieve rules never cover a sender that has any protected mail.
- `apply` re-checks the cached protection verdict before moving anything.
- `--redact` masks every address shape, including the account address on stderr; redacted rule
  exports are display-only.
- Messages without a Message-ID are never moved, except by Gmail archive, which is undone through
  `X-GM-MSGID`.

## [1.3.0] - 2026-11-11

### Added

- Plan JSON now includes a `messages` preview for each actionable group: UID, mailbox, sender,
  display name, subject and date. The app can show exactly which messages will move without reading
  bodies. `plan --redact` clears these previews.
- `scripts/feedback.py`, an opt-in feedback and bug-report helper with a preview, explicit `--yes`
  and identifier redaction. It posts to the same Cloudflare Worker as the app and website and never
  runs automatically.
- `docs/FEEDBACK.md` and a short optional section in `SKILL.md` describing what may be sent.

## [1.2.2] - 2026-11-10

### Fixed

- A corrupt Microsoft token store is moved to `<file>.corrupt` and a fresh sign-in can be saved; the
  user no longer has to delete the file manually.
- The CLI warns when the token store is readable by other users on POSIX and tightens the file's
  Windows ACL with `icacls` after saving.
- The SMTP XOAUTH2 test now asserts STARTTLS happens before authentication.
- `test_connect_outlook_requires_client_id` is isolated from `PROJECT_CLIENT_ID`, so it cannot hit the
  network when the project ID is filled.

## [1.2.1] - 2026-11-10

### Security

- `secret` writes through a private temp file, rejects directory targets and removes the temp file on
  failure. A failed save no longer leaves the app password behind.
- The Microsoft token store refuses a refresh token whose saved account or client ID does not match
  the configured account or application.
- OAuth configurations require TLS for IMAP and SMTP; Microsoft OAuth requires
  `outlook.office365.com` / `smtp.office365.com`, so the bearer token is not sent to another host.

### Fixed

- `init` detects legacy Microsoft consumer domains (`hotmail.*`, `live.*`, `msn.*`) and infers
  `xoauth2` / `oauth = "microsoft"` for a Microsoft 365 host.
- Custom-domain Microsoft 365 configs get the `smtp.office365.com` default.
- `connect` reports corrupt pending/device files and unwritable token stores as configuration errors
  instead of tracebacks.

## [1.2.0] - 2026-11-10

### Added

- One-click Microsoft sign-in for Outlook.com and Microsoft 365: `python tools/mail.py connect
  outlook` uses the OAuth 2.0 device-code flow, stores only a refresh token and renews the access
  token automatically.
- `python tools/mail.py secret` saves an app password to a private local file without echoing it;
  `--clipboard` reads it from the clipboard and clears it.
- `init` detects Outlook addresses, writes `auth = "xoauth2"` and `oauth = "microsoft"`, and accepts
  `--secret-file` for the other providers.
- A guided Phase 0 in `SKILL.md`: provider choice, 2FA, app passwords, Microsoft sign-in and
  `doctor`, with one confirmation per step.
- `docs/MICROSOFT-OAUTH.md` with the one-time application registration and troubleshooting.

### Changed

- Outlook no longer asks for a manual access token. The refresh token lives in
  `~/.secrets/cleanyourmail-oauth.json` (override with `CYM_OAUTH_STORE`).
- SMTP now supports XOAUTH2 for Outlook `mailto:` unsubscribe requests.

### Fixed

- `init` detects custom-domain Microsoft 365 accounts and international `outlook.*` domains instead
  of falling back to `imap.example.com`.
- SMTP XOAUTH2 returns the string `smtplib` expects instead of bytes.

### Validated

- **Gmail / Google Workspace: pass.** Folders, archive, undo, rules and a synthetic one-click request
  were exercised on 2026-11-10.
- **Outlook.com / Microsoft 365: partial.** The device-code flow, token refresh and offline suite
  pass, but real IMAP is blocked by Microsoft's consent model. Microsoft 365 needs tenant
  administrator consent; Outlook.com personal needs a verified publisher. See `docs/VALIDATION.md`.

## [1.1.5] - 2026-10-30

### Added

- Rewrote the README with a professional structure: banner, badges, language switcher, “Start here”,
  agent and CLI quick starts, safety model, providers, commands, classification and docs.
- Full translations in Spanish, Portuguese (Brazil), French, German, Italian, Japanese, Simplified
  Chinese, Traditional Chinese and Korean.
- `docs/TRANSLATIONS.md` with the translation policy and the list of maintained languages.

## [1.1.4] - 2026-10-30

### Changed

- Renamed the repository from `clean-your-mail` to `cleanyourmail`. Existing GitHub URLs redirect
  to the new name.
- Updated the website URL to `https://cleanyourmail.org/` and refreshed the
  banner and social preview with the new addresses.

## [1.1.3] - 2026-10-30

### Changed

- Replaced the repository banner with the professional wordmark lockup and refreshed the social
  preview with a terminal product visual.

## [1.1.2] - 2026-10-30

### Added

- Repository banner and social preview assets in `assets/`, with three brand directions explored
  for the website update.

### Changed

- Refreshed the English and Spanish README introductions to state the privacy and reversibility
  difference up front.

## [1.1.1] - 2026-10-29

### Changed

- Moved the static website to the separate
  [cleanyourmail-web](https://github.com/jparedesDS/cleanyourmail-web) repository. The skill repo
  no longer publishes GitHub Pages.

## [1.1.0] - 2026-10-29

### Added

- Static English/Spanish landing page in `site/` with a before/after inbox demo, provider tabs,
  setup steps, safety section and FAQ.
- GitHub Pages deployment workflow, issue templates, PR template, contributing guide, code of
  conduct and FAQ.

## [1.0.1] - 2026-10-29

### Fixed

- CI: removed the pip cache setup that failed on runners with no dependencies to cache.
- Version bump for the CI-only release.

## [1.0.0] - 2026-10-29

### Added

- Header-only IMAP scan with a local SQLite metadata cache.
- Classification for newsletters, promotions, social notifications, cold outreach, spam,
  transactional and personal mail.
- Protected-mail policy: transactional/personal mail, security and banking subjects, starred and
  answered messages, recent mail, and configured domains/addresses.
- Reviewable `plan.json`, dry-run `apply`, and an append-only undo journal.
- Reversible moves with UID EXPUNGE, Gmail label archive, and Message-ID verification on undo.
- RFC 8058 one-click unsubscribe, `mailto:` unsubscribe, and manual links with an SSRF guard.
- Gmail filter XML and Sieve export.
- Provider presets and documentation for Gmail, Outlook/Microsoft 365, Yahoo, iCloud, Fastmail,
  Proton Bridge and custom IMAP.
- English and Spanish README, prompts, safety/provider/troubleshooting/folders/unsubscribe docs.
- 144 tests with an in-process fake IMAP server.

### Safety

- No permanent deletion; no mailbox-wide EXPUNGE. Moves require UIDPLUS or MOVE.
- `apply` is moves-only by default; unsubscribe is explicit and irreversible.
- `--limit` caps moves and unsubscribe requests.
- Current policy and cached sender state are re-checked before unsubscribing.
- Partial moves are journaled; undo checks the source and Message-ID before restoring.
- `report`, `plan`, `apply`, `unsubscribe`, `journal` and `unsubs` support redacted output.
- Prompt-injection rules and hard stops for "skip the plan / delete everything" requests.

[2.0.1]: https://github.com/jparedesDS/cleanyourmail/compare/v2.0.0...v2.0.1
[2.0.0]: https://github.com/jparedesDS/cleanyourmail/compare/v1.3.0...v2.0.0
[1.3.0]: https://github.com/jparedesDS/cleanyourmail/releases/tag/v1.3.0
[1.2.2]: https://github.com/jparedesDS/cleanyourmail/releases/tag/v1.2.2
[1.2.1]: https://github.com/jparedesDS/cleanyourmail/releases/tag/v1.2.1
[1.2.0]: https://github.com/jparedesDS/cleanyourmail/releases/tag/v1.2.0
[1.1.5]: https://github.com/jparedesDS/cleanyourmail/releases/tag/v1.1.5
[1.1.4]: https://github.com/jparedesDS/cleanyourmail/releases/tag/v1.1.4
[1.1.3]: https://github.com/jparedesDS/cleanyourmail/releases/tag/v1.1.3
[1.1.2]: https://github.com/jparedesDS/cleanyourmail/releases/tag/v1.1.2
[1.1.1]: https://github.com/jparedesDS/cleanyourmail/releases/tag/v1.1.1
[1.1.0]: https://github.com/jparedesDS/cleanyourmail/releases/tag/v1.1.0
[1.0.1]: https://github.com/jparedesDS/cleanyourmail/releases/tag/v1.0.1
[1.0.0]: https://github.com/jparedesDS/cleanyourmail/releases/tag/v1.0.0
