# Gmail and Google Workspace

## 1. Tier and time

Works. About 10 minutes. One app password.

## 2. What you need

- The Gmail address.
- Access to the phone or app Google uses for 2-Step Verification.
- A work or school Google account may be blocked by its administrator. If so, stop and offer the
  [manual guide](../manual/gmail.md). Never try to get around it.

Never ask for the app password in the chat. The person copies it; you save it with `secret`.

## 3. Click by click

1. Turn on 2-Step Verification: Google Account, Security, 2-Step Verification. If it is already
   on, skip this.
2. Open https://myaccount.google.com/apppasswords (or Google Account, Security, App passwords).
   Name it `CleanYourMail`, press Create. Google shows 16 letters in four groups.
3. Tell the person to press the copy button, or select the 16 letters and copy. They do not paste
   it anywhere.
4. Turn on IMAP: Gmail, Settings, See all settings, Forwarding and POP/IMAP, IMAP access: Enable,
   Save changes.

## 4. The commands you run

```bash
<mail.py> init --user-config --email ADDRESS --lang en --secret-file ~/.secrets/cleanyourmail.txt
<mail.py> secret --clipboard --provider gmail
<mail.py> doctor
```

Use `--lang es` for Spanish folder names. `secret --clipboard` reads the copied app password, saves
it to that file and clears the clipboard. It never prints it. (Without `--clipboard` it asks in the
terminal with hidden typing, which an agent shell often cannot show: use the clipboard.)

## 5. What you will see

- `secret` says it saved a 16-character secret. If it says the secret does not look like a Gmail
  app password, the person copied the wrong thing: make a new one.
- `doctor` lists the mailbox and its capabilities, including `X-GM-EXT-1`, `MOVE` and `UIDPLUS`,
  and finds the Junk folder.

What is different in Gmail, say it in plain words:

- A folder is a label. `CleanYourMail/Newsletters` appears in the left list, and the message also
  stays in All Mail ("Todos"). Archive means the Inbox label is removed.
- The Junk folder is called Spam in Gmail. Say "Junk" (Correo no deseado (Spam)) and add "Spam" the
  first time. Spam is never unsubscribed. Gmail empties it on its own schedule, so undo for spam
  works only until the provider empties Junk.
- If Gmail slows down after a big batch, keep batches small.

## 6. What can go wrong

- Stale clipboard: Check the character count it reports: a Gmail app password is 16 letters. If the count is different, the clipboard held something else (an old copy): ask the person to copy again.
- `secret --clipboard` fails (it needs Python's tkinter, or the clipboard is empty): the person runs `! python <mail.py> secret --provider gmail` themselves, with the real tool path, so the hidden prompt appears in their own terminal, then pastes the app password there. Never ask them to paste it in the chat.
- `secret_missing`: no app password saved yet. Do step 3 again, then `secret`.
- `auth_failed`: Google rejected it. Check it is the 16-letter app password, not the normal
  password; make a new one. After two failures, stop and offer the manual guide.
- `imap_disabled`: IMAP is off (step 3.4), or a Workspace administrator turned off IMAP or app
  passwords. If the person cannot turn it on, stop and offer the manual guide.
- `throttled`: wait a few minutes, retry once, then use smaller batches.
- `folder_missing`: follow troubleshooting; never guess a folder.
- The app passwords page is not available: 2-Step Verification is off, or the account is managed
  by an organization. Stop and offer the manual guide.

## 7. Close-out

1. Google Account, Security, App passwords: remove `CleanYourMail`.
2. Offer to delete `~/.secrets/cleanyourmail.txt`: ask first, never delete it unasked, and say whether it worked.
3. Say that a later undo needs a new app password. The undo record stays.
