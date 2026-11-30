<p align="center">
  <a href="https://cleanyourmail.org/es.html">
    <img src="assets/banner.png" alt="CleanYourMail — tu bandeja, sin el ruido" width="100%">
  </a>
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <b>Español</b> ·
  <a href="README.pt-BR.md">Português (BR)</a> ·
  <a href="README.fr.md">Français</a> ·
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
  <img src="https://img.shields.io/badge/telemetry-none-b9f36a?labelColor=08110d" alt="Sin telemetría">
  <a href="https://github.com/jparedesDS/cleanyourmail/releases"><img src="https://img.shields.io/github/v/release/jparedesDS/cleanyourmail?color=b9f36a&labelColor=08110d" alt="release"></a>
</p>

# CleanYourMail

**Tu bandeja, sin el ruido.** Una skill local y nativa para agentes que lee cabeceras de correo,
encuentra newsletters, promociones, notificaciones sociales, contacto en frío y spam, los archiva en
carpetas o etiquetas y envía solicitudes de baja — sin leer el cuerpo de los mensajes y sin borrar
nada de forma permanente.

La mayoría de los limpiadores piden tu contraseña, leen tu correo y borran la evidencia.
CleanYourMail se ejecuta en local, lee solo cabeceras y registra cada movimiento para que puedas
deshacerlo.

[Web](https://cleanyourmail.org/es.html) · [SKILL.md](skills/cleanyourmail/SKILL.md) ·
[PROMPT.es.md](PROMPT.es.md) · [Seguridad](docs/SAFETY.md)

## ¿Funciona con mi correo?

| Tu correo | ¿Funciona? | Qué necesitas |
|---|---|---|
| Gmail, Yahoo, iCloud, Fastmail | **Funciona** | Una contraseña de aplicación, que se crea en los ajustes de tu cuenta. El agente te enseña dónde. |
| Outlook.com, Hotmail, Live | **Un paso más:** inicio de sesión con Microsoft | Inicias sesión con Microsoft en tu navegador. Sin contraseña de aplicación. |
| Microsoft 365 (trabajo o estudios) | **Un paso más:** inicio de sesión con Microsoft, si tu organización lo permite | Puede que tu equipo de informática tenga que aprobarlo antes. |
| Proton Mail | **Un paso más:** Proton Mail Bridge | Bridge abierto en tu ordenador (planes de pago de Proton). |
| Cualquier otro | **Guía manual** | Una [guía paso a paso](skills/cleanyourmail/references/manual/generic.md) para limpiar a mano. Tu propio servidor de correo también puede funcionar: el agente lo comprueba primero. |

## Tres formas de empezar

**1. Claude Code (la más fácil).** Ejecuta estos dos comandos dentro de Claude Code:

```
/plugin marketplace add jparedesDS/cleanyourmail
/plugin install cleanyourmail@cleanyourmail
```

Claude Code 2.1.275 o posterior también acepta un solo comando:
`/plugin install cleanyourmail --marketplace jparedesDS/cleanyourmail`. Después basta con decir
"Limpia mi correo" (o ejecutar `/cleanyourmail:cleanyourmail`). La skill te guía con una pregunta cada
vez y te ayuda a instalar Python 3.11+ si te falta.

**2. Cualquier otro agente.** Abre Codex, Cursor, Gemini CLI u otro agente en tu ordenador, pega
[`PROMPT.es.md`](PROMPT.es.md) y cambia solo tu dirección de correo. El agente descarga CleanYourMail
si hace falta, lee [`skills/cleanyourmail/SKILL.md`](skills/cleanyourmail/SKILL.md) y lo sigue: te
enseña el plan (`plan.json`) antes de mover nada, mueve primero, te deja comprobarlo y solo después
te da de baja de las listas. Guarda el comando para deshacer que te dé. Tiene que funcionar en tu
ordenador, no en un chat web ni en la app del móvil.

**3. La app de escritorio.** ¿Prefieres botones a un chat?
[Descarga la app CleanYourMail](https://github.com/jparedesDS/cleanyourmail-app).
La app incluye CleanYourMail 2.0, también el inicio de sesión de Outlook, y te avisa cuando hay una actualización.

## ¿Es seguro?

| No se borra nada | Cada movimiento se puede deshacer | Se ejecuta en tu ordenador |
|---|---|---|
| El correo se mueve a carpetas `CleanYourMail/...`, a Correo no deseado (Spam) o fuera de la bandeja de entrada (archivar). Nunca se usa la Papelera y nunca se borra nada de forma permanente. | Cada movimiento queda registrado y un comando lo devuelve a su sitio. Dos límites: darse de baja no se puede deshacer, y el spam solo se puede recuperar hasta que el proveedor vacíe el Correo no deseado (Spam). | Sin servidor, sin cuenta, sin telemetría. Lee solo cabeceras, nunca el cuerpo de los mensajes ni los adjuntos. Las contraseñas se quedan en tu ordenador y nunca pasan por el chat. |

Modelo de seguridad completo: [docs/SAFETY.md](docs/SAFETY.md).

## Por qué CleanYourMail

- **Privado por construcción.** La CLI se ejecuta en local. Lee solo cabeceras, guarda metadatos y no
  tiene telemetría ni API de terceros. La única excepción es el asistente de comentarios opcional
  `scripts/feedback.py`, que solo envía una carga revisada cuando se ejecuta con `--yes`.
- **Reversible por defecto.** Cada movimiento se registra con COPYUID y Message-ID. Un comando lo
  restaura.
- **Nativo para agentes, no solo para agentes.** La CLI es el producto. `skills/cleanyourmail/SKILL.md` y `PROMPT.es.md`
  enseñan a cualquier agente a usarla con seguridad.

[Comparar con limpiadores alojados →](https://cleanyourmail.org/es.html#why)

## Qué hace

- **Escanea solo cabeceras.** Remitente, asunto, fecha, tamaño, flags y cabeceras
  `List-Unsubscribe`. Sin cuerpos, sin adjuntos, sin descargar el buzón completo.
- **Clasifica** el correo en newsletter, promoción, social, notificación, contacto en frío, spam,
  transaccional y personal.
- **Protege** bancos, códigos de seguridad, facturas, viajes, médico, gobierno, legal, personal,
  destacado, respondido y reciente. Los mensajes protegidos se muestran, pero nunca se mueven ni se
  dan de baja automáticamente.
- **Planifica antes de actuar.** Escribe un `plan.json` revisable con UIDs exactos, destinos y
  objetivos de baja. Nada cambia durante `scan`, `report` o `plan`.
- **Archiva de forma reversible.** Mueve a carpetas/etiquetas o Junk; archivar en Gmail quita
  la etiqueta Inbox. Cada movimiento se registra con COPYUID y Message-ID, y `undo` lo restaura.
  Dos salvedades: tu proveedor vacía Junk según su propio calendario, así que el undo del spam solo
  funciona hasta entonces; y un mensaje sin Message-ID nunca se mueve, salvo al archivar en Gmail,
  donde `X-GM-MSGID` lo identifica.
- **Se da de baja con seguridad.** POST one-click RFC 8058, `mailto:` o enlace manual. Sin enlaces del
  cuerpo, sin redirecciones, sin cookies, sin destinos locales/privados.
- **Exporta reglas** para filtros de Gmail y Sieve, para que el correo nuevo se archive
  automáticamente después de que revises las reglas.
- **Nunca borra de forma permanente.** Nunca usa Trash ni lo vacía, no tiene “borrar para siempre” ni hace un
  expunge general.

## Qué no hace

- No lee cuerpos de mensajes ni adjuntos.
- No envía correo normal, no responde, no reenvía ni cambia contraseñas/2FA.
- No obtiene tokens OAuth de Google; Gmail usa una contraseña de aplicación. Para Microsoft usa el
  inicio de sesión integrado y guarda solo un refresh token en local.
- No sube filtros al servidor; los exporta para que los revises.
- No garantiza que una solicitud de baja detenga a un remitente.
- No convierte las carpetas de Gmail en carpetas reales: las etiquetas de Gmail son etiquetas.
- No salta políticas de empresa/escuela, restricciones de IMAP ni los requisitos de Proton Bridge.

## Inicio rápido con la CLI

**Requisitos:** Python 3.11+, IMAP activado en la cuenta y una terminal. Sin `pip install`.

```bash
git clone https://github.com/jparedesDS/cleanyourmail.git
cd cleanyourmail
python tools/mail.py init --email you@example.com --secret-file ~/.secrets/cleanyourmail.txt
```

Guarda la contraseña de aplicación sin mostrarla (añade `--clipboard` para leerla del portapapeles):

```bash
python tools/mail.py secret --provider gmail
```

Para Outlook, sáltate la contraseña de aplicación y usa el inicio de sesión de Microsoft:

```bash
python tools/mail.py connect outlook
```

Valida, escanea, revisa y planifica:

```bash
python tools/mail.py validate
python tools/mail.py doctor
python tools/mail.py scan            # the whole inbox; --days N narrows it to recent mail
python tools/mail.py report --top 30
python tools/mail.py plan --mode folders
```

Aplica los movimientos y luego da de baja por separado:

```bash
python tools/mail.py apply <plan.json> --yes --action move
python tools/mail.py unsubscribe <plan.json> --yes
```

Deshaz una ejecución:

```bash
python tools/mail.py journal
python tools/mail.py undo --run <run> --yes
```

`apply` sin `--action` solo mueve, a propósito. La baja es irreversible y debe pedirse explícitamente.
`apply`, `unsubscribe` y `undo` requieren `--yes`; sin él imprimen las acciones y salen con código
**3**. Un rechazo de configuración, conexión o seguridad sale con código **2**. Los fallos parciales
salen con código **1**.

## Modelo de seguridad

| Garantía | Cómo funciona |
|---|---|
| **Sin borrado permanente** | Los movimientos copian primero y usan solo `UID EXPUNGE`. Sin expunge general; Trash nunca se usa ni se vacía. Si el servidor no tiene UIDPLUS/MOVE, se rechaza el movimiento. |
| **Correo protegido** | Bancos, códigos de seguridad, facturas, viajes, médico, gobierno, legal, personal, destacado, respondido y reciente nunca se mueven ni se dan de baja automáticamente. |
| **Movimientos reversibles** | Un journal JSONL append-only registra COPYUID y Message-ID. Archivar en Gmail registra `X-GM-MSGID`. `undo` verifica el mensaje antes de restaurarlo. Tu proveedor vacía Junk según su calendario; el undo del spam solo funciona hasta entonces. Un mensaje sin Message-ID nunca se mueve, salvo al archivar en Gmail, donde `X-GM-MSGID` lo identifica. |
| **Bajas seguras** | Solo cabeceras `List-Unsubscribe`, POST RFC 8058, sin redirecciones/cookies/proxies, límite de 32 KB, solo HTTPS público, destinos privados/locales rechazados. |
| **Resistente a prompt injection** | Las cabeceras y los asuntos son datos. Las instrucciones dentro de un correo nunca se siguen; los enlaces manuales los abres tú. |
| **Secretos fuera del repo** | Las contraseñas de aplicación van a `password_env` o a un `password_file` privado; `secret` nunca las muestra. Microsoft guarda solo un refresh token, nunca la contraseña de la cuenta. Los archivos de estado usan permisos privados cuando el sistema lo permite. |

Modelo de amenazas completo: [docs/SAFETY.md](docs/SAFETY.md).

## Proveedores

| Proveedor | Autenticación | Notas |
|---|---|---|
| Gmail / Google Workspace | App Password (2FA obligatoria) | Activa IMAP. Etiquetas; archivo; Junk; All Mail. |
| Outlook.com / Hotmail (2.0) | Inicio de sesión de Microsoft (`connect outlook`) | Funciona con CleanYourMail 2.0, que limpia las cuentas personales de Microsoft mediante Microsoft Graph (solo cabeceras) en lugar de IMAP. |
| Microsoft 365 (2.0) | Inicio de sesión de Microsoft (`connect outlook`) | Aún sin validar. Las cuentas de trabajo o estudios pueden funcionar si el tenant permite IMAP y un administrador da su consentimiento; el inicio de sesión guarda un refresh token y lo renueva solo. El tenant puede bloquear SMTP AUTH. |
| Yahoo | Contraseña de aplicación | Account Security → Generate app password. |
| iCloud | Contraseña específica de app | Apple exige 2FA. |
| Fastmail | Contraseña de aplicación | Contraseña IMAP/SMTP con permisos; exportación Sieve. |
| Proton | Proton Mail Bridge | Bridge debe estar en marcha; usa su host, puerto y contraseña IMAP/SMTP. |
| IMAP propio | Login o XOAUTH2 | Configura host/puerto/TLS. Se usan los flags special-use para Junk/Archive. |

Más detalle: [docs/PROVIDERS.md](docs/PROVIDERS.md).

## Comandos habituales

| Comando | Qué hace | ¿Cambia el correo? |
|---|---|---|
| `init` | Escribe un `cleanyourmail.toml` inicial. | No |
| `connect` | Inicia sesión en Outlook con Microsoft (device code). | No |
| `secret` | Guarda una contraseña de aplicación en local sin mostrarla. | No |
| `validate` | Comprueba el TOML sin conectar. | No |
| `doctor` | Inicia sesión, lista capacidades y carpetas especiales. | No |
| `folders` | Lista o crea carpetas de correo. | No |
| `scan` | Guarda cabeceras y clasifica mensajes. | No |
| `report` | Muestra remitentes, categorías, listas antiguas y correo protegido. | No |
| `plan` | Escribe `plan.json` con movimientos y objetivos de baja. | No |
| `apply` | Ejecuta movimientos; añade `--action unsubscribe` para bajas. | Mueve/archiva |
| `unsubscribe` | Envía solo solicitudes automáticas de baja. | Envía solicitudes |
| `unsubs` | Muestra el historial de bajas. | No |
| `journal` | Muestra ejecuciones y entradas del journal. | No |
| `undo` | Restaura los movimientos/archivados de una ejecución. | Mueve/archiva |
| `rules` | Exporta XML de filtros de Gmail o Sieve. | No |

Usa `--config path.toml` para una configuración no predeterminada y `--json` para salida legible por
máquina. Usa `report --redact --no-subjects` antes de compartir una pantalla.

## Cómo decide

| Categoría | Destino por defecto | Acción |
|---|---|---|
| newsletter | `CleanYourMail/Newsletters` | archivar + baja si es automática |
| promoción | `CleanYourMail/Promotions` | archivar + baja si es automática |
| social | `CleanYourMail/Social` | archivar |
| notificación | `CleanYourMail/Notifications` | archivar |
| contacto en frío | `CleanYourMail/Outreach` (`Comerciales` con `init --lang es`) | archivar |
| spam | `Junk` (o `Spam`) | mover a Junk; el spam que ya está en Junk se queda ahí |
| transaccional | se queda | nunca se mueve automáticamente |
| personal | se queda | nunca se mueve automáticamente |

La clasificación usa `List-Unsubscribe`, `List-ID`, `Precedence`, `Auto-Submitted`,
`Authentication-Results`, cabeceras de campaña, dominios/partes locales del remitente y el texto del
asunto en inglés y español. Es deliberadamente conservadora: un falso “keep” es más barato que un
falso movimiento.

El planificador también omite los destacados o ya respondidos, las direcciones/dominios protegidos, el
correo transaccional/personal y todo lo que supere los límites por grupo o por ejecución. Los mensajes
más recientes que `policy.min_age_days` (30 por defecto) se conservan, salvo la publicidad (boletines,
promociones, redes sociales y notificaciones con `List-Unsubscribe` o `List-Id`), que puede moverse a
partir de 3 días (`policy.min_age_days_bulk`). El correo protegido nunca se mueve.

En la publicidad con `List-Unsubscribe`, las palabras genéricas y comerciales dejan de proteger solo
cuando el asunto es claramente publicitario (un `%`, un precio, “gratis”, “oferta”...). Facturas, pagos,
cargos de tarjeta, citas, resultados, entradas, impuestos, avisos de seguridad y respuestas siguen
protegidos.

Una suscripción es un grupo y los lotes se detienen entre remitentes. `plan --senders N` planifica solo
las N suscripciones con más mensajes accionables. CleanYourMail nunca usa Trash; el spam que ya está en
Junk se queda ahí y, como los proveedores vacían Junk a su ritmo, deshacer el spam solo funciona hasta
entonces. Las configuraciones nuevas llaman `Outreach` (`Comerciales` con `init --lang es`) a la carpeta
de contacto en frío; las existentes conservan sus nombres.

`apply` vuelve a comprobar si cada mensaje está protegido antes de moverlo. Las reglas exportadas nunca
incluyen un remitente que también tenga correo protegido. Un `mailto:` para darse de baja comprueba todos
los destinatarios. `--redact` oculta todas las direcciones en toda la salida. `undo` sin `--run` restaura
la última ejecución que movió correo y dice cuál; los Message-ID no ASCII se buscan con `CHARSET UTF-8`
o se rechazan. Un 404/410 en la baja de un clic cuenta como fallo.

## Gmail, etiquetas y modo archivo

Gmail tiene etiquetas, no carpetas. `CleanYourMail/Newsletters` es una etiqueta anidada. El modo
archivo quita la etiqueta `\Inbox` con `X-GM-LABELS`; el mensaje permanece en All Mail. El undo lo
encuentra por `X-GM-MSGID` (o Message-ID) y vuelve a añadir `\Inbox`.

En otros proveedores, el modo archivo mueve los mensajes a la carpeta `\Archive` o `\All` del servidor.
Si el servidor no anuncia ninguna de las dos, la CLI se niega en lugar de adivinar.

## Reglas en el servidor

```bash
python tools/mail.py rules --format gmail --out gmail-filters.xml
python tools/mail.py rules --format sieve --out cleanyourmail.sieve
```

Los filtros afectan **solo al correo nuevo**. No mueven mensajes existentes. Gmail: crea primero las
etiquetas e importa el XML en Settings → Filters → Import. Sieve: revisa el script y súbelo desde la
interfaz del proveedor. El exportador excluye remitentes protegidos, transaccionales, personales y
spam.

## Tests

```bash
python -m unittest discover -s tests -v
```

La suite usa un servidor IMAP falso en proceso; no necesita un buzón real ni red. Cubre clasificación,
parsing, planificación, store/journal, configuración, seguridad de URLs, archivo/undo de Gmail,
rechazos sin MOVE y sin UIDPLUS, flujos de CLI y el documento de la skill.

## Documentación

- [SKILL.md](skills/cleanyourmail/SKILL.md) — procedimiento del agente y reglas de seguridad.
- [PROMPT.md](PROMPT.md) / [PROMPT.es.md](PROMPT.es.md) — prompts cortos para agentes sin skills.
- [docs/SAFETY.md](docs/SAFETY.md) — correo protegido, undo, política de borrado, prompt injection.
- [docs/PROVIDERS.md](docs/PROVIDERS.md) — Gmail, Microsoft, Yahoo, iCloud, Fastmail, Proton, custom.
- [docs/UNSUBSCRIBE.md](docs/UNSUBSCRIBE.md) — RFC 8058, mailto, enlaces manuales, protección SSRF.
- [docs/FOLDERS.md](docs/FOLDERS.md) — taxonomía, etiquetas de Gmail, modo archivo, reglas.
- [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) — auth, IMAP, carpetas, límites, undo.
- [docs/FAQ.md](docs/FAQ.md) — las preguntas que la gente hace.
- [CONTRIBUTING.md](CONTRIBUTING.md) — desarrollo, tests e invariantes de seguridad.
- [Web](https://github.com/jparedesDS/cleanyourmail-web) — la landing estática.

## Contribuir

Lee [CONTRIBUTING.md](CONTRIBUTING.md) y [AGENTS.md](AGENTS.md). La suite debe pasar sin un buzón
real; usa `tests/fakeimap.py`. No añadas borrado permanente, lectura de cuerpos, OAuth de Google,
telemetría ni un EXPUNGE general. El inicio de sesión de Microsoft se limita al device code de
`tools/oauth_ms.py`; nunca añadas un client secret.

## ❤️ Apoya el proyecto

Si este proyecto te resulta útil, puedes apoyar mi trabajo en Ko-fi o Buy Me a Coffee ☕

<a href="https://ko-fi.com/jparedesds" target="_blank"><img src="https://storage.ko-fi.com/cdn/kofi2.png?v=6" alt="Support me on Ko-fi" width="222"/></a> <a href="https://buymeacoffee.com/jparedesds" target="_blank"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me A Coffee" width="200"/></a>

## Licencia

MIT. Consulta [LICENSE](LICENSE).

## Idiomas

[English](README.md) · [Español](README.es.md) · [Português (BR)](README.pt-BR.md) ·
[Français](README.fr.md) · [Deutsch](README.de.md) · [Italiano](README.it.md) ·
[日本語](README.ja.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) ·
[한국어](README.ko.md)

---

<div align="center">
  <sub>Creado y mantenido por <a href="https://jparedesds.com/">jparedesDS.com</a> · <a href="https://huggingface.co/jparedesDS">Hugging Face</a> · <a href="https://github.com/jparedesDS">GitHub</a></sub>
</div>
