# Yahoo Mail

## 1. Tier and time

Works. About 10 minutes. One app password.

## 2. What you need

- The Yahoo address and access to its 2-Step Verification.
- Never ask for the app password in the chat.

## 3. Click by click

1. In Yahoo, open Account Security. Turn on 2-Step Verification if it is off.
2. In Account Security, generate an app password and name it `CleanYourMail`. The project docs give
   no direct link, so describe the menu path in words and wait for what the person sees.
3. The person copies the app password.

## 4. The commands you run

```bash
<mail.py> init --user-config --email ADDRESS --lang en --secret-file ~/.secrets/cleanyourmail.txt
<mail.py> secret --clipboard
<mail.py> doctor
```

## 5. What you will see

- `secret` saves it and clears the clipboard. `doctor` lists the mailbox and finds Junk (Yahoo may
  call it Spam) and Archive. Say "Junk" (Correo no deseado (Spam)).

## 6. What can go wrong

- `secret_missing`: nothing saved yet; repeat step 3, then `secret`.
- `auth_failed`: it must be the app password, not the Yahoo password. Make a new one. After two
  failures, offer the manual guide.
- `folder_missing`: stop; follow troubleshooting.
- `throttled`: wait, retry once.

## 7. Close-out

1. Yahoo Account Security: remove the `CleanYourMail` app password.
2. Delete `~/.secrets/cleanyourmail.txt`.
3. A later undo needs a new app password. The undo record stays.
