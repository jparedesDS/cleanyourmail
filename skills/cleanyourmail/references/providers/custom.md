# Another email provider (IMAP)

## 1. Tier and time

Works if the provider offers IMAP and app passwords. About 15 minutes. If it does not, offer the
[manual guide](../manual/generic.md).

## 2. What you need

- The address, and who provides the mail (ask: Google, Microsoft, or other). A custom domain on
  Google follows `gmail.md`; on Microsoft, `microsoft365.md`.
- The provider's IMAP host and port, and whether it uses TLS (usually port 993) or STARTTLS
  (usually 143). The person finds this on the provider's help page for IMAP settings.
- An app password if the provider has them. Never ask for it in the chat.

## 3. Click by click

1. The person looks up the provider's IMAP host and port and tells you.
2. They create an app password on the provider's account security page (no link: it depends on the
   provider) and copy it.

## 4. The commands you run

```bash
<mail.py> init --user-config --email ADDRESS --lang en --host HOST --port 993 --ssl --secret-file ~/.secrets/cleanyourmail.txt
<mail.py> secret --clipboard
<mail.py> doctor
```

For STARTTLS use `--port 143 --starttls` instead of `--ssl`. Never use a connection without TLS
over the internet.

## 5. What you will see

- `doctor` lists the mailbox, the folders it found and whether the server can move mail safely.
- Junk and Archive are found by their standard flags or common names. If none match, the tool
  refuses; do not guess.

## 6. What can go wrong

- Stale clipboard: Check the character count it reports looks plausible for an app password (not 1 or 2, not hundreds). If it is odd, the clipboard held something else (an old copy): ask the person to copy again.
- `secret --clipboard` fails (it needs Python's tkinter, or the clipboard is empty): the person runs `! python <mail.py> secret` themselves, with the real tool path, so the hidden prompt appears in their own terminal, then pastes the app password there. Never ask them to paste it in the chat.
- `secret_missing`: repeat step 3, then `secret`.
- `auth_failed`: wrong password, or the provider needs an app password. After two failures, offer
  the manual guide.
- `imap_disabled`: the provider or the organization has IMAP off. Offer the manual guide.
- `folder_missing`: stop; follow troubleshooting.
- A connection error: the host, port or `--ssl`/`--starttls` is wrong. Check with the person.
- `throttled`: wait, retry once.

## 7. Close-out

1. Remove the app password at the provider.
2. Offer to delete `~/.secrets/cleanyourmail.txt`: ask first, never delete it unasked, and say whether it worked.
3. A later undo needs a new app password. The undo record stays.
