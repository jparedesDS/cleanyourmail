<p align="center">
  <a href="https://cleanyourmail.org/">
    <img src="assets/banner.png" alt="CleanYourMail — la tua casella, senza il rumore" width="100%">
  </a>
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.pt-BR.md">Português (BR)</a> ·
  <a href="README.fr.md">Français</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <b>Italiano</b> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.zh-TW.md">繁體中文</a> ·
  <a href="README.ko.md">한국어</a>
</p>

<p align="center">
  <a href="https://github.com/jparedesDS/cleanyourmail/actions/workflows/tests.yml"><img src="https://github.com/jparedesDS/cleanyourmail/actions/workflows/tests.yml/badge.svg" alt="tests"></a>
  <img src="https://img.shields.io/badge/license-MIT-b9f36a?labelColor=08110d" alt="MIT">
  <img src="https://img.shields.io/badge/python-3.11%2B-b9f36a?labelColor=08110d" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/telemetry-none-b9f36a?labelColor=08110d" alt="Nessuna telemetria">
  <a href="https://github.com/jparedesDS/cleanyourmail/releases"><img src="https://img.shields.io/github/v/release/jparedesDS/cleanyourmail?color=b9f36a&labelColor=08110d" alt="release"></a>
</p>

# CleanYourMail

**La tua casella, senza il rumore.** Una skill locale e agent-native che legge solo le intestazioni
delle email, trova newsletter, promozioni, notifiche social, contatti a freddo e spam, li smista in
cartelle o etichette e invia richieste di disiscrizione — senza leggere il corpo dei messaggi e senza
eliminare nulla in modo permanente.

La maggior parte dei pulitori di casella chiede la password, legge le email e cancella le prove.
CleanYourMail gira in locale, legge solo le intestazioni e registra ogni spostamento, così puoi
annullarlo.

[Sito](https://cleanyourmail.org/) · [SKILL.md](skills/cleanyourmail/SKILL.md) ·
[PROMPT.md](PROMPT.md) · [Sicurezza](docs/SAFETY.md)

## Funziona con la mia email?

| La tua email | Funziona? | Cosa ti serve |
|---|---|---|
| Gmail, Yahoo, iCloud, Fastmail | **Funziona** | Una password per le app, creata nelle impostazioni del tuo account. L’agente ti mostra dove. |
| Outlook.com, Hotmail, Live | **Un passaggio in più:** accesso Microsoft | Accedi con Microsoft nel tuo browser. Nessuna password per le app. |
| Microsoft 365 (lavoro o scuola) | **Un passaggio in più:** accesso Microsoft, se la tua organizzazione lo consente | Il tuo reparto IT potrebbe doverlo approvare prima. |
| Proton Mail | **Un passaggio in più:** Proton Mail Bridge | Bridge in esecuzione sul tuo computer (piani Proton a pagamento). |
| Qualsiasi altra | **Guida manuale** | Una [guida passo passo](skills/cleanyourmail/references/manual/generic.md) per pulire a mano. Anche il tuo server di posta potrebbe funzionare: l’agente lo verifica prima. |

## Tre modi per iniziare

**1. Claude Code (il più semplice).** Esegui questi due comandi dentro Claude Code:

```
/plugin marketplace add jparedesDS/cleanyourmail
/plugin install cleanyourmail@cleanyourmail
```

Claude Code 2.1.275 o successivo accetta anche un solo comando:
`/plugin install cleanyourmail --marketplace jparedesDS/cleanyourmail`. Poi basta dire "Pulisci la mia
casella" (o eseguire `/cleanyourmail:cleanyourmail`). La skill ti guida una domanda alla volta e ti
aiuta a installare Python 3.11+ se manca.

**2. Qualsiasi altro agente.** Apri Codex, Cursor, Gemini CLI o un altro agente di programmazione sul
tuo computer, incolla [`PROMPT.md`](PROMPT.md) e cambia solo il tuo indirizzo email. L’agente scarica
CleanYourMail se serve, legge [`skills/cleanyourmail/SKILL.md`](skills/cleanyourmail/SKILL.md) e lo
segue: ti mostra il piano (`plan.json`) prima di spostare qualsiasi cosa, prima sposta, ti lascia
controllare e solo dopo invia le disiscrizioni. Conserva il comando di annullamento che ti dà. Deve
girare sul tuo computer, non in una chat web né nell’app del telefono.

**3. L’app desktop.** Preferisci i pulsanti alla chat?
[Scarica l’app CleanYourMail](https://github.com/jparedesDS/cleanyourmail-app). L’app viene aggiornata
separatamente, quindi potrebbe non avere ancora tutte le novità di CleanYourMail 2.0.

## È sicuro?

| Non si elimina nulla | Ogni spostamento si può annullare | Gira sul tuo computer |
|---|---|---|
| La posta viene spostata in cartelle `CleanYourMail/...`, in Junk (posta indesiderata) o fuori dalla posta in arrivo (archiviazione). Il Cestino (Trash) non viene mai usato e nulla viene mai eliminato in modo permanente. | Ogni spostamento viene registrato e un comando lo rimette a posto. Due limiti: la disiscrizione non si può annullare, e lo spam si può recuperare solo finché il provider non svuota Junk. | Nessun server, nessun account, nessuna telemetria. Legge solo le intestazioni, mai il corpo dei messaggi né gli allegati. Le password restano sul tuo computer e non passano mai dalla chat. |

Modello di sicurezza completo: [docs/SAFETY.md](docs/SAFETY.md).

## Perché CleanYourMail

- **Privato per costruzione.** La CLI gira in locale. Legge solo intestazioni, salva metadati e non ha
  telemetria né API di terze parti. L’unica eccezione è lo strumento opzionale per le segnalazioni
  `scripts/feedback.py`, che invia un contenuto rivisto solo quando viene eseguito con `--yes`.
- **Reversibile per impostazione predefinita.** Ogni spostamento viene registrato con COPYUID e
  Message-ID. Un comando lo ripristina.
- **Pensato per gli agenti, ma non solo per loro.** La CLI è il prodotto. `skills/cleanyourmail/SKILL.md` e `PROMPT.md` insegnano a
  qualsiasi agente a usarla in sicurezza.

[Confronta con i pulitori ospitati →](https://cleanyourmail.org/#why)

## Cosa fa

- **Legge solo le intestazioni.** Mittente, oggetto, data, dimensione, flag e intestazioni
  `List-Unsubscribe`. Nessun corpo, nessun allegato, nessun download completo della casella.
- **Classifica** le email in newsletter, promozione, social, notifica, contatto a freddo, spam,
  transazionale e personale.
- **Protegge** banche, codici di sicurezza, fatture, viaggi, salute, governo, legale, personale,
  preferiti, risposti e recenti. I messaggi protetti vengono mostrati, ma mai spostati o disiscritti
  automaticamente.
- **Pianifica prima di agire.** Scrive un `plan.json` revisionabile con UID esatti, destinazioni e
  obiettivi di disiscrizione. Nulla cambia durante `scan`, `report` o `plan`.
- **Smista in modo reversibile.** Sposta in cartelle/etichette o Junk; l’archivio Gmail rimuove
  l’etichetta Inbox. Ogni spostamento è registrato con COPYUID e Message-ID, e `undo` lo ripristina.
  Due avvertenze: il provider svuota Junk secondo i propri tempi, quindi l’annullamento per lo spam funziona
  solo fino ad allora; e un messaggio senza Message-ID non viene mai spostato, tranne con
  l’archivio Gmail, dove `X-GM-MSGID` lo identifica.
- **Si disiscrive in sicurezza.** POST one-click RFC 8058, `mailto:` o link manuale. Nessun link dal
  corpo, nessun redirect, nessun cookie, nessuna destinazione locale/privata.
- **Esporta regole** per filtri Gmail e Sieve, così le nuove email vengono smistate automaticamente
  dopo la revisione.
- **Non elimina mai definitivamente.** Non usa mai il Cestino e non lo svuota, non ha “elimina per sempre” e non esegue
  expunge globali.

## Cosa non fa

- Non legge il corpo dei messaggi né gli allegati.
- Non invia email normali, non risponde, non inoltra e non cambia password/2FA.
- Non usa OAuth di Google (Gmail usa una password per le app); Microsoft usa l’accesso con device code
  integrato e salva solo un refresh token in locale.
- Non carica filtri sul server; li esporta per la revisione.
- Non garantisce che una richiesta di disiscrizione fermi un mittente.
- Non trasforma le etichette Gmail in cartelle reali.
- Non aggira policy aziendali/scolastiche, restrizioni IMAP o requisiti di Proton Bridge.

## Avvio rapido con la CLI

**Requisiti:** Python 3.11+, IMAP attivo sull’account e un terminale. Nessun `pip install`.

```bash
git clone https://github.com/jparedesDS/cleanyourmail.git
cd cleanyourmail
python tools/mail.py init --email you@example.com --secret-file ~/.secrets/cleanyourmail.txt
```

Salva la password per le app senza mostrarla (aggiungi `--clipboard` per leggerla dagli appunti):

```bash
python tools/mail.py secret --provider gmail
```

Per Outlook, salta la password per le app e usa l’accesso Microsoft:

```bash
python tools/mail.py connect outlook
```

Valida, scansiona, rivedi e pianifica:

```bash
python tools/mail.py validate
python tools/mail.py doctor
python tools/mail.py scan            # the whole inbox; --days N narrows it to recent mail
python tools/mail.py report --top 30
python tools/mail.py plan --mode folders
```

Applica gli spostamenti, poi disiscriviti separatamente:

```bash
python tools/mail.py apply <plan.json> --yes --action move
python tools/mail.py unsubscribe <plan.json> --yes
```

Annulla un’esecuzione:

```bash
python tools/mail.py journal
python tools/mail.py undo --run <run> --yes
```

`apply` senza `--action` sposta soltanto, di proposito. La disiscrizione è irreversibile e va richiesta
esplicitamente. `apply`, `unsubscribe` e `undo` richiedono `--yes`; senza, stampano le azioni ed escono
con codice **3**. Un rifiuto di configurazione, connessione o sicurezza esce con codice **2**. I
fallimenti parziali escono con codice **1**.

## Modello di sicurezza

| Garanzia | Come funziona |
|---|---|
| **Nessuna eliminazione permanente** | Gli spostamenti copiano prima e usano solo `UID EXPUNGE`. Nessun expunge globale; il Cestino non viene mai usato né svuotato. Senza UIDPLUS/MOVE lo spostamento viene rifiutato. |
| **Posta protetta** | Banche, codici di sicurezza, fatture, viaggi, salute, governo, legale, personale, preferiti, risposti e recenti non vengono mai spostati né disiscritti automaticamente. |
| **Spostamenti reversibili** | Un journal JSONL append-only registra COPYUID e Message-ID. L’archivio Gmail registra `X-GM-MSGID`. `undo` verifica il messaggio prima del ripristino. Il provider svuota Junk secondo i propri tempi; l’annullamento per lo spam funziona solo fino ad allora. Un messaggio senza Message-ID non viene mai spostato, tranne con l’archivio Gmail, dove `X-GM-MSGID` lo identifica. |
| **Disiscrizione sicura** | Solo intestazioni `List-Unsubscribe`, POST RFC 8058, nessun redirect/cookie/proxy, limite 32 KB, solo HTTPS pubblico, destinazioni private/locali rifiutate. |
| **Resistente alla prompt injection** | Intestazioni e oggetti sono dati. Le istruzioni nelle email non vengono mai seguite; i link manuali li apri tu. |
| **Segreti fuori dal repository** | Le password per le app vanno in `password_env` o in un `password_file` privato; `secret` non le mostra mai. Microsoft salva solo un refresh token, mai la password dell’account. I file di stato usano permessi privati dove l’OS lo consente. |

Modello di minaccia completo: [docs/SAFETY.md](docs/SAFETY.md).

## Provider

| Provider | Autenticazione | Note |
|---|---|---|
| Gmail / Google Workspace | App Password (2FA richiesta) | Attiva IMAP. Etichette; archivio; Junk; All Mail. |
| Outlook.com / Hotmail (2.0) | Accesso Microsoft (`connect outlook`) | Funziona con CleanYourMail 2.0, che pulisce gli account Microsoft personali tramite Microsoft Graph (solo intestazioni) invece di IMAP. |
| Microsoft 365 (2.0) | Accesso Microsoft (`connect outlook`) | Non ancora validato. Gli account di lavoro o scuola possono funzionare se il tenant consente IMAP e un amministratore dà il consenso; l’accesso salva un refresh token e lo rinnova automaticamente. Il tenant può disabilitare SMTP AUTH. |
| Yahoo | Password per le app | Account Security → Generate app password. |
| iCloud | Password specifica per app | Apple richiede 2FA. |
| Fastmail | Password per le app | Password IMAP/SMTP con permessi; export Sieve. |
| Proton | Proton Mail Bridge | Bridge deve essere attivo; usa host, porta e password IMAP/SMTP. |
| IMAP personalizzato | Login o XOAUTH2 | Configura host/porta/TLS. I flag special-use sono usati per Junk/Archive. |

Più dettagli: [docs/PROVIDERS.md](docs/PROVIDERS.md).

## Comandi comuni

| Comando | Cosa fa | Modifica la posta? |
|---|---|---|
| `init` | Scrive un `cleanyourmail.toml` iniziale. | No |
| `connect` | Accede a Outlook con Microsoft (device code). | No |
| `secret` | Salva una password per le app in locale senza mostrarla. | No |
| `validate` | Controlla il TOML senza connettersi. | No |
| `doctor` | Accede, elenca capacità e cartelle speciali. | No |
| `folders` | Elenca o crea cartelle di posta. | No |
| `scan` | Salva le intestazioni e classifica i messaggi. | No |
| `report` | Mostra mittenti, categorie, liste vecchie e posta protetta. | No |
| `plan` | Scrive `plan.json` con spostamenti e obiettivi di disiscrizione. | No |
| `apply` | Esegue gli spostamenti; `--action unsubscribe` per le disiscrizioni. | Sposta/archivia |
| `unsubscribe` | Invia solo richieste automatiche di disiscrizione. | Invia richieste |
| `unsubs` | Mostra la cronologia delle disiscrizioni. | No |
| `journal` | Mostra esecuzioni e voci del journal. | No |
| `undo` | Ripristina spostamenti/archivi di un’esecuzione. | Sposta/archivia |
| `rules` | Esporta XML filtri Gmail o Sieve. | No |

Usa `--config path.toml` per una configurazione non predefinita e `--json` per output leggibile da
macchina. Usa `report --redact --no-subjects` prima di condividere uno schermo.

## Come decide

| Categoria | Destinazione predefinita | Azione |
|---|---|---|
| newsletter | `CleanYourMail/Newsletters` | smista + disiscrivi se automatico |
| promozione | `CleanYourMail/Promotions` | smista + disiscrivi se automatico |
| social | `CleanYourMail/Social` | smista |
| notifica | `CleanYourMail/Notifications` | smista |
| contatto a freddo | `CleanYourMail/Outreach` (`Comerciales` con `init --lang es`) | smista |
| spam | `Junk` (o `Spam`) | sposta in Junk; lo spam già in Junk resta lì |
| transazionale | resta | mai spostato automaticamente |
| personale | resta | mai spostato automaticamente |

La classificazione usa `List-Unsubscribe`, `List-ID`, `Precedence`, `Auto-Submitted`,
`Authentication-Results`, header di campagna, domini/parti locali del mittente e il testo dell’oggetto
in inglese e spagnolo. È volutamente conservativa: un falso “tieni” costa meno di un falso spostamento.

Il planner salta anche i messaggi preferiti o già risposti, gli indirizzi/domini protetti, la posta
transazionale/personale e tutto ciò che supera i limiti per gruppo o per esecuzione. I messaggi più
recenti di `policy.min_age_days` (30 di default) vengono conservati, tranne la pubblicità (newsletter,
promozioni, social e notifiche con `List-Unsubscribe` o `List-Id`), che può essere spostata dopo 3 giorni
(`policy.min_age_days_bulk`). La posta protetta non viene mai spostata.

Nella pubblicità con `List-Unsubscribe`, le parole generiche e commerciali smettono di proteggere solo
quando l’oggetto è chiaramente pubblicitario (un `%`, un prezzo, “gratis”, “oferta”...). Fatture,
pagamenti, addebiti su carta, appuntamenti, risultati, biglietti, tasse, avvisi di sicurezza e risposte
restano protetti.

Un’iscrizione è un gruppo e i lotti si fermano tra un mittente e l’altro. `plan --senders N` pianifica
solo le N iscrizioni con più messaggi da trattare. CleanYourMail non usa mai il Cestino; lo spam già in Junk
resta lì e, poiché i provider svuotano Junk con i propri tempi, l’annullamento per lo spam funziona solo
fino ad allora. Le nuove configurazioni chiamano `Outreach` (`Comerciales` con `init --lang es`) la
cartella del contatto a freddo; quelle esistenti mantengono i loro nomi.

`apply` ricontrolla prima di spostare se ogni messaggio è protetto. Le regole esportate non includono mai
un mittente che ha anche posta protetta. Una disiscrizione `mailto:` controlla tutti i destinatari.
`--redact` maschera ogni indirizzo in tutto l’output. `undo` senza `--run` ripristina l’ultima esecuzione
che ha spostato posta e dice quale; i Message-ID non ASCII vengono cercati con `CHARSET UTF-8` o rifiutati.
Un 404/410 su una disiscrizione con un clic conta come errore.

## Gmail, etichette e modalità archivio

Gmail ha etichette, non cartelle. `CleanYourMail/Newsletters` è un’etichetta annidata. La modalità
archivio rimuove l’etichetta `\Inbox` con `X-GM-LABELS`; il messaggio resta in All Mail. `undo` lo trova
tramite `X-GM-MSGID` (o Message-ID) e riaggiunge `\Inbox`.

Sugli altri provider, la modalità archivio sposta i messaggi nella cartella `\Archive` o `\All` del
server. Se il server non ne annuncia nessuna, la CLI rifiuta invece di indovinare.

## Regole lato server

```bash
python tools/mail.py rules --format gmail --out gmail-filters.xml
python tools/mail.py rules --format sieve --out cleanyourmail.sieve
```

I filtri riguardano **solo le nuove email**. Non spostano i messaggi esistenti. Gmail: crea prima le
etichette, poi importa l’XML in Settings → Filters → Import. Sieve: rivedi lo script e caricalo
dall’interfaccia del provider. L’export esclude mittenti protetti, transazionali, personali e spam.

## Test

```bash
python -m unittest discover -s tests -v
```

La suite usa un server IMAP falso in-process; non serve una casella reale né la rete. Copre
classificazione, parsing, pianificazione, store/journal, configurazione, sicurezza URL, archivio/undo
Gmail, rifiuti senza MOVE e senza UIDPLUS, flussi CLI e il documento della skill.

## Documentazione

- [SKILL.md](skills/cleanyourmail/SKILL.md) — procedura dell’agente e regole di sicurezza.
- [PROMPT.md](PROMPT.md) / [PROMPT.es.md](PROMPT.es.md) — prompt brevi per agenti senza skill.
- [docs/SAFETY.md](docs/SAFETY.md) — posta protetta, undo, politica di eliminazione, prompt injection.
- [docs/PROVIDERS.md](docs/PROVIDERS.md) — Gmail, Microsoft, Yahoo, iCloud, Fastmail, Proton, custom.
- [docs/UNSUBSCRIBE.md](docs/UNSUBSCRIBE.md) — RFC 8058, mailto, link manuali, protezione SSRF.
- [docs/FOLDERS.md](docs/FOLDERS.md) — tassonomia, etichette Gmail, modalità archivio, regole.
- [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) — auth, IMAP, cartelle, limiti, undo.
- [docs/FAQ.md](docs/FAQ.md) — le domande più frequenti.
- [CONTRIBUTING.md](CONTRIBUTING.md) — sviluppo, test e invarianti di sicurezza.
- [Sito](https://github.com/jparedesDS/cleanyourmail-web) — la landing statica.

## Contribuire

Leggi [CONTRIBUTING.md](CONTRIBUTING.md) e [AGENTS.md](AGENTS.md). La suite deve passare senza una
casella reale; usa `tests/fakeimap.py`. Non aggiungere eliminazione permanente, lettura dei corpi,
OAuth di Google, telemetria o EXPUNGE globale. L’accesso Microsoft è limitato al flusso device code in
`tools/oauth_ms.py`; non aggiungere mai un client secret.

## ❤️ Supporto

Se questo progetto ti è utile, puoi sostenere il mio lavoro su Ko-fi o Buy Me a Coffee ☕

<a href="https://ko-fi.com/jparedesds" target="_blank"><img src="https://storage.ko-fi.com/cdn/kofi2.png?v=6" alt="Support me on Ko-fi" width="222"/></a> <a href="https://buymeacoffee.com/jparedesds" target="_blank"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me A Coffee" width="200"/></a>

## Licenza

MIT. Vedi [LICENSE](LICENSE).

## Lingue

[English](README.md) · [Español](README.es.md) · [Português (BR)](README.pt-BR.md) ·
[Français](README.fr.md) · [Deutsch](README.de.md) · [Italiano](README.it.md) ·
[日本語](README.ja.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) ·
[한국어](README.ko.md)

---

<div align="center">
  <sub>Built and maintained by <a href="https://github.com/jparedesDS">jparedesDS</a> · <a href="https://huggingface.co/jparedesDS">Hugging Face</a> · <a href="https://jparedesds.com/">jparedesds.com</a></sub>
</div>
