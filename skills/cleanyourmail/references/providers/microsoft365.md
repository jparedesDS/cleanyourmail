# Microsoft 365 (work or school)

## 1. Tier and time

One extra step, and only if the organization allows it. About 15 minutes, longer if IT must
approve.

## 2. What you need

- The work or school address.
- Permission from the organization. Some block mail access for apps, or need an administrator to
  approve CleanYourMail. Never try to get around it.
- A Microsoft application ID. The project's own ID ships in this copy; a self-hosted ID is optional
  (`docs/MICROSOFT-OAUTH.md`). Work accounts are not validated yet: it may work if the organization
  allows it. If this copy has no ID, stop and offer the manual guide
  ([Outlook guide](../manual/outlook.md)).

## 3. Click by click

1. Run the commands in step 4. `connect outlook` prints a Microsoft link and a short code.
2. The person opens the link, types the code and signs in with the work account.
3. They press Accept. If Microsoft says an administrator must approve, or sign-in fails, go to step 6.
4. They say "done". You finish the sign-in.

## 4. The commands you run

By default a work account uses IMAP (the organization must allow it):

```bash
<mail.py> init --user-config --email ADDRESS --lang en --host outlook.office365.com --auth xoauth2
<mail.py> connect outlook --no-wait
<mail.py> connect outlook --wait
<mail.py> doctor
```

The other route is Microsoft Graph, which some organizations allow when IMAP is off. Opt in at
`init`:

```bash
<mail.py> init --user-config --email ADDRESS --lang en --transport graph
```

then `connect outlook` as above. On Graph, `mailto:` unsubscribe is opt-in: `mailto = true` under
`[unsubscribe]`, then `connect outlook` again. `rules --format sieve` is refused on Graph.

## 5. What you will see

- A Microsoft link and a short code, then a saved sign-in.
- `doctor` lists the mailbox and finds Junk and Archive.
- Say "Junk" (Correo no deseado (Spam)); Outlook may show "Junk Email".

## 6. What can go wrong

- Blocked by the organization. On the Graph route only, the tool prints `consent_blocked` with a
  message naming the application and permissions: give it to the person to forward to their IT team.
  On the default IMAP route the tool does not print that message: a blocked organization shows as a
  sign-in error, `imap_disabled` or `auth_failed`. Say "your organization may block this: ask your IT
  team, or use the manual guide" ([Outlook guide](../manual/outlook.md)). Do not try another route around it.
- `imap_disabled`: IMAP is off for this account, or the organization blocks it. Only IT can change
  it, so offer the manual guide. You may try the Graph opt-in once if the person confirms their
  organization allows it.
- `signin_needed`: run `connect outlook --no-wait` again.
- `auth_failed`: sign in again; if it fails twice, stop and offer the manual guide.
- `throttled`: wait a few minutes, retry once.

## 7. Close-out

1. Microsoft account, Privacy, Apps and services: remove CleanYourMail. For a work account the
   person may need to ask IT where this lives.
2. Offer to delete `~/.secrets/cleanyourmail-oauth.json`: ask first, never delete it unasked, and say whether it worked.
3. Say that a later undo needs a new sign-in. The undo record stays.
