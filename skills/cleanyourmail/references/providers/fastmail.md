# Fastmail

## 1. Tier and time

Works. About 10 minutes. One app password.

## 2. What you need

- The Fastmail address.
- Never ask for the app password in the chat.

## 3. Click by click

1. In Fastmail, create an app password with IMAP and SMTP access, named `CleanYourMail`. The
   project docs give no link or menu path, so describe where to look in words and wait for what
   the person sees.
2. The person copies it.

## 4. The commands you run

```bash
<mail.py> init --user-config --email ADDRESS --lang en --secret-file ~/.secrets/cleanyourmail.txt
<mail.py> secret --clipboard
<mail.py> doctor
```

## 5. What you will see

- `secret` saves it and clears the clipboard. `doctor` lists the mailbox and finds Junk and
  Archive. Say "Junk" (Correo no deseado (Spam)).
- Fastmail understands Sieve. At the end, `rules --format sieve` writes a file the person uploads
  in Fastmail's filter settings. You never upload it.

## 6. What can go wrong

- Stale clipboard: Check the character count it reports looks plausible for an app password (not 1 or 2, not hundreds). If it is odd, the clipboard held something else (an old copy): ask the person to copy again.
- `secret --clipboard` fails (it needs Python's tkinter, or the clipboard is empty): the person runs `! python <mail.py> secret` themselves, with the real tool path, so the hidden prompt appears in their own terminal, then pastes the app password there. Never ask them to paste it in the chat.
- `secret_missing`: repeat step 3, then `secret`.
- `auth_failed`: use the app password, not the login password; make a new one with IMAP access.
  After two failures, offer the manual guide.
- `folder_missing`: stop; follow troubleshooting.
- `throttled`: wait, retry once.

## 7. Close-out

1. Fastmail settings: remove the `CleanYourMail` app password.
2. Offer to delete `~/.secrets/cleanyourmail.txt`: ask first, never delete it unasked, and say whether it worked.
3. A later undo needs a new app password. The undo record stays.
