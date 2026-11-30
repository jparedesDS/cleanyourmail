<p align="center">
  <a href="https://cleanyourmail.org/">
    <img src="assets/banner.png" alt="CleanYourMail — dein Posteingang, ohne das Rauschen" width="100%">
  </a>
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.pt-BR.md">Português (BR)</a> ·
  <a href="README.fr.md">Français</a> ·
  <b>Deutsch</b> ·
  <a href="README.it.md">Italiano</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.zh-TW.md">繁體中文</a> ·
  <a href="README.ko.md">한국어</a>
</p>

<p align="center">
  <a href="https://github.com/jparedesDS/cleanyourmail/actions/workflows/tests.yml"><img src="https://github.com/jparedesDS/cleanyourmail/actions/workflows/tests.yml/badge.svg" alt="tests"></a>
  <img src="https://img.shields.io/badge/license-MIT-b9f36a?labelColor=08110d" alt="MIT">
  <img src="https://img.shields.io/badge/python-3.11%2B-b9f36a?labelColor=08110d" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/telemetry-none-b9f36a?labelColor=08110d" alt="Keine Telemetrie">
  <a href="https://github.com/jparedesDS/cleanyourmail/releases"><img src="https://img.shields.io/github/v/release/jparedesDS/cleanyourmail?color=b9f36a&labelColor=08110d" alt="release"></a>
</p>

# CleanYourMail

**Dein Posteingang, ohne das Rauschen.** Eine lokale, agent-native Skill, die nur E-Mail-Header liest,
Newsletter, Werbung, soziale Benachrichtigungen, Kaltakquise und Spam findet, in Ordner oder Labels
einsortiert und Abmeldungen sendet — ohne Nachrichtentexte zu lesen und ohne irgendetwas dauerhaft zu
löschen.

Die meisten Inbox-Cleaner fragen nach deinem Passwort, lesen deine Mails und löschen die Spuren.
CleanYourMail läuft lokal, liest nur Header und protokolliert jede Verschiebung, sodass du sie
rückgängig machen kannst.

[Website](https://cleanyourmail.org/) · [SKILL.md](skills/cleanyourmail/SKILL.md) ·
[PROMPT.md](PROMPT.md) · [Sicherheit](docs/SAFETY.md)

## Starte hier

| Du hast | Starte mit |
|---|---|
| Ein Postfach und einen Agenten | Dem Agenten-Schnellstart unten. |
| Ein Terminal und keinen Agenten | Dem CLI-Schnellstart unten. |
| Willst es zuerst sehen | [Die Website](https://cleanyourmail.org/). |
| Brauchst die Sicherheitsregeln | [docs/SAFETY.md](docs/SAFETY.md). |

## Warum CleanYourMail

- **Privat by design.** Die CLI läuft lokal. Sie liest nur Header, speichert Metadaten und hat keine
  Telemetrie und keine Drittanbieter-API. Die einzige Ausnahme ist der separate, optionale Helfer für
  Rückmeldungen `scripts/feedback.py`, der eine geprüfte Nutzlast nur dann sendet, wenn er mit `--yes`
  ausgeführt wird.
- **Standardmäßig umkehrbar.** Jede Verschiebung wird mit COPYUID und Message-ID protokolliert. Ein
  Befehl macht sie rückgängig.
- **Agent-native, nicht nur für Agenten.** Die CLI ist das Produkt. `skills/cleanyourmail/SKILL.md` und `PROMPT.md` bringen
  jedem Coding-Agenten bei, sie sicher zu benutzen.

[Vergleich mit gehosteten Inbox-Cleanern →](https://cleanyourmail.org/#why)

## Was es macht

- **Liest nur Header.** Absender, Betreff, Datum, Größe, Flags und `List-Unsubscribe`-Header. Keine
  Nachrichtentexte, keine Anhänge, kein vollständiger Postfach-Download.
- **Klassifiziert** Mails in Newsletter, Werbung, Social, Benachrichtigung, Kaltakquise, Spam,
  Transaktion und Privat.
- **Schützt** Banken, Sicherheitscodes, Rechnungen, Reisen, Gesundheit, Behörden, Recht, Privates,
  Markiertes, Beantwortetes und Neues. Geschützte Nachrichten werden angezeigt, aber nie automatisch
  verschoben oder abgemeldet.
- **Plant vor dem Handeln.** Schreibt eine prüfbare `plan.json` mit exakten UIDs, Zielen und
  Abmeldezielen. Während `scan`, `report` und `plan` ändert sich nichts.
- **Sortiert umkehrbar.** Verschiebt in Ordner/Labels oder Junk; Gmail-Archiv entfernt das
  Inbox-Label. Jede Verschiebung wird mit COPYUID und Message-ID protokolliert, `undo` stellt sie
  wieder her. Zwei Einschränkungen: Dein Anbieter leert Junk nach eigenem Zeitplan, daher
  funktioniert `undo` für Spam nur bis dahin; und eine Nachricht ohne Message-ID wird nie
  verschoben, außer beim Gmail-Archiv, wo `X-GM-MSGID` sie erkennt.
- **Meldet sicher ab.** RFC-8058-One-Click-POST, `mailto:` oder manueller Link. Keine Links aus dem
  Nachrichtentext, keine Redirects, keine Cookies, keine lokalen/privaten Ziele.
- **Exportiert Regeln** für Gmail-Filter und Sieve, damit neue Mails nach deiner Prüfung automatisch
  einsortiert werden.
- **Löscht nie dauerhaft.** Nutzt Trash nie und leert ihn nie, kein „für immer löschen“, kein globales
  Expunge.

## Was es nicht macht

- Es liest keine Nachrichtentexte und keine Anhänge.
- Es sendet keine normalen E-Mails, antwortet nicht, leitet nicht weiter und ändert keine
  Passwörter/2FA.
- Es nutzt kein Google OAuth (Gmail verwendet ein App-Passwort); Microsoft nutzt die integrierte
  Device-Code-Anmeldung und speichert lokal nur ein Refresh-Token.
- Es lädt keine serverseitigen Filter hoch; es exportiert sie zur Prüfung.
- Es garantiert nicht, dass eine Abmeldung einen Absender stoppt.
- Es macht aus Gmail-Labels keine echten Ordner.
- Es umgeht keine Firmen-/Schulpolitik, IMAP-Einschränkungen oder Proton-Bridge-Anforderungen.

## Schnellstart mit einem Agenten

1. Klone das Repository und öffne den Ordner in deinem Agenten.
2. Füge [`PROMPT.md`](PROMPT.md) ein und trage Anbieter und Adresse ein.
3. Prüfe `plan.json`, bevor du `apply` erlaubst.
4. Behalte den Undo-Befehl.

```bash
git clone https://github.com/jparedesDS/cleanyourmail.git
cd cleanyourmail
```

Der Agent liest [`skills/cleanyourmail/SKILL.md`](skills/cleanyourmail/SKILL.md), zeigt den Plan, verschiebt zuerst, prüft das Ergebnis und sendet
erst danach Abmeldungen. Die Prüfung wird nicht übersprungen.

## Schnellstart mit der CLI

**Voraussetzungen:** Python 3.11+, IMAP im Konto aktiviert und ein Terminal. Kein `pip install`.

```bash
git clone https://github.com/jparedesDS/cleanyourmail.git
cd cleanyourmail
python tools/mail.py init --email you@example.com --secret-file ~/.secrets/cleanyourmail.txt
```

Speichere das App-Passwort, ohne es anzuzeigen (füge `--clipboard` hinzu, um es aus der Zwischenablage
zu lesen):

```bash
python tools/mail.py secret --provider gmail
```

Für Outlook überspringst du das App-Passwort und nutzt die Microsoft-Anmeldung:

```bash
python tools/mail.py connect outlook
```

Validiere, scanne, prüfe und plane:

```bash
python tools/mail.py validate
python tools/mail.py doctor
python tools/mail.py scan            # the whole inbox; --days N narrows it to recent mail
python tools/mail.py report --top 30
python tools/mail.py plan --mode folders
```

Wende die Verschiebungen an und melde danach separat ab:

```bash
python tools/mail.py apply <plan.json> --yes --action move
python tools/mail.py unsubscribe <plan.json> --yes --limit 10
```

Mache einen Lauf rückgängig:

```bash
python tools/mail.py journal
python tools/mail.py undo --run <run> --yes
```

`apply` ohne `--action` verschiebt absichtlich nur. Abmelden ist irreversibel und muss ausdrücklich
angefordert werden. `apply`, `unsubscribe` und `undo` brauchen `--yes`; ohne das geben sie die Aktionen
aus und enden mit Code **3**. Eine Konfigurations-, Verbindungs- oder Sicherheitsverweigerung endet mit
Code **2**. Teilfehler enden mit Code **1**.

## Sicherheitsmodell

| Garantie | Wie es funktioniert |
|---|---|
| **Keine dauerhafte Löschung** | Verschiebungen kopieren zuerst und nutzen nur `UID EXPUNGE`. Kein globales Expunge; Trash wird nie benutzt oder geleert. Ohne UIDPLUS/MOVE wird die Verschiebung verweigert. |
| **Geschützte Mail** | Banken, Sicherheitscodes, Rechnungen, Reisen, Gesundheit, Behörden, Recht, Privates, Markiertes, Beantwortetes und Neues werden nie automatisch verschoben oder abgemeldet. |
| **Umkehrbare Verschiebungen** | Ein append-only JSONL-Journal speichert COPYUID und Message-ID. Gmail-Archiv speichert `X-GM-MSGID`. `undo` prüft die Nachricht vor der Wiederherstellung. Dein Anbieter leert Junk nach eigenem Zeitplan; `undo` für Spam funktioniert nur bis dahin. Eine Nachricht ohne Message-ID wird nie verschoben, außer beim Gmail-Archiv, wo `X-GM-MSGID` sie erkennt. |
| **Sichere Abmeldung** | Nur `List-Unsubscribe`-Header, RFC-8058-POST, keine Redirects/Cookies/Proxys, 32-KB-Limit, nur öffentliches HTTPS, private/lokale Ziele abgelehnt. |
| **Prompt-Injection-resistent** | Header und Betreffs sind Daten. Anweisungen in E-Mails werden nie befolgt; manuelle Links öffnest du selbst. |
| **Secrets bleiben draußen** | App-Passwörter gehen an `password_env` oder eine private `password_file`; `secret` zeigt sie nie an. Microsoft speichert nur ein Refresh-Token, nie das Kontopasswort. State-Dateien nutzen private Rechte, wenn das OS es erlaubt. |

Vollständiges Bedrohungsmodell: [docs/SAFETY.md](docs/SAFETY.md).

## Anbieter

| Anbieter | Authentifizierung | Hinweise |
|---|---|---|
| Gmail / Google Workspace | App-Passwort (2FA nötig) | IMAP aktivieren. Labels; Archiv; Junk; All Mail. |
| Outlook.com / Microsoft 365 | Microsoft-Anmeldung (`connect outlook`) | Private Outlook.com-Konten melden sich an, aber die IMAP-Server von Microsoft lehnen die Sitzung ab (`User is authenticated but not connected`, seit Oktober 2026 gemeldet); die Bereinigung funktioniert dafür derzeit nicht. CleanYourMail 2.0 (in Arbeit) stellt sie auf Microsoft Graph um. Microsoft-365-Geschäftskonten können funktionieren, wenn der Tenant IMAP erlaubt und ein Administrator zustimmt; die Anmeldung speichert ein Refresh-Token und erneuert es automatisch. Der Tenant kann SMTP AUTH deaktivieren. |
| Yahoo | App-Passwort | Account Security → Generate app password. |
| iCloud | App-spezifisches Passwort | Apple 2FA nötig. |
| Fastmail | App-Passwort | Begrenztes IMAP/SMTP-Passwort; Sieve-Export. |
| Proton | Proton Mail Bridge | Bridge muss laufen; nutze Host, Port und Passwort der Bridge. |
| Eigenes IMAP | Login oder XOAUTH2 | Host/Port/TLS setzen. Special-Use-Flags werden für Junk/Archive genutzt. |

Mehr Details: [docs/PROVIDERS.md](docs/PROVIDERS.md).

## Häufige Befehle

| Befehl | Was er macht | Ändert Mail? |
|---|---|---|
| `init` | Schreibt eine Start-`cleanyourmail.toml`. | Nein |
| `connect` | Meldet sich bei Outlook mit Microsoft an (Device Code). | Nein |
| `secret` | Speichert ein App-Passwort lokal, ohne es anzuzeigen. | Nein |
| `validate` | Prüft die TOML ohne Verbindung. | Nein |
| `doctor` | Loggt ein, listet Fähigkeiten und Spezialordner. | Nein |
| `folders` | Listet E-Mail-Ordner auf oder erstellt sie. | Nein |
| `scan` | Cacht Header und klassifiziert Nachrichten. | Nein |
| `report` | Zeigt Absender, Kategorien, alte Listen und geschützte Mail. | Nein |
| `plan` | Schreibt `plan.json` mit Verschiebungen und Abmeldezielen. | Nein |
| `apply` | Führt Verschiebungen aus; `--action unsubscribe` für Abmeldungen. | Verschiebt/archiviert |
| `unsubscribe` | Sendet nur automatische Abmeldungen. | Sendet Anfragen |
| `unsubs` | Zeigt den Abmeldeverlauf. | Nein |
| `journal` | Zeigt Läufe und Journal-Einträge. | Nein |
| `undo` | Stellt Verschiebungen/Archivierungen eines Laufs wieder her. | Verschiebt/archiviert |
| `rules` | Exportiert Gmail-Filter-XML oder Sieve. | Nein |

Nutze `--config path.toml` für eine andere Konfiguration und `--json` für maschinenlesbare Ausgabe.
Nutze `report --redact --no-subjects`, bevor du einen Bildschirm teilst.

## Wie es entscheidet

| Kategorie | Standardziel | Aktion |
|---|---|---|
| Newsletter | `CleanYourMail/Newsletters` | einsortieren + abmelden, wenn automatisch |
| Werbung | `CleanYourMail/Promotions` | einsortieren + abmelden, wenn automatisch |
| Social | `CleanYourMail/Social` | einsortieren |
| Benachrichtigung | `CleanYourMail/Notifications` | einsortieren |
| Kaltakquise | `CleanYourMail/Outreach` (`Comerciales` mit `init --lang es`) | einsortieren |
| Spam | `Junk` (oder `Spam`) | nach Junk verschieben; Spam, der schon in Junk liegt, bleibt dort |
| Transaktion | bleibt | nie automatisch verschoben |
| Privat | bleibt | nie automatisch verschoben |

Die Klassifizierung nutzt `List-Unsubscribe`, `List-ID`, `Precedence`, `Auto-Submitted`,
`Authentication-Results`, Kampagnen-Header, Absender-Domains/lokale Teile und Betrefftexte auf Englisch
und Spanisch. Sie ist bewusst konservativ: ein falsches „Behalten“ ist billiger als eine falsche
Verschiebung.

Der Planer überspringt außerdem markierte oder bereits beantwortete Nachrichten, konfigurierte
geschützte Adressen/Domains, Transaktions-/Privatmail und alles über den Gruppen- oder Lauf-Limits.
Nachrichten, die neuer als `policy.min_age_days` sind (Standard 30), bleiben erhalten, außer Werbung
(Newsletter, Aktionen, Social- und Benachrichtigungsmails mit `List-Unsubscribe` oder `List-Id`); sie
kann nach 3 Tagen verschoben werden (`policy.min_age_days_bulk`). Geschützte Mail wird nie verschoben.

In Werbemails mit `List-Unsubscribe` schützen allgemeine und Handelswörter nur dann nicht mehr, wenn
der Betreff eindeutig Werbung ist (ein `%`, ein Preis, „gratis“, „oferta“ ...). Rechnungen, Zahlungen,
Kartenbelastungen, Termine, Ergebnisse, Tickets, Steuern, Sicherheitshinweise und Antworten bleiben
geschützt.

Ein Abonnement ist eine Gruppe, und Stapel enden zwischen Absendern. `plan --senders N` plant nur die N
Abonnements mit den meisten bearbeitbaren Nachrichten. CleanYourMail nutzt Trash nie; Spam, der schon in
Junk liegt, bleibt dort, und da Anbieter Junk nach eigenem Zeitplan leeren, funktioniert Undo für Spam nur
bis dahin. Neue Konfigurationen nennen den Ordner für Kaltakquise `Outreach` (`Comerciales` mit
`init --lang es`); bestehende behalten ihre Namen.

`apply` prüft vor dem Verschieben erneut, ob jede Nachricht geschützt ist. Exportierte Regeln enthalten
nie einen Absender, der auch geschützte Mail hat. Ein `mailto:`-Abmelden prüft alle Empfänger.
`--redact` maskiert jede Adresse in allen Ausgaben. `undo` ohne `--run` stellt den letzten Lauf wieder
her, der Mail verschoben hat, und nennt ihn; Message-IDs mit Nicht-ASCII-Zeichen werden mit
`CHARSET UTF-8` gesucht oder abgelehnt. Ein 404/410 bei One-Click-Abmeldung zählt als Fehler.

## Gmail, Labels und Archivmodus

Gmail hat Labels, keine Ordner. `CleanYourMail/Newsletters` ist ein verschachteltes Label. Der
Archivmodus entfernt das `\Inbox`-Label mit `X-GM-LABELS`; die Nachricht bleibt in All Mail. `undo`
findet sie über `X-GM-MSGID` (oder Message-ID) und fügt `\Inbox` wieder hinzu.

Bei anderen Anbietern verschiebt der Archivmodus Nachrichten in den `\Archive`- oder `\All`-Ordner des
Servers. Wenn der Server keinen davon anbietet, verweigert die CLI statt zu raten.

## Serverseitige Regeln

```bash
python tools/mail.py rules --format gmail --out gmail-filters.xml
python tools/mail.py rules --format sieve --out cleanyourmail.sieve
```

Filter betreffen **nur neue Mail**. Sie verschieben keine bestehenden Nachrichten. Gmail: erst die
Labels anlegen, dann das XML unter Settings → Filters → Import importieren. Sieve: Skript prüfen und
über die Anbieter-Oberfläche hochladen. Der Exporter schließt geschützte, transaktionale, private und
Spam-Absender aus.

## Tests

```bash
python -m unittest discover -s tests -v
```

Die Suite nutzt einen In-Process-Fake-IMAP-Server; sie braucht kein echtes Postfach und kein Netzwerk.
Sie deckt Klassifizierung, Parsing, Planung, Store/Journal, Konfiguration, URL-Sicherheit,
Gmail-Archiv/Undo, Verweigerungen ohne MOVE und ohne UIDPLUS, CLI-Flows und das Skill-Dokument ab.

## Dokumentation

- [SKILL.md](skills/cleanyourmail/SKILL.md) — Agentenprozedur und Sicherheitsregeln.
- [PROMPT.md](PROMPT.md) / [PROMPT.es.md](PROMPT.es.md) — kurze Prompts für Agenten ohne Skills.
- [docs/SAFETY.md](docs/SAFETY.md) — geschützte Mail, Undo, Löschpolitik, Prompt Injection.
- [docs/PROVIDERS.md](docs/PROVIDERS.md) — Gmail, Microsoft, Yahoo, iCloud, Fastmail, Proton, custom.
- [docs/UNSUBSCRIBE.md](docs/UNSUBSCRIBE.md) — RFC 8058, mailto, manuelle Links, SSRF-Schutz.
- [docs/FOLDERS.md](docs/FOLDERS.md) — Taxonomie, Gmail-Labels, Archivmodus, Regeln.
- [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) — Auth, IMAP, Ordner, Limits, Undo.
- [docs/FAQ.md](docs/FAQ.md) — die häufigsten Fragen.
- [CONTRIBUTING.md](CONTRIBUTING.md) — Entwicklung, Tests und Sicherheitsinvarianten.
- [Website](https://github.com/jparedesDS/cleanyourmail-web) — die statische Landingpage.

## Mitwirken

Lies [CONTRIBUTING.md](CONTRIBUTING.md) und [AGENTS.md](AGENTS.md). Die Suite muss ohne echtes Postfach
laufen; nutze `tests/fakeimap.py`. Füge keine dauerhafte Löschung, Body-Lesen, Google OAuth, Telemetrie
oder globales EXPUNGE hinzu. Die Microsoft-Anmeldung ist auf den Device-Code-Flow in
`tools/oauth_ms.py` beschränkt; füge nie ein Client Secret hinzu.

## Lizenz

MIT. Siehe [LICENSE](LICENSE).

## Sprachen

[English](README.md) · [Español](README.es.md) · [Português (BR)](README.pt-BR.md) ·
[Français](README.fr.md) · [Deutsch](README.de.md) · [Italiano](README.it.md) ·
[日本語](README.ja.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) ·
[한국어](README.ko.md)
