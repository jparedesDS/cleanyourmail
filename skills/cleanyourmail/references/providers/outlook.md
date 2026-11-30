# Outlook.com, Hotmail, Live (personal Microsoft account)

## 1. Tier and time

One extra step. About 15 minutes. Microsoft sign-in with a code; no app password.

## 2. What you need

- The Outlook.com, Hotmail, Live or MSN address. The person types the Microsoft password only on
  Microsoft's own page, never in the chat.
- A Microsoft application ID. The project's own ID is not shipped yet. Until CleanYourMail 2.0 is
  released, `connect outlook` works only with a self-hosted application ID (the steps are in
  `docs/MICROSOFT-OAUTH.md`, section "One-time application registration"). Never send the person to
  register an app. If this copy has no ID, stop and offer the manual guide
  ([Outlook guide](../manual/outlook.md)).

## 3. Click by click

1. Run the commands in step 4. `connect outlook` prints a Microsoft link and a short code.
2. Show the person the link and the code. They open the link, type the code and sign in.
3. They press Accept on the permission screen (read and organize mail: `Mail.ReadWrite`).
4. They say "done". You finish the sign-in.

## 4. The commands you run

```bash
<mail.py> init --user-config --email ADDRESS --lang en
<mail.py> connect outlook --no-wait
<mail.py> connect outlook --wait
<mail.py> doctor
```

`init` writes `transport = "graph"` for these addresses. Run `--wait` only after the person says
"done" (it waits up to 15 minutes). Nothing to copy or paste into the chat.

Optional, only if the person wants `mailto:` unsubscribes sent: set `mailto = true` under
`[unsubscribe]` in the config (you edit it), then run `<mail.py> connect outlook --no-wait` and
`--wait` again so Microsoft asks for `Mail.Send`. Without it, those unsubscribes are shown as
manual steps.

## 5. What you will see

- A line with a Microsoft link and a short code, then a saved sign-in.
- `doctor` finds the Inbox, Junk Email and Archive folders by Microsoft's own names. Say "Junk"
  (Correo no deseado (Spam)) and, the first time, "Junk Email" as Outlook shows it.
- Deleted Items is only reported; the tool never uses it.
- `rules --format sieve` is refused on Outlook. Rules for new mail come from the manual guide.

## 6. What can go wrong

- No Microsoft application ID in this copy: stop, offer the manual guide.
- `signin_needed`: the sign-in expired or was not finished. Run `connect outlook --no-wait` again.
- `imap_disabled`: the config is not on Graph. Recreate it with
  `<mail.py> init --user-config --force --email ADDRESS --transport graph`, then connect.
- `consent_blocked`: not expected for a personal account. Show the printed message and offer the
  manual guide.
- `throttled`: wait a few minutes, retry once.

## 7. Close-out

1. Microsoft account, Privacy, Apps and services, CleanYourMail, Remove access.
2. Offer to delete `~/.secrets/cleanyourmail-oauth.json`: ask first, never delete it unasked, and say whether it worked.
3. Say that a later undo needs a new sign-in. The undo record stays.
