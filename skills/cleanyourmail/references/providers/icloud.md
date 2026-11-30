# iCloud Mail

## 1. Tier and time

Works. About 10 minutes. One app-specific password.

## 2. What you need

- The iCloud address and an Apple Account with two-factor authentication on.
- Never ask for the app-specific password in the chat.

## 3. Click by click

1. Open https://appleid.apple.com and sign in.
2. Create an app-specific password named `CleanYourMail`. The project docs name only the site, so
   describe the menu path in words (Sign-In and Security, App-Specific Passwords) and wait for what
   the person sees.
3. The person copies the password Apple shows.

## 4. The commands you run

```bash
<mail.py> init --user-config --email ADDRESS --lang en --secret-file ~/.secrets/cleanyourmail.txt
<mail.py> secret --clipboard
<mail.py> doctor
```

## 5. What you will see

- `secret` saves it and clears the clipboard. `doctor` lists the mailbox and finds Junk and
  Archive. Say "Junk" (Correo no deseado (Spam)). Apple's deleted-mail folder is only reported.

## 6. What can go wrong

- Stale clipboard: Check the character count it reports looks plausible for an app password (not 1 or 2, not hundreds). If it is odd, the clipboard held something else (an old copy): ask the person to copy again.
- `secret --clipboard` fails (it needs Python's tkinter, or the clipboard is empty): the person runs `! python <mail.py> secret` themselves, with the real tool path, so the hidden prompt appears in their own terminal, then pastes the app password there. Never ask them to paste it in the chat.
- `secret_missing`: repeat step 3, then `secret`.
- `auth_failed`: it must be the app-specific password, not the Apple password. Make a new one.
  After two failures, offer the manual guide.
- `folder_missing`: stop; follow troubleshooting.
- `throttled`: wait, retry once.

## 7. Close-out

1. https://appleid.apple.com, App-Specific Passwords: revoke `CleanYourMail`.
2. Offer to delete `~/.secrets/cleanyourmail.txt`: ask first, never delete it unasked, and say whether it worked.
3. A later undo needs a new app-specific password. The undo record stays.
