# Glossary

One name per thing. Use these words with the person, in their language, and no others. Other
languages: translate the English column and keep the same one-to-one mapping.

## Words

| Thing | English | Español | Never say |
|---|---|---|---|
| What the tool does to a message | move | mover | delete, borrar, eliminar |
| Taking mail out of the inbox without a new folder (Gmail: removes the Inbox label) | archive | archivar | hide, ocultar |
| The provider's folder for unwanted mail | Junk | Correo no deseado (Spam) | Trash, Papelera, Bulk |
| The provider's folder for deleted mail (CleanYourMail never uses it) | Trash | Papelera | — |
| Asking a sender to stop mailing you | unsubscribe | darse de baja | cancel, cancelar suscripción |
| Putting moved mail back | undo | deshacer | restore everything, recuperar todo |
| The list of changes before anything moves | plan | plan | script |
| Reading the mailbox (headers only) | look / scan | revisar | read your emails, leer tus correos |
| A group of moves done in one go | batch | tanda | — |
| A message the tool will not move | kept | se queda | ignored, ignorado |
| The record of every move, used for undo | undo record (journal) | registro para deshacer | log |
| A one-time password made for one app | app password | contraseña de aplicación | your password, tu contraseña |
| Rules that sort new mail on arrival | rules for new mail | reglas para el correo nuevo | filters (alone), filtros |
| The guide to clean up by hand | manual guide | guía manual | — |

Notes:

- Gmail shows Junk as "Spam"; Outlook shows "Junk Email" / "Correo no deseado". Say "Junk" or
  "Correo no deseado (Spam)" and, the first time, add the name the person sees on screen.
- In Gmail a folder is a label: the message leaves the inbox but stays in All Mail ("Todos").
- "Every move can be undone" / "Cada movimiento se puede deshacer". Unsubscribing cannot be undone /
  darse de baja no se puede deshacer. Never say the whole cleanup can be undone.

## Folders

Every folder lives under `CleanYourMail`, so everything the tool filed is in one place. `init --lang`
chooses the names; existing configs keep theirs (older ones may say `Cold`). If nothing has moved yet
and the names are in another language than the person's, set the `[taxonomy]` values to this table's
column for their language and run `validate` (SKILL.md step 3).

| Kind of mail | English (`--lang en`) | Español (`--lang es`) |
|---|---|---|
| newsletter | `CleanYourMail/Newsletters` | `CleanYourMail/Boletines` |
| promotion | `CleanYourMail/Promotions` | `CleanYourMail/Promociones` |
| social | `CleanYourMail/Social` | `CleanYourMail/Redes sociales` |
| notification | `CleanYourMail/Notifications` | `CleanYourMail/Avisos` |
| cold (sales outreach) | `CleanYourMail/Outreach` | `CleanYourMail/Comerciales` |
| spam | Junk | Correo no deseado (Spam) |
| transactional, personal | kept in the inbox | se queda en la bandeja de entrada |

## Why a message is kept

| Reason | English | Español |
|---|---|---|
| recent | newer than 30 days (advertising: 3 days) | tiene menos de 30 días (publicidad: 3 días) |
| starred | you starred it | lo marcaste con estrella |
| answered | you replied to it | lo respondiste |
| protected sender | a sender you protected | un remitente que protegiste |
| looks important | looks important (bank, order, security...) | parece importante (banco, pedido, seguridad...) |
| unknown date | its date cannot be read | no se puede leer su fecha |
| no headers | its headers cannot be read | no se pueden leer sus cabeceras |
