"""Export server-side rules from a plan: Gmail filter XML and Sieve."""
from __future__ import annotations

from xml.sax.saxutils import escape, quoteattr

from planning import KEEP_CATEGORIES, Plan
from safety import FREEMAIL_DOMAIN, sender_protected
from util import unique


def _free_mail(sender: str) -> bool:
    """A From filter for a free-mail address would catch a person, not a brand."""
    return bool(FREEMAIL_DOMAIN.match(sender.strip().rpartition("@")[2]))


def _protected_senders(plan: Plan) -> set[str]:
    """Senders with any protected, transactional or personal mail. A filter is
    per address, so it would also catch that protected mail."""
    blocked = {sender.strip().lower() for sender in plan.protected_senders}
    for group in plan.groups:
        if group.protected or group.category in KEEP_CATEGORIES:
            blocked.update(sender.strip().lower() for sender in group.senders)
    return blocked


def _eligible(plan: Plan, config) -> list:
    blocked = _protected_senders(plan)
    policy = config.policy
    out = []
    for group in plan.groups:
        if group.protected or group.category in KEEP_CATEGORIES | {"spam"}:
            continue
        senders = [sender for sender in group.senders[:25]
                   if sender.strip().lower() not in blocked and not _free_mail(sender)
                   # The plan may predate a sender the person protected since.
                   and not sender_protected(sender, policy.protect_domains,
                                            policy.protect_addresses)]
        if not senders:
            continue
        folder = config.folder_for(group.category)
        if not folder:
            continue
        out.append((group, folder, senders))
    return out


def gmail_filters(plan: Plan, config) -> str:
    entries: list[str] = []
    seen: set[str] = set()
    for _group, folder, senders in _eligible(plan, config):
        for sender in senders:
            if sender in seen:
                continue
            seen.add(sender)
            entries.append(
                "  <entry>\n"
                "    <category term=\"filter\"/>\n"
                f"    <title>{escape('CleanYourMail: ' + sender)}</title>\n"
                f"    <apps:property name=\"from\" value={quoteattr(sender)}/>\n"
                "    <apps:property name=\"shouldArchive\" value=\"true\"/>\n"
                f"    <apps:property name=\"label\" value={quoteattr(folder)}/>\n"
                "  </entry>"
            )
    body = "\n".join(entries)
    return (
        "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
        "<feed xmlns=\"http://www.w3.org/2005/Atom\" "
        "xmlns:apps=\"http://schemas.google.com/apps/2006\">\n"
        "  <title>CleanYourMail filters</title>\n"
        f"{body}\n"
        "</feed>\n"
    )


def sieve(plan: Plan, config) -> str:
    lines = [
        "# CleanYourMail rules. Review before uploading.",
        "require [\"fileinto\"];",
        "",
    ]
    seen: set[str] = set()
    for _group, folder, senders in _eligible(plan, config):
        target = _sieve_string(folder)
        addresses = []
        for sender in senders:
            if sender in seen:
                continue
            seen.add(sender)
            addresses.append(sender)
        if not addresses:
            continue
        if len(addresses) == 1:
            condition = f'address :is "from" {_sieve_string(addresses[0])}'
        else:
            joined = ", ".join(_sieve_string(item) for item in addresses)
            condition = f'address :is "from" [{joined}]'
        lines.append(f"if {condition} {{")
        lines.append(f"    fileinto {target};")
        lines.append("    stop;")
        lines.append("}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _sieve_string(value: str) -> str:
    # Sieve quoted strings only need quote and backslash escaped.
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def filter_candidates(plan: Plan, config) -> int:
    return len(unique(sender for _group, _folder, senders in _eligible(plan, config)
                      for sender in senders))


# --- rules from the journal ----------------------------------------------

_JUNK_NAMES = frozenset({"junk", "spam", "bulk mail", "junk email", "junk e-mail",
                         "correo no deseado", "correo no deseado (spam)"})


def _is_junk_destination(dst: str, config) -> bool:
    leaf = dst.strip().rpartition("/")[2].strip().lower()
    spam = (config.folder_for("spam") or "").strip().lower()
    return leaf in _JUNK_NAMES or dst.strip().lower() == spam


def journal_rules(journal, config,
                  blocked: set[str] | None = None) -> list[tuple[str | None, list[str]]]:
    """(folder, senders) from every journal run that moved or archived mail and
    was not undone. ``folder`` is None for a Gmail archive. Same exclusions as
    the plan exporter; entries without a recorded sender add nothing. ``blocked``
    holds senders with protected mail in the cache (see ``build_plan``). A sender
    moved to several folders gets the folder of the most recent run; a sender that
    was ever moved to Junk gets no rule."""
    policy = config.policy
    protected = {item.strip().lower() for item in policy.protect_addresses}
    protected |= {item.strip().lower() for item in blocked or ()}
    latest: dict[str, str | None] = {}
    junked: set[str] = set()
    undone: dict[str, bool] = {}
    for entry in journal.entries():
        run = entry.get("run")
        op = entry.get("op")
        if not run or op not in ("move", "label_remove"):
            continue
        if run not in undone:
            undone[run] = bool(journal.undone_by(run))
        if undone[run]:
            continue
        folder = None if op == "label_remove" else str(entry.get("dst") or "")
        if op == "move" and not folder:
            continue
        # dest_kind is recorded since 2.0; the name heuristic covers older journals.
        is_junk = op == "move" and (entry.get("dest_kind") == "junk" or (
            "dest_kind" not in entry and _is_junk_destination(folder or "", config)))
        for item in entry.get("messages") or []:
            sender = str(item.get("from") or "").strip().lower()
            if not sender:
                continue
            if is_junk:
                junked.add(sender)
                continue
            latest.pop(sender, None)  # keep dict order = order of the latest move
            latest[sender] = folder
    order: list[str | None] = []
    found: dict[str | None, list[str]] = {}
    for sender, folder in latest.items():
        if (sender in junked or sender in protected or _free_mail(sender)
                or sender_protected(sender, policy.protect_domains,
                                    policy.protect_addresses)):
            continue
        if folder not in found:
            found[folder] = []
            order.append(folder)
        found[folder].append(sender)
    return [(folder, found[folder]) for folder in order]


def _gmail_feed(entries: list[str]) -> str:
    return (
        "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
        "<feed xmlns=\"http://www.w3.org/2005/Atom\" "
        "xmlns:apps=\"http://schemas.google.com/apps/2006\">\n"
        "  <title>CleanYourMail filters</title>\n"
        + "\n".join(entries) + "\n</feed>\n"
    )


def journal_gmail_filters(rules: list[tuple[str | None, list[str]]]) -> str:
    entries: list[str] = []
    seen: set[str] = set()
    for folder, senders in rules:
        for sender in senders:
            if sender in seen:
                continue
            seen.add(sender)
            lines = [
                "  <entry>",
                "    <category term=\"filter\"/>",
                f"    <title>{escape('CleanYourMail: ' + sender)}</title>",
                f"    <apps:property name=\"from\" value={quoteattr(sender)}/>",
                "    <apps:property name=\"shouldArchive\" value=\"true\"/>",
            ]
            if folder is not None:  # a Gmail archive rule carries no label
                lines.append(f"    <apps:property name=\"label\" value={quoteattr(folder)}/>")
            lines.append("  </entry>")
            entries.append("\n".join(lines))
    return _gmail_feed(entries)


def journal_sieve(rules: list[tuple[str | None, list[str]]]) -> str:
    lines = ["# CleanYourMail rules. Review before uploading.",
             "require [\"fileinto\"];", ""]
    seen: set[str] = set()
    for folder, senders in rules:
        if folder is None:
            continue  # Gmail archive has no Sieve form.
        addresses = [sender for sender in senders if sender not in seen]
        seen.update(addresses)
        for start in range(0, len(addresses), 25):
            block = addresses[start:start + 25]
            if len(block) == 1:
                condition = f'address :is "from" {_sieve_string(block[0])}'
            else:
                joined = ", ".join(_sieve_string(item) for item in block)
                condition = f'address :is "from" [{joined}]'
            lines += [f"if {condition} {{", f"    fileinto {_sieve_string(folder)};",
                      "    stop;", "}", ""]
    return "\n".join(lines).rstrip() + "\n"
