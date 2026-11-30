# Unsubscribe

Unsubscribing cannot be undone. The sender has already received the request; the person can only
subscribe again on the sender's website. Say so every time, in the person's language: "esto no se
puede deshacer / this cannot be undone".

## When

- Only after the moves of that batch are confirmed (the person opened the folder and it looked
  right, then you ran `scan`). `status` says `unsubscribe` at that point.
- Offered once per batch, for the senders in the current plan. One request per subscription.
- Never for spam: spam goes to Junk and its unsubscribe link is never used. The plan has no
  unsubscribe action for spam.
- Never for a sender the person protected, or listed in `policy.never_unsubscribe_domains`.

## Steps

1. Show the requests without sending anything (exit code 3 is normal here):

   ```bash
   python <mail.py> unsubscribe
   ```

2. List the senders in plain words, say it cannot be undone, and ask: all / some / none.
3. All: `python <mail.py> unsubscribe --yes`.
   Some (or to leave out a sender you spotted under SKILL.md rule 10):
   `python <mail.py> unsubscribe --yes --group <key> --group <key>`, one `--group` per sender to
   send, in one command. Group keys are the `Key` column of `plan` and the `group` field of
   `python <mail.py> unsubscribe --json`. The others are not sent.
   None: `python <mail.py> unsubscribe --skip` (sends nothing; `status` moves on; `plan` does not offer
   those senders again for 30 days).
4. Report each result in plain words (below). Then run `status` again.

`unsubscribe.max_requests` (25) and `unsubscribe.delay_seconds` (2) cap each run.

A sender that was sent, declined, refused (`skipped`), `failed` or given as a `manual` link is not
offered by `plan` again for 30 days. If you change the unsubscribe settings, refused senders are
offered again after 30 days, or, before the next `plan`, send them now with
`python <mail.py> unsubscribe --yes --group <key>` (every safety check runs again; a new plan no
longer holds them).

## What can happen

| Result | What it means | What to tell the person |
|---|---|---|
| `sent` (one-click) | A standard web request asked the sender to stop. | "Request sent. Some senders take a few days." |
| `sent` (mailto) | A short automatic email asked the sender to stop. | "Request sent by email from your account." |
| `manual` | The tool will not open this link itself (redirect, no one-click, unknown address). | "Open this link yourself, check it is the sender's site, and confirm there." |
| `failed` | The request was not accepted (gone, rate limited, network). | "That sender's link did not work. Use their preferences page. Their new mail still arrives in the inbox; rules for new mail can file it." |
| `skipped` | The target was unsafe (private address, wrong scheme) or already requested in the last 30 days. | "I did not contact that address because it is not safe / already done." |

Manual links: show them to the person; never open, fetch or paste them into a command yourself. They
can carry a unique token and confirm the address is live.

## Outlook.com / Hotmail (Graph)

On an account with `transport = "graph"`, email-based (mailto) unsubscribe is off by default because
it needs permission to send mail. Those senders appear as `manual`. To opt in, only if the person
agrees: set `mailto = true` under `[unsubscribe]` in the config, then run
`python <mail.py> connect outlook` again so they approve the extra permission. SMTP is never used on
Graph.

On Microsoft 365 over IMAP, the organization may block sending (SMTP AUTH); mailto requests then
fail and become a manual step.

## Checking later

```bash
python <mail.py> scan --days 30
python <mail.py> unsubs --check
```

Run this after about 7 days (`unsubscribe.verify_days`). "No new mail since the request" is evidence,
not proof. If mail continues, it arrives in the inbox: the rules for new mail (step 7) can file it,
or it moves in a later batch. Do not send repeated requests.

## Rules for new mail

Only after the person says yes to rules (step 7). They cover every sender moved in this session and not
undone. Say where the file is.

- Gmail: `python <mail.py> rules --from-journal --format gmail --out gmail-filters.xml`; the person
  imports the file in Gmail settings (Filters).
- Fastmail and other Sieve servers: `python <mail.py> rules --from-journal --format sieve --out
  cleanyourmail.sieve`.
- Outlook (Graph): do not run `rules` (`rules --format sieve` is refused there). Use step 6 of
  [the Outlook guide](manual/outlook.md): one rule per CleanYourMail folder, listing every sender
  moved there this session (from `journal` and your plan tables), one message per folder. Say: never
  choose a rule action that deletes.
- Yahoo, iCloud and others: the rules step of [Yahoo](manual/yahoo.md), [iCloud](manual/icloud.md) or
  [any other provider](manual/generic.md).
