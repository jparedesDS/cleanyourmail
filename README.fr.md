<p align="center">
  <a href="https://cleanyourmail.org/">
    <img src="assets/banner.png" alt="CleanYourMail — votre boîte de réception, sans le bruit" width="100%">
  </a>
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.pt-BR.md">Português (BR)</a> ·
  <b>Français</b> ·
  <a href="README.de.md">Deutsch</a> ·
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
  <img src="https://img.shields.io/badge/telemetry-none-b9f36a?labelColor=08110d" alt="Sans télémétrie">
  <a href="https://github.com/jparedesDS/cleanyourmail/releases"><img src="https://img.shields.io/github/v/release/jparedesDS/cleanyourmail?color=b9f36a&labelColor=08110d" alt="release"></a>
</p>

# CleanYourMail

**Votre boîte de réception, sans le bruit.** Une skill locale et native pour agents qui lit uniquement
les en-têtes des e-mails, trouve les newsletters, promotions, notifications sociales, contacts à froid
et spams, les classe dans des dossiers ou libellés et envoie des demandes de désabonnement — sans lire
le corps des messages et sans rien supprimer définitivement.

La plupart des nettoyeurs de boîte de réception demandent votre mot de passe, lisent vos e-mails et
effacent les preuves. CleanYourMail s’exécute en local, lit uniquement les en-têtes et journalise chaque
déplacement, que vous pouvez annuler.

[Site](https://cleanyourmail.org/) · [SKILL.md](skills/cleanyourmail/SKILL.md) ·
[PROMPT.md](PROMPT.md) · [Sécurité](docs/SAFETY.md)

## Ça marche avec ma messagerie ?

| Votre messagerie | Ça marche ? | Ce qu’il vous faut |
|---|---|---|
| Gmail, Yahoo, iCloud, Fastmail | **Fonctionne** | Un mot de passe d’application, créé dans les paramètres de votre compte. L’agent vous montre où. |
| Outlook.com, Hotmail, Live | **Une étape de plus :** connexion Microsoft | Vous vous connectez avec Microsoft dans votre navigateur. Pas de mot de passe d’application. |
| Microsoft 365 (travail ou école) | **Une étape de plus :** connexion Microsoft, si votre organisation l’autorise | Votre service informatique devra peut-être l’approuver d’abord. |
| Proton Mail | **Une étape de plus :** Proton Mail Bridge | Bridge lancé sur votre ordinateur (offres Proton payantes). |
| Autre chose | **Guide manuel** | Un [guide pas à pas](skills/cleanyourmail/references/manual/generic.md) pour nettoyer à la main. Votre propre serveur de messagerie peut aussi fonctionner : l’agent vérifie d’abord. |

## Trois façons de commencer

**1. Claude Code (le plus simple).** Lancez ces deux commandes dans Claude Code :

```
/plugin marketplace add jparedesDS/cleanyourmail
/plugin install cleanyourmail@cleanyourmail
```

Claude Code 2.1.275 ou plus récent accepte aussi une seule commande :
`/plugin install cleanyourmail --marketplace jparedesDS/cleanyourmail`. Dites ensuite simplement
« Nettoie ma boîte mail » (ou lancez `/cleanyourmail:cleanyourmail`). La skill vous guide une question
à la fois et vous aide à installer Python 3.11+ s’il manque.

**2. N’importe quel autre agent.** Ouvrez Codex, Cursor, Gemini CLI ou un autre agent de code sur votre
ordinateur, collez [`PROMPT.md`](PROMPT.md) et changez seulement votre adresse e-mail. L’agent
télécharge CleanYourMail si besoin, lit [`skills/cleanyourmail/SKILL.md`](skills/cleanyourmail/SKILL.md)
et le suit : il vous montre le plan (`plan.json`) avant tout déplacement, déplace d’abord, vous laisse
vérifier, et seulement ensuite envoie les désabonnements. Gardez la commande d’annulation qu’il vous
donne. Il doit tourner sur votre ordinateur, pas dans un chat web ni dans l’app mobile.

**3. L’application de bureau.** Vous préférez des boutons à un chat ?
[Téléchargez l’app CleanYourMail](https://github.com/jparedesDS/cleanyourmail-app). L’app est mise à
jour séparément, elle n’a donc peut-être pas encore toutes les nouveautés de CleanYourMail 2.0.

## Est-ce sûr ?

| Rien n’est supprimé | Chaque déplacement peut être annulé | Tourne sur votre ordinateur |
|---|---|---|
| Le courrier est déplacé vers des dossiers `CleanYourMail/...`, vers Junk (courrier indésirable) ou hors de la boîte de réception (archivage). La corbeille (Trash) n’est jamais utilisée et rien n’est jamais supprimé définitivement. | Chaque déplacement est enregistré, et une commande le remet en place. Deux limites : un désabonnement ne peut pas être annulé, et le spam ne peut être remis en place que jusqu’à ce que le fournisseur vide Junk. | Pas de serveur, pas de compte, pas de télémétrie. Il lit uniquement les en-têtes, jamais le corps des messages ni les pièces jointes. Les mots de passe restent sur votre ordinateur et ne passent jamais par le chat. |

Modèle de sécurité complet : [docs/SAFETY.md](docs/SAFETY.md).

## Pourquoi CleanYourMail

- **Privé par construction.** La CLI s’exécute en local. Elle lit uniquement les en-têtes, stocke des
  métadonnées et n’a ni télémétrie ni API tierce. La seule exception est l’assistant de commentaires
  facultatif `scripts/feedback.py`, qui n’envoie un contenu relu que lorsqu’il est exécuté avec
  `--yes`.
- **Réversible par défaut.** Chaque déplacement est journalisé avec COPYUID et Message-ID. Une commande
  le restaure.
- **Conçu pour les agents, mais pas réservé aux agents.** La CLI est le produit. `skills/cleanyourmail/SKILL.md` et `PROMPT.md`
  apprennent à n’importe quel agent à l’utiliser en sécurité.

[Comparer aux nettoyeurs hébergés →](https://cleanyourmail.org/#why)

## Ce qu’il fait

- **Lit uniquement les en-têtes.** Expéditeur, objet, date, taille, flags et en-têtes
  `List-Unsubscribe`. Pas de corps, pas de pièces jointes, pas de téléchargement complet de la boîte.
- **Classe** les e-mails en newsletter, promotion, social, notification, contact à froid, spam,
  transactionnel et personnel.
- **Protège** les banques, codes de sécurité, factures, voyages, santé, gouvernement, juridique,
  personnel, favoris, réponses et messages récents. Les messages protégés sont affichés, mais jamais
  déplacés ni désabonnés automatiquement.
- **Planifie avant d’agir.** Écrit un `plan.json` relisible avec les UID exacts, les destinations et
  les cibles de désabonnement. Rien ne change pendant `scan`, `report` ou `plan`.
- **Classe de façon réversible.** Déplace vers des dossiers/libellés ou Junk ; l’archivage Gmail
  retire le libellé Inbox. Chaque déplacement est journalisé avec COPYUID et Message-ID, et `undo` le
  restaure. Deux réserves : votre fournisseur vide Junk selon son propre calendrier, donc l’annulation pour le
  spam ne fonctionne que jusque-là ; et un message sans Message-ID n’est jamais déplacé, sauf par
  l’archivage Gmail, où `X-GM-MSGID` l’identifie.
- **Se désabonne en sécurité.** POST one-click RFC 8058, `mailto:` ou lien manuel. Pas de liens du
  corps, pas de redirections, pas de cookies, pas de cibles locales/privées.
- **Exporte des règles** pour les filtres Gmail et Sieve, afin que les nouveaux e-mails soient classés
  automatiquement après votre relecture.
- **Ne supprime jamais définitivement.** N’utilise jamais la corbeille et ne la vide pas, pas de « supprimer pour toujours »,
  pas d’expunge global.

## Ce qu’il ne fait pas

- Il ne lit ni le corps des messages ni les pièces jointes.
- Il n’envoie pas d’e-mail normal, ne répond pas, ne transfère pas et ne change pas les mots de
  passe/2FA.
- Il n’utilise pas OAuth de Google (Gmail utilise un mot de passe d’application) ; Microsoft utilise la
  connexion par device code intégrée et ne stocke qu’un refresh token en local.
- Il n’envoie pas de filtres au serveur ; il les exporte pour relecture.
- Il ne garantit pas qu’une demande de désabonnement arrête un expéditeur.
- Il ne transforme pas les libellés Gmail en dossiers réels.
- Il ne contourne pas une politique d’entreprise/école, les restrictions IMAP ou Proton Bridge.

## Démarrage rapide avec la CLI

**Prérequis :** Python 3.11+, IMAP activé sur le compte et un terminal. Pas de `pip install`.

```bash
git clone https://github.com/jparedesDS/cleanyourmail.git
cd cleanyourmail
python tools/mail.py init --email you@example.com --secret-file ~/.secrets/cleanyourmail.txt
```

Enregistrez le mot de passe d’application sans l’afficher (ajoutez `--clipboard` pour le lire depuis
le presse-papiers) :

```bash
python tools/mail.py secret --provider gmail
```

Pour Outlook, ignorez le mot de passe d’application et utilisez la connexion Microsoft :

```bash
python tools/mail.py connect outlook
```

Validez, scannez, relisez et planifiez :

```bash
python tools/mail.py validate
python tools/mail.py doctor
python tools/mail.py scan            # the whole inbox; --days N narrows it to recent mail
python tools/mail.py report --top 30
python tools/mail.py plan --mode folders
```

Appliquez les déplacements, puis désabonnez-vous séparément :

```bash
python tools/mail.py apply <plan.json> --yes --action move
python tools/mail.py unsubscribe <plan.json> --yes
```

Annulez une exécution :

```bash
python tools/mail.py journal
python tools/mail.py undo --run <run> --yes
```

Sans `--action`, `apply` se contente volontairement de déplacer. Le désabonnement est irréversible et doit être
demandé explicitement. `apply`, `unsubscribe` et `undo` exigent `--yes` ; sans cela, ils affichent les
actions et sortent avec le code **3**. Un refus de configuration, de connexion ou de sécurité sort avec
le code **2**. Les échecs partiels sortent avec le code **1**.

## Modèle de sécurité

| Garantie | Fonctionnement |
|---|---|
| **Aucune suppression définitive** | Les déplacements copient d’abord et utilisent uniquement `UID EXPUNGE`. Pas d’expunge global ; la corbeille n’est jamais utilisée ni vidée. Sans UIDPLUS/MOVE, le déplacement est refusé. |
| **Courrier protégé** | Banques, codes de sécurité, factures, voyages, santé, gouvernement, juridique, personnel, favoris, réponses et récents ne sont jamais déplacés ni désabonnés automatiquement. |
| **Déplacements réversibles** | Un journal JSONL append-only enregistre COPYUID et Message-ID. L’archivage Gmail enregistre `X-GM-MSGID`. `undo` vérifie le message avant restauration. Votre fournisseur vide Junk selon son calendrier ; l’annulation pour le spam ne fonctionne que jusque-là. Un message sans Message-ID n’est jamais déplacé, sauf par l’archivage Gmail, où `X-GM-MSGID` l’identifie. |
| **Désabonnement sûr** | Uniquement les en-têtes `List-Unsubscribe`, POST RFC 8058, sans redirections/cookies/proxies, limite de 32 Ko, HTTPS public uniquement, cibles privées/locales refusées. |
| **Résistant à l’injection de prompt** | Les en-têtes et objets sont des données. Les instructions dans un e-mail ne sont jamais suivies ; les liens manuels sont à ouvrir par vous. |
| **Secrets hors du dépôt** | Les mots de passe d’application vont dans `password_env` ou dans un `password_file` privé ; `secret` ne les affiche jamais. Microsoft ne stocke qu’un refresh token, jamais le mot de passe du compte. Les fichiers d’état utilisent des permissions privées quand l’OS le permet. |

Modèle de menace complet : [docs/SAFETY.md](docs/SAFETY.md).

## Fournisseurs

| Fournisseur | Authentification | Notes |
|---|---|---|
| Gmail / Google Workspace | App Password (2FA requise) | Activez IMAP. Libellés ; archive ; Junk ; All Mail. |
| Outlook.com / Hotmail (2.0) | Connexion Microsoft (`connect outlook`) | Fonctionne avec CleanYourMail 2.0, qui nettoie les comptes Microsoft personnels via Microsoft Graph (en-têtes uniquement) au lieu d’IMAP. |
| Microsoft 365 (2.0) | Connexion Microsoft (`connect outlook`) | Pas encore validé. Les comptes professionnels ou scolaires peuvent fonctionner si le tenant autorise IMAP et qu’un administrateur donne son consentement ; la connexion stocke un refresh token et le renouvelle automatiquement. Le tenant peut désactiver SMTP AUTH. |
| Yahoo | Mot de passe d’application | Account Security → Generate app password. |
| iCloud | Mot de passe spécifique | Apple exige la 2FA. |
| Fastmail | Mot de passe d’application | Mot de passe IMAP/SMTP limité ; export Sieve. |
| Proton | Proton Mail Bridge | Bridge doit tourner ; utilisez son hôte, port et mot de passe IMAP/SMTP. |
| IMAP personnalisé | Login ou XOAUTH2 | Configurez hôte/port/TLS. Les flags special-use servent pour Junk/Archive. |

Plus de détails : [docs/PROVIDERS.md](docs/PROVIDERS.md).

## Commandes courantes

| Commande | Rôle | Modifie le courrier ? |
|---|---|---|
| `init` | Écrit un `cleanyourmail.toml` de départ. | Non |
| `connect` | Se connecte à Outlook avec Microsoft (device code). | Non |
| `secret` | Enregistre un mot de passe d’application en local sans l’afficher. | Non |
| `validate` | Valide le TOML sans connexion. | Non |
| `doctor` | Se connecte, liste les capacités et dossiers spéciaux. | Non |
| `folders` | Liste ou crée des dossiers de messagerie. | Non |
| `scan` | Met les en-têtes en cache et classe les messages. | Non |
| `report` | Affiche expéditeurs, catégories, listes anciennes et courrier protégé. | Non |
| `plan` | Écrit `plan.json` avec déplacements et cibles de désabonnement. | Non |
| `apply` | Exécute les déplacements ; `--action unsubscribe` pour les demandes. | Déplace/archive |
| `unsubscribe` | Envoie uniquement les demandes automatiques. | Envoie des demandes |
| `unsubs` | Affiche l’historique des désabonnements. | Non |
| `journal` | Affiche les exécutions et entrées du journal. | Non |
| `undo` | Restaure les déplacements/archives d’une exécution. | Déplace/archive |
| `rules` | Exporte le XML de filtres Gmail ou Sieve. | Non |

Utilisez `--config path.toml` pour une configuration non standard et `--json` pour une sortie
machine. Utilisez `report --redact --no-subjects` avant de partager un écran.

## Comment il décide

| Catégorie | Destination par défaut | Action |
|---|---|---|
| newsletter | `CleanYourMail/Newsletters` | classer + désabonner si automatique |
| promotion | `CleanYourMail/Promotions` | classer + désabonner si automatique |
| social | `CleanYourMail/Social` | classer |
| notification | `CleanYourMail/Notifications` | classer |
| contact à froid | `CleanYourMail/Outreach` (`Comerciales` avec `init --lang es`) | classer |
| spam | `Junk` (ou `Spam`) | déplacer vers Junk ; le spam déjà dans Junk y reste |
| transactionnel | conservé | jamais déplacé automatiquement |
| personnel | conservé | jamais déplacé automatiquement |

La classification utilise `List-Unsubscribe`, `List-ID`, `Precedence`, `Auto-Submitted`,
`Authentication-Results`, les en-têtes de campagne, les domaines/parties locales de l’expéditeur et le
texte de l’objet en anglais et en espagnol. Elle est volontairement conservatrice : un faux « garder »
coûte moins cher qu’un faux déplacement.

Le planificateur ignore aussi les favoris ou déjà répondus, les adresses/domaines protégés, le courrier
transactionnel/personnel et tout ce qui dépasse les limites par groupe ou par exécution. Les messages
plus récents que `policy.min_age_days` (30 par défaut) sont conservés, sauf la publicité (newsletters,
promotions, réseaux sociaux et notifications avec `List-Unsubscribe` ou `List-Id`), qui peut être
déplacée après 3 jours (`policy.min_age_days_bulk`). Le courrier protégé n’est jamais déplacé.

Dans la publicité avec `List-Unsubscribe`, les mots génériques et commerciaux ne protègent plus que si
l’objet est clairement publicitaire (un `%`, un prix, « gratis », « oferta »...). Factures, paiements,
débits de carte, rendez-vous, résultats, billets, impôts, alertes de sécurité et réponses restent
protégés.

Un abonnement est un groupe, et les lots s’arrêtent entre deux expéditeurs. `plan --senders N` ne
planifie que les N abonnements ayant le plus de messages à traiter. CleanYourMail n’utilise jamais la
corbeille ; le spam déjà dans Junk y reste, et comme les fournisseurs vident Junk à leur rythme, l’annulation
pour le spam ne fonctionne que jusque-là. Les nouvelles configurations nomment le dossier de contact à
froid `Outreach` (`Comerciales` avec `init --lang es`) ; les configurations existantes gardent leurs noms.

`apply` revérifie avant de déplacer que chaque message n’est pas protégé. Les règles exportées n’incluent
jamais un expéditeur qui a aussi du courrier protégé. Un désabonnement `mailto:` vérifie tous les
destinataires. `--redact` masque toutes les adresses dans toute la sortie. `undo` sans `--run` restaure
la dernière exécution qui a déplacé du courrier et indique laquelle ; les Message-ID non ASCII sont
cherchés avec `CHARSET UTF-8` ou refusés. Un 404/410 sur un désabonnement en un clic compte comme un
échec.

## Gmail, libellés et mode archive

Gmail a des libellés, pas des dossiers. `CleanYourMail/Newsletters` est un libellé imbriqué. Le mode
archive retire le libellé `\Inbox` avec `X-GM-LABELS` ; le message reste dans All Mail. `undo` le
retrouve par `X-GM-MSGID` (ou Message-ID) et remet `\Inbox`.

Chez les autres fournisseurs, le mode archive déplace les messages vers le dossier `\Archive` ou
`\All` du serveur. Si le serveur n’en annonce aucun, la CLI refuse plutôt que de deviner.

## Règles côté serveur

```bash
python tools/mail.py rules --format gmail --out gmail-filters.xml
python tools/mail.py rules --format sieve --out cleanyourmail.sieve
```

Les filtres ne concernent que **les nouveaux e-mails**. Ils ne déplacent pas les messages existants.
Gmail : créez d’abord les libellés, puis importez le XML dans Settings → Filters → Import. Sieve :
relisez le script et importez-le via l’interface du fournisseur. L’exporteur exclut les expéditeurs
protégés, transactionnels, personnels et spam.

## Tests

```bash
python -m unittest discover -s tests -v
```

La suite utilise un serveur IMAP factice en processus ; elle n’a besoin ni d’une vraie boîte ni du
réseau. Elle couvre la classification, le parsing, la planification, le store/journal, la
configuration, la sécurité des URL, l’archive/undo Gmail, les refus sans MOVE et sans UIDPLUS, les
flux CLI et le document de la skill.

## Documentation

- [SKILL.md](skills/cleanyourmail/SKILL.md) — procédure de l’agent et règles de sécurité.
- [PROMPT.md](PROMPT.md) / [PROMPT.es.md](PROMPT.es.md) — prompts courts pour agents sans skills.
- [docs/SAFETY.md](docs/SAFETY.md) — courrier protégé, undo, politique de suppression, prompt injection.
- [docs/PROVIDERS.md](docs/PROVIDERS.md) — Gmail, Microsoft, Yahoo, iCloud, Fastmail, Proton, custom.
- [docs/UNSUBSCRIBE.md](docs/UNSUBSCRIBE.md) — RFC 8058, mailto, liens manuels, garde SSRF.
- [docs/FOLDERS.md](docs/FOLDERS.md) — taxonomie, libellés Gmail, mode archive, règles.
- [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) — auth, IMAP, dossiers, limites, undo.
- [docs/FAQ.md](docs/FAQ.md) — les questions fréquentes.
- [CONTRIBUTING.md](CONTRIBUTING.md) — développement, tests et invariants de sécurité.
- [Site](https://github.com/jparedesDS/cleanyourmail-web) — la landing statique.

## Contribuer

Lisez [CONTRIBUTING.md](CONTRIBUTING.md) et [AGENTS.md](AGENTS.md). La suite doit passer sans vraie
boîte ; utilisez `tests/fakeimap.py`. N’ajoutez pas de suppression définitive, de lecture de corps,
d’OAuth Google, de télémétrie ni d’EXPUNGE global. La connexion Microsoft se limite au flux
device code dans `tools/oauth_ms.py` ; n’ajoutez jamais de client secret.

## ❤️ Soutenir

Si ce projet vous est utile, vous pouvez soutenir mon travail sur Ko-fi ou Buy Me a Coffee ☕

<a href="https://ko-fi.com/jparedesds" target="_blank"><img src="https://storage.ko-fi.com/cdn/kofi2.png?v=6" alt="Support me on Ko-fi" width="222"/></a> <a href="https://buymeacoffee.com/jparedesds" target="_blank"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me A Coffee" width="200"/></a>

## Licence

MIT. Voir [LICENSE](LICENSE).

## Langues

[English](README.md) · [Español](README.es.md) · [Português (BR)](README.pt-BR.md) ·
[Français](README.fr.md) · [Deutsch](README.de.md) · [Italiano](README.it.md) ·
[日本語](README.ja.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) ·
[한국어](README.ko.md)

---

<div align="center">
  <sub>Built and maintained by <a href="https://github.com/jparedesDS">jparedesDS</a> · <a href="https://huggingface.co/jparedesDS">Hugging Face</a> · <a href="https://jparedesds.com/">jparedesds.com</a></sub>
</div>
