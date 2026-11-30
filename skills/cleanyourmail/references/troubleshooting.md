# Troubleshooting

When a command fails it prints `Error [code]: <details>` (with `--json`, a `"code"` field). Find the
code below, tell the person the plain line in their language, and take the next action. Then run
`python <mail.py> status --json` again. Never retry the same command in a loop, never send the person
themselves to a config file, a terminal, Azure or Entra (forwarding the tool's message to IT is fine),
and never ask for a password in the chat.

Exit codes: `0` done, `1` some actions failed (read the output, check `journal`), `2` refused (read
the code below), `3` dry run or `--yes` needed (show the person, ask, then add `--yes`).

The maintainer-level detail behind each message is in
[docs/TROUBLESHOOTING.md](../../../docs/TROUBLESHOOTING.md).

## `config_missing`

- What to tell the person (EN / ES): "I still need to set up CleanYourMail for your address." /
  "Todavía tengo que preparar CleanYourMail para tu dirección."
- Next action: go back to step 2 and run `python <mail.py> init --user-config --email ADDRESS`
  (plus `--lang` and `--secret-file` as in the provider reference).

## `config_invalid`

- What to tell the person (EN / ES): "The settings file has a mistake. I'll fix it; nothing in your
  mail changed." / "El archivo de ajustes tiene un error. Lo arreglo yo; no ha cambiado nada en tu
  correo."
- Next action: run `python <mail.py> validate`, fix the named key yourself (a list must stay a list,
  for example `protect_domains = ["bank.example"]`), and validate again. If you cannot tell what is
  wrong, recreate it with `python <mail.py> init --user-config --force --email ADDRESS` and re-add
  the protected senders.

## `secret_missing`

- What to tell the person (EN / ES): "I don't have your app password saved yet. Let's create it." /
  "Aún no tengo guardada tu contraseña de aplicación. Vamos a crearla."
- Next action: follow the app-password part of `references/providers/<provider>.md`, then
  `python <mail.py> secret --clipboard` (add `--provider gmail` for Gmail).

## `auth_failed`

- What to tell the person (EN / ES): "Your mail provider didn't accept the app password. Let's make
  a new one." / "Tu proveedor de correo no aceptó la contraseña de aplicación. Vamos a crear una
  nueva."
- Next action: make sure it is an app password, not the normal password (Proton: the Bridge
  password). Have the person create a new one and save it with `secret --clipboard`. Then
  `python <mail.py> doctor`. If it fails twice, stop and offer the manual guide.

## `imap_disabled`

- What to tell the person (EN / ES): "Your provider is not letting apps read this mailbox." /
  "Tu proveedor no deja que las aplicaciones lean este buzón."
- Next action: Gmail and others: the provider reference says where to turn mail access on. Personal
  Outlook.com/Hotmail: the config must have `transport = "graph"`; recreate it with
  `init --user-config --force` (or add `--transport graph`), then `connect outlook`. A work or school
  account whose organization turned it off: the person cannot fix it; do not work around it. Offer
  the manual guide ([Gmail](manual/gmail.md), [Outlook](manual/outlook.md),
  [Yahoo](manual/yahoo.md), [iCloud](manual/icloud.md), [any other](manual/generic.md)).

## `signin_needed`

- What to tell the person (EN / ES): "I need you to sign in to Microsoft again. It takes a minute." /
  "Necesito que vuelvas a iniciar sesión en Microsoft. Es un minuto."
- Next action: `python <mail.py> connect outlook --no-wait`, show the link and code, wait for "done",
  then `python <mail.py> connect outlook --wait`. With `--json` the output is one JSON object per
  line: the code first, then the result.

## `consent_blocked`

- What to tell the person (EN / ES): "Your organization has not approved CleanYourMail. Only your IT
  team can allow it." / "Tu organización no ha aprobado CleanYourMail. Solo tu equipo de
  informática puede permitirlo."
- Next action: give the person the message the command printed, to forward to IT (it names the
  application and the permissions). Do not try another route around it. Offer the manual guide.

## `throttled`

- What to tell the person (EN / ES): "Microsoft is asking us to slow down. Let's wait a few
  minutes." / "Microsoft nos pide ir más despacio. Esperemos unos minutos."
- Next action: wait a few minutes, then run the same command once. If a move was cut short,
  `python <mail.py> journal` shows what moved, and every move can still be undone.

## `folder_missing`

- What to tell the person (EN / ES): "Your mailbox has no <Junk / Archive / All Mail> folder I can
  use safely, so I stopped." / "Tu buzón no tiene una carpeta <Correo no deseado (Spam) / Archivo /
  Todos> que pueda usar con seguridad, así que me he parado."
- Next action: stop. The tool never guesses a folder. Run `python <mail.py> doctor` to see which
  folders exist. If it is Archive, plan with folders instead (`plan --mode folders`). If it is Junk,
  leave spam out (`plan --category newsletter --category promotion --category social
  --category notification --category cold`). Otherwise offer the manual
  guide.

## `uidvalidity_changed`

- What to tell the person (EN / ES): "Your mailbox was renumbered since I looked, so I'll look again
  before moving anything." / "Tu buzón se ha renumerado desde que lo revisé, así que lo revisaré otra
  vez antes de mover nada."
- Next action: `python <mail.py> scan`, then `python <mail.py> plan --senders 5`, and review again.
  Never reuse or edit the old plan.

## `plan_other_account`

- What to tell the person (EN / ES): "That plan was made for another address, so I won't use it." /
  "Ese plan se hizo para otra dirección, así que no lo usaré."
- Next action: check `status --json` (`account`). Make a new plan for this account with
  `python <mail.py> plan --senders 5`. Never edit the account in a plan.

## `plan_invalid`

- What to tell the person (EN / ES): "I need to make the plan again; nothing has moved." /
  "Tengo que hacer el plan otra vez; no se ha movido nada."
- Next action: `python <mail.py> plan --senders 5` and review it with the person.

## `locked`

- What to tell the person (EN / ES): "Another cleanup is still running on this mailbox. Let's wait
  for it." / "Hay otra limpieza en marcha en este buzón. Esperemos a que termine."
- Next action: wait for the other command to finish, then `status`. A lock left by a crash clears
  itself after an hour. Never run two changes at once.

## `unsafe_target`

- What to tell the person (EN / ES): "I didn't contact this unsubscribe address because it isn't
  safe. You can use the sender's own settings page instead." / "No contacté esta dirección para
  darte de baja porque no es segura. Puedes usar la página de ajustes del remitente."
- Next action: leave it. Never fetch it yourself or work around the check. Tell the person that new
  mail from that sender still arrives in the inbox: the rules for new mail (step 7) can file it, or
  it moves in a later batch.

## `unknown`

- What to tell the person (EN / ES): "Something unexpected happened, so I stopped. Nothing was
  deleted, and the moves so far can be undone." / "Ha pasado algo inesperado, así que me he parado.
  No se ha borrado nada, y lo movido hasta ahora se puede deshacer."
- Next action: stop. Run `status --json` and `python <mail.py> journal`. Read the error text; if it
  matches an entry in docs/TROUBLESHOOTING.md, follow it. Otherwise tell the person what happened in
  plain words, offer undo, and suggest a bug report without personal data.
