# Proton Mail (with Proton Mail Bridge)

## 1. Tier and time

One extra step. About 15 minutes. Proton does not offer mail access directly: Proton Mail Bridge
must be installed and running on the same computer, and the Proton plan must allow it.

## 2. What you need

- Proton Mail Bridge installed, signed in, and running every time you run a command.
- The Bridge password for this account (not the Proton login password). Bridge shows it.
- Never ask for it in the chat.

## 3. Click by click

1. The person installs Proton Mail Bridge from Proton and signs in. The project docs give no link.
2. In Bridge, open the account's mailbox settings. The person can see the local address (usually
   `127.0.0.1`), the IMAP port (usually 1143) and the Bridge password.
3. They copy the Bridge password.

## 4. The commands you run

```bash
<mail.py> init --user-config --email ADDRESS --lang en --secret-file ~/.secrets/cleanyourmail.txt
<mail.py> secret --clipboard
<mail.py> doctor
```

Do not add `--ssl`: Bridge uses STARTTLS on port 1143 and implicit TLS would not match (a known
limit in `docs/SAFETY.md`). If Bridge shows other ports, pass them with `--port`, and `--starttls`
or `--ssl` as Bridge says.

## 5. What you will see

- `doctor` lists the mailbox through Bridge. Say "Junk" (Correo no deseado (Spam)).
- Bridge must stay running during the whole cleanup.

## 6. What can go wrong

- `auth_failed`: the Proton password was used, or the Bridge password changed. Copy the Bridge
  password again and run `secret --clipboard`.
- `imap_disabled`: Bridge is not running, or the plan does not allow it. Ask the person to start
  Bridge; if their plan does not allow it, stop and offer the manual guide. Never try to get
  around Bridge or its certificate.
- A connection or certificate error: Bridge is not running, or its certificate is not trusted.
  Follow Proton's certificate steps; never turn off certificate checks.
- `secret_missing`: repeat step 3, then `secret`.
- `folder_missing`: stop; follow troubleshooting.

## 7. Close-out

1. In Bridge, the person can sign the account out or change its Bridge password.
2. Delete `~/.secrets/cleanyourmail.txt`.
3. A later undo needs Bridge running and the password again. The undo record stays.
