<p align="center">
  <a href="https://cleanyourmail.org/">
    <img src="assets/banner.png" alt="CleanYourMail — sua caixa de entrada, sem o ruído" width="100%">
  </a>
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.es.md">Español</a> ·
  <b>Português (BR)</b> ·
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
  <img src="https://img.shields.io/badge/telemetry-none-b9f36a?labelColor=08110d" alt="Sem telemetria">
  <a href="https://github.com/jparedesDS/cleanyourmail/releases"><img src="https://img.shields.io/github/v/release/jparedesDS/cleanyourmail?color=b9f36a&labelColor=08110d" alt="release"></a>
</p>

# CleanYourMail

**Sua caixa de entrada, sem o ruído.** Uma skill local e nativa para agentes que lê apenas cabeçalhos
de e-mail, encontra newsletters, promoções, notificações sociais, contato frio e spam, organiza em
pastas ou marcadores e envia solicitações de descadastro — sem ler o corpo das mensagens e sem excluir
nada permanentemente.

A maioria dos limpadores de caixa de entrada pede sua senha, lê seus e-mails e apaga as evidências.
O CleanYourMail roda localmente, lê apenas cabeçalhos e registra cada movimento para que você possa
desfazer.

[Site](https://cleanyourmail.org/) · [SKILL.md](skills/cleanyourmail/SKILL.md) ·
[PROMPT.md](PROMPT.md) · [Segurança](docs/SAFETY.md)

## Funciona com o meu e-mail?

| Seu e-mail | Funciona? | O que você precisa |
|---|---|---|
| Gmail, Yahoo, iCloud, Fastmail | **Funciona** | Uma senha de app, criada nas configurações da sua conta. O agente mostra onde. |
| Outlook.com, Hotmail, Live | **Um passo a mais:** login da Microsoft | Você entra com a Microsoft no seu navegador. Sem senha de app. |
| Microsoft 365 (trabalho ou escola) | **Um passo a mais:** login da Microsoft, se a sua organização permitir | Talvez a equipe de TI precise aprovar antes. |
| Proton Mail | **Um passo a mais:** Proton Mail Bridge | Bridge rodando no seu computador (planos pagos do Proton). |
| Qualquer outro | **Guia manual** | Um [guia passo a passo](skills/cleanyourmail/references/manual/generic.md) para limpar à mão. Seu próprio servidor de e-mail também pode funcionar: o agente verifica primeiro. |

## Três formas de começar

**1. Claude Code (a mais fácil).** Rode estes dois comandos dentro do Claude Code:

```
/plugin marketplace add jparedesDS/cleanyourmail
/plugin install cleanyourmail@cleanyourmail
```

O Claude Code 2.1.275 ou mais recente também aceita um único comando:
`/plugin install cleanyourmail --marketplace jparedesDS/cleanyourmail`. Depois é só dizer "Limpe meu
e-mail" (ou rodar `/cleanyourmail:cleanyourmail`). A skill guia você com uma pergunta por vez e ajuda a
instalar o Python 3.11+ se ele estiver faltando.

**2. Qualquer outro agente.** Abra o Codex, o Cursor, o Gemini CLI ou outro agente de programação no
seu computador, cole [`PROMPT.md`](PROMPT.md) e troque só o seu endereço de e-mail. O agente baixa o
CleanYourMail se precisar, lê [`skills/cleanyourmail/SKILL.md`](skills/cleanyourmail/SKILL.md) e o
segue: mostra o plano (`plan.json`) antes de mover qualquer coisa, primeiro move, deixa você conferir
e só depois faz o descadastro. Guarde o comando para desfazer que ele der. Ele precisa rodar no seu
computador, não em um chat na web nem no app do celular.

**3. O app de desktop.** Prefere botões a chat?
[Baixe o app CleanYourMail](https://github.com/jparedesDS/cleanyourmail-app). O app é atualizado
separadamente, então pode ainda não ter todos os recursos do CleanYourMail 2.0.

## É seguro?

| Nada é apagado | Cada movimentação pode ser desfeita | Roda no seu computador |
|---|---|---|
| O e-mail é movido para pastas `CleanYourMail/...`, para o Junk (a pasta de spam) ou para fora da caixa de entrada (arquivar). A Lixeira (Trash) nunca é usada e nada é apagado permanentemente. | Cada movimentação é registrada, e um comando a desfaz. Dois limites: o descadastro não pode ser desfeito, e o spam só pode ser recuperado até o provedor esvaziar o Junk. | Sem servidor, sem conta, sem telemetria. Lê apenas cabeçalhos, nunca o corpo das mensagens nem os anexos. As senhas ficam no seu computador e nunca passam pelo chat. |

Modelo de segurança completo: [docs/SAFETY.md](docs/SAFETY.md).

## Por que CleanYourMail

- **Privado por construção.** A CLI roda localmente. Lê apenas cabeçalhos, guarda metadados e não tem
  telemetria nem API de terceiros. A única exceção é o assistente de comentários opcional
  `scripts/feedback.py`, que só envia um conteúdo revisado quando executado com `--yes`.
- **Reversível por padrão.** Cada movimento é registrado com COPYUID e Message-ID. Um comando
  restaura.
- **Feito para agentes, mas não só para agentes.** A CLI é o produto. `skills/cleanyourmail/SKILL.md` e `PROMPT.md` ensinam
  qualquer agente a usá-la com segurança.

[Comparar com limpadores hospedados →](https://cleanyourmail.org/#why)

## O que ele faz

- **Lê apenas cabeçalhos.** Remetente, assunto, data, tamanho, flags e cabeçalhos
  `List-Unsubscribe`. Sem corpos, sem anexos, sem baixar a caixa inteira.
- **Classifica** os e-mails em newsletter, promoção, social, notificação, contato frio, spam,
  transacional e pessoal.
- **Protege** bancos, códigos de segurança, faturas, viagens, saúde, governo, jurídico, pessoal,
  favoritos, respondidos e recentes. Mensagens protegidas são exibidas, mas nunca movidas nem
  descadastradas automaticamente.
- **Planeja antes de agir.** Escreve um `plan.json` revisável com UIDs exatos, destinos e alvos de
  descadastro. Nada muda durante `scan`, `report` ou `plan`.
- **Organiza de forma reversível.** Move para pastas/marcadores ou para o Junk; arquivar no Gmail remove
  o marcador Inbox. Cada movimento é registrado com COPYUID e Message-ID, e `undo` restaura.
  Duas ressalvas: seu provedor esvazia o Junk no próprio cronograma, então desfazer o spam só
  funciona até lá; e uma mensagem sem Message-ID nunca é movida, exceto ao arquivar no Gmail, onde
  `X-GM-MSGID` a identifica.
- **Descadastra com segurança.** POST one-click RFC 8058, `mailto:` ou link manual. Sem links do
  corpo, sem redirecionamentos, sem cookies, sem destinos locais/privados.
- **Exporta regras** para filtros do Gmail e Sieve, para que novos e-mails sejam organizados
  automaticamente depois que você revisar as regras.
- **Nunca exclui permanentemente.** Nunca usa a Lixeira nem a esvazia, não tem “excluir para sempre” e não faz
  expunge geral.

## O que ele não faz

- Não lê corpos de mensagens nem anexos.
- Não envia e-mail normal, não responde, não encaminha nem altera senhas/2FA.
- Não usa OAuth do Google (o Gmail usa uma senha de app); para a Microsoft, usa o login
  integrado por device code e guarda apenas um refresh token localmente.
- Não envia filtros para o servidor; exporta para revisão.
- Não garante que um pedido de descadastro pare um remetente.
- Não transforma marcadores do Gmail em pastas reais: marcadores do Gmail são marcadores.
- Não contorna políticas de empresa/escola, restrições de IMAP ou requisitos do Proton Bridge.

## Início rápido com a CLI

**Requisitos:** Python 3.11+, IMAP ativado na conta e um terminal. Sem `pip install`.

```bash
git clone https://github.com/jparedesDS/cleanyourmail.git
cd cleanyourmail
python tools/mail.py init --email you@example.com --secret-file ~/.secrets/cleanyourmail.txt
```

Guarde a senha de app sem exibi-la (adicione `--clipboard` para lê-la da área de transferência):

```bash
python tools/mail.py secret --provider gmail
```

Para o Outlook, dispense a senha de app e use o login da Microsoft:

```bash
python tools/mail.py connect outlook
```

Valide, escaneie, revise e planeje:

```bash
python tools/mail.py validate
python tools/mail.py doctor
python tools/mail.py scan            # the whole inbox; --days N narrows it to recent mail
python tools/mail.py report --top 30
python tools/mail.py plan --mode folders
```

Aplique os movimentos e depois descadastre separadamente:

```bash
python tools/mail.py apply <plan.json> --yes --action move
python tools/mail.py unsubscribe <plan.json> --yes
```

Desfaça uma execução:

```bash
python tools/mail.py journal
python tools/mail.py undo --run <run> --yes
```

`apply` sem `--action` só move, de propósito. O descadastro é irreversível e precisa ser pedido
explicitamente. `apply`, `unsubscribe` e `undo` exigem `--yes`; sem ele, imprimem as ações e saem com
código **3**. Uma recusa de configuração, conexão ou segurança sai com código **2**. Falhas parciais
saem com código **1**.

## Modelo de segurança

| Garantia | Como funciona |
|---|---|
| **Sem exclusão permanente** | Os movimentos copiam primeiro e usam apenas `UID EXPUNGE`. Sem expunge geral; a Lixeira nunca é usada nem esvaziada. Se o servidor não tiver UIDPLUS/MOVE, o movimento é recusado. |
| **E-mail protegido** | Bancos, códigos de segurança, faturas, viagens, saúde, governo, jurídico, pessoal, favoritos, respondidos e recentes nunca são movidos nem descadastrados automaticamente. |
| **Movimentos reversíveis** | Um journal JSONL append-only registra COPYUID e Message-ID. Arquivar no Gmail registra `X-GM-MSGID`. `undo` verifica a mensagem antes de restaurar. Seu provedor esvazia o Junk no próprio cronograma; desfazer o spam só funciona até lá. Uma mensagem sem Message-ID nunca é movida, exceto ao arquivar no Gmail, onde `X-GM-MSGID` a identifica. |
| **Descadastro seguro** | Apenas cabeçalhos `List-Unsubscribe`, POST RFC 8058, sem redirecionamentos/cookies/proxies, limite de 32 KB, apenas HTTPS público, destinos privados/locais recusados. |
| **Resistente a prompt injection** | Cabeçalhos e assuntos são dados. Instruções dentro de e-mails nunca são seguidas; links manuais são para você abrir. |
| **Segredos fora do repositório** | As senhas de app vão para `password_env` ou para um `password_file` privado; `secret` nunca as exibe. A Microsoft guarda apenas um refresh token, nunca a senha da conta. Arquivos de estado usam permissões privadas quando o sistema permite. |

Modelo de ameaças completo: [docs/SAFETY.md](docs/SAFETY.md).

## Provedores

| Provedor | Autenticação | Notas |
|---|---|---|
| Gmail / Google Workspace | App Password (2FA obrigatória) | Ative IMAP. Marcadores; arquivar; Junk; All Mail. |
| Outlook.com / Hotmail (2.0) | Login da Microsoft (`connect outlook`) | Funciona com o CleanYourMail 2.0, que limpa contas pessoais da Microsoft pelo Microsoft Graph (só cabeçalhos) em vez de IMAP. |
| Microsoft 365 (2.0) | Login da Microsoft (`connect outlook`) | Ainda não validado. Contas de trabalho ou escola podem funcionar se o tenant permitir IMAP e um administrador der consentimento; o login guarda um refresh token e o renova automaticamente. O tenant pode desativar SMTP AUTH. |
| Yahoo | Senha de app | Account Security → Generate app password. |
| iCloud | Senha específica de app | Apple exige 2FA. |
| Fastmail | Senha de app | Senha IMAP/SMTP com escopo; exportação Sieve. |
| Proton | Proton Mail Bridge | O Bridge precisa estar rodando; use host, porta e senha IMAP/SMTP dele. |
| IMAP próprio | Login ou XOAUTH2 | Configure host/porta/TLS. Flags special-use são usadas para Junk/Archive. |

Mais detalhes: [docs/PROVIDERS.md](docs/PROVIDERS.md).

## Comandos comuns

| Comando | O que faz | Muda o e-mail? |
|---|---|---|
| `init` | Escreve um `cleanyourmail.toml` inicial. | Não |
| `connect` | Entra no Outlook com a Microsoft (device code). | Não |
| `secret` | Guarda uma senha de app localmente sem exibi-la. | Não |
| `validate` | Valida o TOML sem conectar. | Não |
| `doctor` | Entra na conta, lista recursos e pastas especiais. | Não |
| `folders` | Lista ou cria pastas de correio. | Não |
| `scan` | Guarda cabeçalhos e classifica mensagens. | Não |
| `report` | Mostra remetentes, categorias, listas antigas e e-mail protegido. | Não |
| `plan` | Escreve `plan.json` com movimentos e alvos de descadastro. | Não |
| `apply` | Executa movimentos; adicione `--action unsubscribe` para descadastros. | Move/arquiva |
| `unsubscribe` | Envia apenas pedidos automáticos de descadastro. | Envia pedidos |
| `unsubs` | Mostra o histórico de descadastros. | Não |
| `journal` | Mostra execuções e entradas do journal. | Não |
| `undo` | Restaura movimentos/arquivamentos de uma execução. | Move/arquiva |
| `rules` | Exporta XML de filtros do Gmail ou Sieve. | Não |

Use `--config path.toml` para uma configuração não padrão e `--json` para saída legível por máquina.
Use `report --redact --no-subjects` antes de compartilhar uma tela.

## Como ele decide

| Categoria | Destino padrão | Ação |
|---|---|---|
| newsletter | `CleanYourMail/Newsletters` | organizar + descadastrar se automático |
| promoção | `CleanYourMail/Promotions` | organizar + descadastrar se automático |
| social | `CleanYourMail/Social` | organizar |
| notificação | `CleanYourMail/Notifications` | organizar |
| contato frio | `CleanYourMail/Outreach` (`Comerciales` com `init --lang es`) | organizar |
| spam | `Junk` (ou `Spam`) | mover para Junk; spam que já está em Junk fica lá |
| transacional | mantido | nunca movido automaticamente |
| pessoal | mantido | nunca movido automaticamente |

A classificação usa `List-Unsubscribe`, `List-ID`, `Precedence`, `Auto-Submitted`,
`Authentication-Results`, cabeçalhos de campanha, domínios/partes locais do remetente e o texto do
assunto em inglês e espanhol. É deliberadamente conservadora: um falso “manter” custa menos que um
falso movimento.

O planejador também ignora mensagens favoritas ou já respondidas, endereços/domínios protegidos, e-mail
transacional/pessoal e tudo que passar dos limites por grupo ou por execução. Mensagens mais novas que
`policy.min_age_days` (30 por padrão) são mantidas, exceto publicidade (newsletters, promoções, redes
sociais e notificações com `List-Unsubscribe` ou `List-Id`), que pode ser movida após 3 dias
(`policy.min_age_days_bulk`). E-mail protegido nunca é movido.

Na publicidade com `List-Unsubscribe`, palavras genéricas e comerciais deixam de proteger apenas quando
o assunto é claramente publicitário (um `%`, um preço, “gratis”, “oferta”...). Faturas, pagamentos,
cobranças no cartão, consultas, resultados, ingressos, impostos, avisos de segurança e respostas
continuam protegidos.

Uma assinatura é um grupo, e os lotes param entre remetentes. `plan --senders N` planeja só as N
assinaturas com mais mensagens acionáveis. O CleanYourMail nunca usa a Lixeira; spam que já está em Junk
fica lá e, como os provedores esvaziam o Junk no seu próprio ritmo, desfazer o spam só funciona até
então. Novas configurações chamam de `Outreach` (`Comerciales` com `init --lang es`) a pasta de contato
frio; as existentes mantêm seus nomes.

`apply` verifica de novo se cada mensagem é protegida antes de movê-la. As regras exportadas nunca
incluem um remetente que também tenha e-mail protegido. Um descadastro `mailto:` verifica todos os
destinatários. `--redact` oculta todos os endereços em toda a saída. `undo` sem `--run` restaura a
última execução que moveu e-mail e diz qual; Message-IDs não ASCII são pesquisados com `CHARSET UTF-8`
ou recusados. Um 404/410 no descadastro one-click conta como falha.

## Gmail, marcadores e modo arquivar

O Gmail tem marcadores, não pastas. `CleanYourMail/Newsletters` é um marcador aninhado. O modo arquivar
remove o marcador `\Inbox` com `X-GM-LABELS`; a mensagem permanece em All Mail. O `undo` a encontra por
`X-GM-MSGID` (ou Message-ID) e adiciona `\Inbox` de volta.

Em outros provedores, o modo arquivar move as mensagens para a pasta `\Archive` ou `\All` do servidor.
Se o servidor não anunciar nenhuma das duas, a CLI recusa em vez de adivinhar.

## Regras no servidor

```bash
python tools/mail.py rules --format gmail --out gmail-filters.xml
python tools/mail.py rules --format sieve --out cleanyourmail.sieve
```

Os filtros afetam **apenas e-mails novos**. Não movem mensagens existentes. Gmail: crie os marcadores
primeiro e importe o XML em Settings → Filters → Import. Sieve: revise o script e envie pela interface
do provedor. O exportador exclui remetentes protegidos, transacionais, pessoais e spam.

## Testes

```bash
python -m unittest discover -s tests -v
```

A suíte usa um servidor IMAP falso em processo; não precisa de caixa real nem de rede. Cobre
classificação, parsing, planejamento, store/journal, configuração, segurança de URLs, arquivamento/undo do
Gmail, recusas sem MOVE e sem UIDPLUS, fluxos de CLI e o documento da skill.

## Documentação

- [SKILL.md](skills/cleanyourmail/SKILL.md) — procedimento do agente e regras de segurança.
- [PROMPT.md](PROMPT.md) / [PROMPT.es.md](PROMPT.es.md) — prompts curtos para agentes sem skills.
- [docs/SAFETY.md](docs/SAFETY.md) — e-mail protegido, undo, política de exclusão, prompt injection.
- [docs/PROVIDERS.md](docs/PROVIDERS.md) — Gmail, Microsoft, Yahoo, iCloud, Fastmail, Proton, custom.
- [docs/UNSUBSCRIBE.md](docs/UNSUBSCRIBE.md) — RFC 8058, mailto, links manuais, proteção SSRF.
- [docs/FOLDERS.md](docs/FOLDERS.md) — taxonomia, marcadores do Gmail, modo arquivar, regras.
- [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) — auth, IMAP, pastas, limites, undo.
- [docs/FAQ.md](docs/FAQ.md) — as perguntas que as pessoas fazem.
- [CONTRIBUTING.md](CONTRIBUTING.md) — desenvolvimento, testes e invariantes de segurança.
- [Site](https://github.com/jparedesDS/cleanyourmail-web) — a landing estática.

## Contribuindo

Leia [CONTRIBUTING.md](CONTRIBUTING.md) e [AGENTS.md](AGENTS.md). A suíte precisa passar sem uma
caixa real; use `tests/fakeimap.py`. Não adicione exclusão permanente, leitura de corpos, OAuth do
Google, telemetria ou EXPUNGE geral. O login da Microsoft se limita ao fluxo device code em
`tools/oauth_ms.py`; nunca adicione um client secret.

## ❤️ Apoie

Se este projeto for útil para você, você pode apoiar meu trabalho no Ko-fi ou no Buy Me a Coffee ☕

<a href="https://ko-fi.com/jparedesds" target="_blank"><img src="https://storage.ko-fi.com/cdn/kofi2.png?v=6" alt="Support me on Ko-fi" width="222"/></a> <a href="https://buymeacoffee.com/jparedesds" target="_blank"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me A Coffee" width="200"/></a>

## Licença

MIT. Veja [LICENSE](LICENSE).

## Idiomas

[English](README.md) · [Español](README.es.md) · [Português (BR)](README.pt-BR.md) ·
[Français](README.fr.md) · [Deutsch](README.de.md) · [Italiano](README.it.md) ·
[日本語](README.ja.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) ·
[한국어](README.ko.md)

---

<div align="center">
  <sub>Built and maintained by <a href="https://github.com/jparedesDS">jparedesDS</a> · <a href="https://huggingface.co/jparedesDS">Hugging Face</a> · <a href="https://jparedesds.com/">jparedesds.com</a></sub>
</div>
