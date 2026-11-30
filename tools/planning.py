"""Turn cached messages into a reviewable, reversible plan. No network here."""
from __future__ import annotations

import hashlib
from collections import Counter, defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field

from mailparse import choose_unsubscribe
from reasons import KEPT_CODES
from safety import (FREEMAIL_DOMAIN, NO_HEADERS, REPLY_PREFIX, flags_protected,
                    looks_like_ai_instructions, sender_protected)
from store import StoredMessage
from util import days_between, from_iso, human_bytes, to_iso, truncate, utcnow

PLAN_VERSION = 1
ARCHIVE = "__archive__"
JUNK = "__junk__"
TRASH_LEGACY = "__trash__"  # only to recognise and refuse plans from 1.3.x
JUNK_MAILBOXES = {"JUNK", "SPAM", "BULK MAIL", "[GMAIL]/SPAM"}
KEEP_CATEGORIES = {"transactional", "personal"}
FLAG_CODES = {
    "message is starred": "starred",
    "you already replied to this message": "answered",
}


@dataclass
class Group:
    key: str
    category: str
    domain: str
    subscription: str = ""
    senders: list[str] = field(default_factory=list)
    count: int = 0
    actionable: int = 0
    unread: int = 0
    size: int = 0
    oldest: str | None = None
    newest: str | None = None
    confidence: int = 0
    protected: bool = False
    protected_reason: str | None = None
    reasons: list[str] = field(default_factory=list)
    samples: list[str] = field(default_factory=list)
    unsub: dict | None = None
    folder: str | None = None
    recommended: str = "keep"
    skipped: dict[str, int] = field(default_factory=dict)
    uids: dict[str, list[int]] = field(default_factory=dict)
    messages: list[dict] = field(default_factory=list)
    deferred: bool = False
    # A subject looks like instructions to an AI: shown as a warning, never acted on.
    suspicious: bool = False

    def to_dict(self, include_uids: bool = False,
                include_messages: bool = False) -> dict:
        data = {
            "key": self.key,
            "category": self.category,
            "domain": self.domain,
            "subscription": self.subscription,
            "senders": self.senders[:12],
            "count": self.count,
            "actionable": self.actionable,
            "unread": self.unread,
            "size": self.size,
            "size_human": human_bytes(self.size),
            "oldest": self.oldest,
            "newest": self.newest,
            "confidence": self.confidence,
            "protected": self.protected,
            "protected_reason": self.protected_reason,
            "reasons": self.reasons,
            "samples": self.samples,
            "unsubscribe": self.unsub,
            "folder": self.folder,
            "recommended": self.recommended,
            "skipped": self.skipped,
            "deferred": self.deferred,
            "suspicious": self.suspicious,
        }
        if include_uids:
            data["uids"] = self.uids
        if include_messages:
            data["messages"] = self.messages
        return data


@dataclass
class Plan:
    account: str
    mode: str
    groups: list[Group] = field(default_factory=list)
    actions: list[dict] = field(default_factory=list)
    stats: dict = field(default_factory=dict)
    limits: dict = field(default_factory=dict)
    uidvalidity: dict[str, int] = field(default_factory=dict)
    # Every sender (lower case) of a protected, transactional or personal group,
    # uncapped; rules export never writes a filter for these.
    protected_senders: list[str] = field(default_factory=list)
    generated: str = field(default_factory=lambda: to_iso(utcnow()))
    version: int = PLAN_VERSION

    def to_dict(self, include_uids: bool = True,
                include_messages: bool = True) -> dict:
        return {
            "version": self.version,
            "generated": self.generated,
            "account": self.account,
            "mode": self.mode,
            "limits": self.limits,
            "uidvalidity": self.uidvalidity,
            "protected_senders": self.protected_senders,
            "stats": self.stats,
            "actions": self.actions,
            "groups": [
                group.to_dict(
                    include_uids=include_uids,
                    include_messages=include_messages,
                )
                for group in self.groups
            ],
        }


def build_plan(messages: list[StoredMessage], config, mode: str = "folders",
               only_categories: set[str] | None = None,
               senders: int | None = None, gmail: bool = False,
               already_requested: Callable[[str, str], bool] | None = None) -> Plan:
    """Group cached messages and choose actions.

    `already_requested(domain, target)` says an unsubscribe request was sent to that target
    recently; such a group gets no unsubscribe action (the send would skip it anyway).

    `gmail` says the scanned server is Gmail (X-GM-EXT-1). A Gmail archive (a
    label removal) journals X-GM-MSGID, so only that move of a message without a
    Message-ID can be undone; every other move needs the Message-ID.
    """
    policy = config.policy
    now = utcnow()
    buckets: dict[tuple[str, str], list[StoredMessage]] = defaultdict(list)
    # Collected from every message, before any category filter: a rule export
    # from a `--category promotion` plan must still know who sends protected mail.
    protected_senders: set[str] = {
        message.from_addr.strip().lower() for message in messages
        if message.from_addr and (message.protected or message.category in KEEP_CATEGORIES)
    }

    # Unsubscribing is skipped at send time for a domain with protected mail; never offer it.
    protected_domains = {address.rsplit("@", 1)[-1] for address in protected_senders
                         if "@" in address} - {""}

    for message in messages:
        category = message.category
        if only_categories and category not in only_categories:
            continue
        buckets[(category, subscription_key(message))].append(message)

    groups: list[Group] = []
    for (category, subscription), items in buckets.items():
        counts = Counter(_sender_domain(item) for item in items)
        domain = min(counts, key=lambda d: (-counts[d], d))
        group = _build_group(category, domain, subscription, items, config, mode, now, gmail,
                             protected_domains)
        if group:
            groups.append(group)
            if group.protected:  # also its senders without protected mail of their own
                protected_senders.update(item.from_addr.strip().lower()
                                         for item in items if item.from_addr)

    groups.sort(key=lambda g: (not g.protected, -g.actionable, -g.count, g.category, g.domain))
    plan = Plan(account=config.account.email, mode=mode, groups=groups,
                protected_senders=sorted(protected_senders))
    plan.stats = _stats(messages, groups)
    plan.uidvalidity = {message.mailbox: message.uidvalidity for message in messages}
    plan.limits = {
        "min_age_days": policy.min_age_days,
        "min_age_days_bulk": policy.min_age_days_bulk,
        "spam_min_confidence": policy.spam_min_confidence,
        "max_messages_per_group": policy.max_messages_per_group,
        "max_messages_per_run": policy.max_messages_per_run,
        "mode": mode,
    }
    chosen: set[str] | None = None
    if senders is not None:
        # Groups with moves rank by what they move; unsubscribe-only groups by their size.
        candidates = [g for g in groups
                      if _movable(g) or _unsubscribable(g, config, already_requested)]
        candidates.sort(key=lambda g: (-(g.actionable if _movable(g) else g.count), -g.count,
                                       g.category, g.domain))
        chosen = {g.key for g in candidates[:max(0, senders)]}
        for group in candidates:
            if group.key not in chosen:
                group.deferred = True
    plan.actions = _actions(plan, config, chosen, already_requested)
    moved: Counter = Counter()
    for action in plan.actions:
        if action["type"] == "move":
            moved[action["group"]] += len(action["uids"])
    for group in plan.groups:
        if _movable(group):
            left = group.actionable - moved[group.key]
            if left > 0:
                group.skipped["deferred" if group.deferred else "run_limit"] = left
    plan.stats["stays"] = _stays(plan.groups)
    plan.stats["deferred_groups"] = sum(1 for g in plan.groups if g.deferred)
    return plan


def _movable(group: Group) -> bool:
    return bool(group.actionable and not group.protected and group.uids and group.folder)


def _unsubscribable(group: Group, config,
                    already_requested: Callable[[str, str], bool] | None = None) -> bool:
    """Same conditions as the unsubscribe actions in _actions."""
    unsub = group.unsub or {}
    target = unsub.get("url") or unsub.get("address") or ""
    return bool(not group.protected and group.category not in KEEP_CATEGORIES
                and group.category != "spam" and unsub.get("automatic")
                and config.unsubscribe.enabled and target
                and not (already_requested and already_requested(group.domain, target)))


def select_within(actions: list[dict], limit: int) -> list[dict]:
    """Cut move actions at sender boundaries: whole groups while they fit.

    If the first group alone exceeds the limit, take its oldest `limit` UIDs
    (actions are oldest-first) and stop. Non-move actions pass through.
    """
    totals: dict[str, int] = {}
    for action in actions:
        if action.get("type") == "move":
            key = action.get("group") or action.get("id") or ""
            totals[key] = totals.get(key, 0) + len(action.get("uids") or [])
    allowed: dict[str, int] = {}
    used = 0
    for index, (key, size) in enumerate(totals.items()):
        if used + size <= limit:
            allowed[key] = size
            used += size
        else:
            if index == 0:
                allowed[key] = max(0, limit)
            break
    result: list[dict] = []
    for action in actions:
        if action.get("type") != "move":
            result.append(action)
            continue
        key = action.get("group") or action.get("id") or ""
        room = allowed.get(key, 0)
        if room <= 0:
            continue
        uids = list(action.get("uids") or [])[:room]
        allowed[key] = room - len(uids)
        if uids:
            result.append({**action, "uids": uids})
    return result


BULK_CATEGORIES = frozenset({"newsletter", "promotion", "social", "notification"})


def is_bulk(message: StoredMessage) -> bool:
    return bool(message.list_unsub or message.list_id)


def _personal_post(message: StoredMessage) -> bool:
    """A reply, or a person posting to a group from free mail: keeps the normal minimum."""
    if REPLY_PREFIX.match(message.subject or ""):
        return True
    domain = (message.from_addr or "").strip().rpartition("@")[2]
    return bool(message.list_id and FREEMAIL_DOMAIN.match(domain))


def normalize_list_id(value: str) -> str:
    """The text inside the last <...> if present, else the whole value."""
    value = value or ""
    start = value.rfind("<")
    if start != -1:
        end = value.find(">", start)
        if end != -1:
            value = value[start + 1:end]
    return value.strip().lower()


def _sender_domain(message: StoredMessage) -> str:
    return message.from_addr.rsplit("@", 1)[-1].lower() if "@" in message.from_addr else ""


def subscription_key(message: StoredMessage) -> str:
    list_id = normalize_list_id(message.list_id)
    if list_id:
        return f"list:{list_id}"
    address = (message.from_addr or "").strip().lower()
    if address:
        return f"from:{address}"
    domain = _sender_domain(message)
    return f"domain:{domain}" if domain else ""


def _build_group(category: str, domain: str, subscription: str, items: list[StoredMessage],
                 config, mode: str, now, gmail: bool = False,
                 protected_domains: set[str] | frozenset[str] = frozenset()) -> Group | None:
    if not items:
        return None
    policy = config.policy
    group = Group(key="", category=category, domain=domain or "unknown",
                  subscription=subscription)
    group.count = len(items)
    group.size = sum(max(0, item.size or 0) for item in items)
    group.unread = sum(1 for item in items if "\\Seen" not in {f.upper() for f in item.flags})
    group.confidence = max(item.confidence for item in items)
    group.senders = sorted({item.from_addr for item in items if item.from_addr})[:12]
    dates = sorted((item.date for item in items if item.date), key=_when)
    group.oldest = dates[0] if dates else None
    group.newest = dates[-1] if dates else None
    group.protected = any(item.protected for item in items)
    group.protected_reason = next((item.protected_reason for item in items if item.protected), None)
    for item in items:
        for reason in item.reasons:
            if reason not in group.reasons:
                group.reasons.append(reason)
    group.reasons = group.reasons[:4]
    seen_subjects: list[str] = []
    for item in items:
        subject = truncate(item.subject, 90)
        if subject and subject not in seen_subjects:
            seen_subjects.append(subject)
        if len(seen_subjects) >= 3:
            break
    group.samples = seen_subjects
    group.suspicious = any(looks_like_ai_instructions(item.subject) for item in items)

    chosen = None
    with_unsub = [item for item in items if item.list_unsub]
    if with_unsub:
        newest = max(with_unsub, key=lambda item: _when(item.date))
        header, post = newest.list_unsub, newest.list_unsub_post
        chosen = choose_unsubscribe(header, post, config.unsubscribe)
        if chosen:
            group.unsub = {key: value for key, value in chosen.items() if key != "raw"}

    never = {d.lower() for d in (policy.never_unsubscribe_domains or [])}
    allowed_domain = not any(_sender_domain(item) in never or
                             _sender_domain(item) in protected_domains for item in items)
    if chosen and (not allowed_domain or group.suspicious):
        # A subject written to an AI is injection bait: never act on that sender's links.
        chosen = None
        group.unsub = None
    if category == "spam":
        # A spam unsubscribe target is untrusted and can confirm the address.
        chosen = None
        group.unsub = None

    skip: Counter = Counter()
    uids: dict[str, list[int]] = defaultdict(list)
    dated: list[tuple[str, str, int]] = []
    if category == "spam":
        folder = JUNK if policy.move_spam_to_junk else None
    elif mode == "archive":
        folder = ARCHIVE
    else:
        folder = config.folder_for(category)
    for item in items:
        if item.protected and item.protected_reason == NO_HEADERS:
            skip["no_headers"] += 1
            continue
        if item.protected:
            mine = sender_protected(item.from_addr, policy.protect_domains,
                                    policy.protect_addresses)
            skip["protected_sender" if mine else "protected"] += 1
            continue
        if group.protected:
            skip["important_in_group"] += 1
            continue
        if not item.from_addr and not normalize_list_id(item.list_id):
            skip["no_sender"] += 1
            continue
        if category in KEEP_CATEGORIES:
            skip["kept_by_category"] += 1
            continue
        flag_reason = flags_protected(item.flags, policy)
        if flag_reason:
            skip[FLAG_CODES.get(flag_reason, "protected")] += 1
            continue
        if category == "spam":
            if item.mailbox.upper() in JUNK_MAILBOXES:
                skip["already_junk"] += 1
                continue
            if item.confidence < policy.spam_min_confidence:
                skip["low_confidence_spam"] += 1
                continue
        elif folder and folder != ARCHIVE and _same_folder(item.mailbox, folder):
            skip["already_filed"] += 1
            continue
        if gmail and mode == "archive" and category != "spam" \
                and item.mailbox.upper() != "INBOX":
            # Gmail archive removes the Inbox label, which this message does not have.
            skip["not_in_inbox"] += 1
            continue
        gmail_archive = gmail and mode == "archive" and category != "spam"
        if not gmail_archive and not (item.message_id or "").strip():
            # Undo finds a moved message by Message-ID; without one it could not.
            skip["no_message_id"] += 1
            continue
        age = days_between(from_iso(item.date), now)
        if age is None:
            skip["unknown_date"] += 1
            continue
        minimum = policy.min_age_days
        if is_bulk(item) and category in BULK_CATEGORIES and not _personal_post(item):
            minimum = min(minimum, policy.min_age_days_bulk)
        if age < minimum:
            skip["too_recent"] += 1
            continue
        dated.append((item.date or "", item.mailbox, item.uid))

    dated.sort(key=lambda row: (_when(row[0]), row[1], row[2]))  # oldest first
    per_group = max(0, int(policy.max_messages_per_group))
    selected = dated[:per_group]
    for _date, mailbox, uid in selected:
        uids[mailbox].append(uid)
    if len(dated) > per_group:
        skip["group_limit"] += len(dated) - per_group

    by_key = {(item.mailbox, item.uid): item for item in items}
    group.messages = [
        {
            "uid": uid,
            "mailbox": mailbox,
            "sender": by_key[(mailbox, uid)].from_addr,
            "name": by_key[(mailbox, uid)].from_name,
            "subject": truncate(by_key[(mailbox, uid)].subject, 120),
            "date": by_key[(mailbox, uid)].date,
            **({"suspicious": True}
               if looks_like_ai_instructions(by_key[(mailbox, uid)].subject) else {}),
        }
        for _date, mailbox, uid in selected
        if (mailbox, uid) in by_key
    ]

    # Oldest first (not UID order), so a --limit cut inside a group keeps the oldest.
    group.uids = {mailbox: list(values) for mailbox, values in uids.items() if values}
    group.actionable = sum(len(values) for values in group.uids.values())
    group.skipped = dict(skip)
    group.folder = folder if category != "spam" else JUNK

    if group.protected:
        group.recommended = "keep (protected)"
    elif category in KEEP_CATEGORIES:
        group.recommended = "keep"
    elif category == "spam" and not policy.move_spam_to_junk:
        _keep_all(group, "policy", "keep (policy)")
    elif category == "spam" and all(item.mailbox.upper() in JUNK_MAILBOXES for item in items):
        _keep_all(group, "already_junk", "keep (already in Junk)")
    elif category == "spam" and group.confidence < policy.spam_min_confidence:
        _keep_all(group, "low_confidence_spam", "keep (unsure it is spam)")
    elif category == "spam":
        group.recommended = "move to Junk"
    elif group.actionable == 0:
        if group.unsub and group.unsub.get("automatic"):
            group.recommended = "unsubscribe only"
        elif group.unsub:
            group.recommended = "unsubscribe manually"
        else:
            group.recommended = "nothing to do"
    elif group.unsub and group.unsub.get("automatic"):
        group.recommended = "unsubscribe + file"
    elif group.unsub:
        group.recommended = "unsubscribe manually + file"
    else:
        group.recommended = "file"
    if mode == "archive" and group.actionable and category != "spam" \
            and group.recommended not in {"keep", "keep (protected)", "keep (policy)"}:
        group.recommended = ("unsubscribe + archive" if group.unsub and group.unsub.get("automatic")
                             else "archive")

    digest = hashlib.sha1(f"{category}|{subscription}".encode()).hexdigest()[:8]
    group.key = f"{category}-{domain or 'unknown'}-{digest}"
    return group


_NO_DATE = from_iso("0001-01-01T00:00:00+00:00")


def _when(value: str | None):
    """Sort key for a stored date: the moment in time, not the text."""
    return from_iso(value) or _NO_DATE


def _same_folder(mailbox: str, folder: str) -> bool:
    """Config folders use "/"; a server may use "." as its delimiter instead."""
    mailbox, folder = mailbox.casefold(), folder.casefold()
    return mailbox == folder or mailbox == folder.replace("/", ".")


def _keep_all(group: Group, code: str, recommended: str) -> None:
    """Leave the whole group where it is and record why."""
    if group.actionable:
        group.skipped[code] = group.skipped.get(code, 0) + group.actionable
    group.uids = {}
    group.messages = []
    group.actionable = 0
    group.folder = None
    group.recommended = recommended


def _stays(groups: list[Group]) -> dict:
    stays: Counter = Counter()
    for group in groups:
        stays.update(group.skipped)
    return {code: stays[code] for code in KEPT_CODES if stays[code]}


def _stats(messages: list[StoredMessage], groups: list[Group]) -> dict:
    by_category = Counter(message.category for message in messages)
    return {
        "stays": _stays(groups),
        "messages": len(messages),
        "groups": len(groups),
        "actionable": sum(group.actionable for group in groups),
        "protected": sum(1 for message in messages if message.protected),
        "categories": dict(by_category),
        "unread": sum(1 for message in messages
                      if "\\SEEN" not in {f.upper() for f in message.flags}),
        "bytes": sum(max(0, message.size or 0) for message in messages),
    }


def _actions(plan: Plan, config, chosen: set[str] | None = None,
             already_requested: Callable[[str, str], bool] | None = None) -> list[dict]:
    actions: list[dict] = []
    seen_unsub: set[str] = set()
    counter = 0
    for group in plan.groups:
        if group.protected or group.category in KEEP_CATEGORIES:
            continue
        if chosen is not None and group.key not in chosen:
            continue
        if group.category == "spam":
            # A spam unsubscribe target is untrusted and often confirms the address.
            continue
        if group.unsub and group.unsub.get("automatic") and config.unsubscribe.enabled:
            target = group.unsub.get("url") or group.unsub.get("address") or ""
            if already_requested and target and already_requested(group.domain, target):
                target = ""
            if target and target not in seen_unsub:
                seen_unsub.add(target)
                counter += 1
                actions.append({
                    "id": f"u{counter}",
                    "type": "unsubscribe",
                    "group": group.key,
                    "category": group.category,
                    "domain": group.domain,
                    "sender": (group.senders or [""])[0],
                    "target": target,
                    "mode": group.unsub.get("mode"),
                })
    moves: list[dict] = []
    for group in plan.groups:
        if group.protected or not group.uids:
            continue
        if chosen is not None and group.key not in chosen:
            continue
        dest = group.folder
        if not dest:
            continue
        for mailbox, uids in group.uids.items():
            if not uids:
                continue
            counter += 1
            moves.append({
                "id": f"a{counter}",
                "type": "move",
                "group": group.key,
                "category": group.category,
                "mailbox": mailbox,
                "uids": list(uids),
                "dest": dest,
            })
    return actions + select_within(moves, int(config.policy.max_messages_per_run))


def plan_from_dict(data: dict) -> Plan:
    if not isinstance(data, dict) or data.get("version") != PLAN_VERSION:
        raise ValueError("unsupported plan file (expected version 1)")
    mode = data.get("mode", "folders")
    if mode not in {"folders", "archive"}:
        raise ValueError(f"unsupported plan mode: {mode!r}")
    plan = Plan(account=str(data.get("account", "")), mode=mode)
    plan.generated = str(data.get("generated", ""))
    raw_actions = data.get("actions", []) or []
    if not isinstance(raw_actions, list):
        raise ValueError("plan actions must be an array")
    for action in raw_actions:
        if isinstance(action, dict) and action.get("dest") == TRASH_LEGACY:
            raise ValueError("this plan was made by an older version and uses the Trash; "
                             "run plan again")
    plan.actions = [_validated_action(action) for action in raw_actions]
    plan.stats = data.get("stats", {}) or {}
    plan.limits = data.get("limits", {}) or {}
    plan.uidvalidity = {str(k): int(v) for k, v in (data.get("uidvalidity") or {}).items()}
    raw_groups = data.get("groups", []) or []
    if not isinstance(raw_groups, list) or not all(isinstance(g, dict) for g in raw_groups):
        raise ValueError("plan groups must be an array of objects")
    raw_protected = data.get("protected_senders") or []
    if not isinstance(raw_protected, list):
        raise ValueError("plan protected_senders must be an array")
    plan.protected_senders = [str(item).strip().lower() for item in raw_protected if item]
    for raw in raw_groups:
        if raw.get("folder") == TRASH_LEGACY:
            raise ValueError("this plan was made by an older version and uses the Trash; "
                             "run plan again")
        group = Group(
            key=raw.get("key", ""), category=raw.get("category", "personal"),
            domain=raw.get("domain", ""), subscription=raw.get("subscription", ""),
            senders=raw.get("senders", []),
            count=raw.get("count", 0), actionable=raw.get("actionable", 0),
            unread=raw.get("unread", 0), size=raw.get("size", 0),
            oldest=raw.get("oldest"), newest=raw.get("newest"),
            confidence=raw.get("confidence", 0), protected=bool(raw.get("protected")),
            protected_reason=raw.get("protected_reason"),
            reasons=raw.get("reasons", []), samples=raw.get("samples", []),
            unsub=raw.get("unsubscribe"), folder=raw.get("folder"),
            recommended=raw.get("recommended", "keep"), skipped=raw.get("skipped", {}),
            deferred=bool(raw.get("deferred", False)),
            suspicious=bool(raw.get("suspicious", False)),
            messages=raw.get("messages", []) if isinstance(raw.get("messages"), list) else [],
        )
        plan.groups.append(group)
    return plan


def _validated_action(action) -> dict:
    if not isinstance(action, dict):
        raise ValueError("each plan action must be an object")
    kind = action.get("type")
    if kind not in {"move", "unsubscribe"}:
        raise ValueError(f"unknown plan action type: {kind!r}")
    result = dict(action)
    if kind == "move":
        uids = action.get("uids")
        if not isinstance(uids, list) or not uids:
            raise ValueError("a move action needs a non-empty uids array")
        clean = []
        for uid in uids:
            if isinstance(uid, bool) or not isinstance(uid, int) or uid <= 0:
                raise ValueError("move action uids must be positive integers")
            clean.append(uid)
        result["uids"] = clean
        if not isinstance(action.get("mailbox"), str) or not action.get("mailbox"):
            raise ValueError("a move action needs a mailbox")
        if not isinstance(action.get("dest"), str) or not action.get("dest"):
            raise ValueError("a move action needs a destination")
    else:
        if not isinstance(action.get("target"), str) or not action.get("target"):
            raise ValueError("an unsubscribe action needs a target")
        if action.get("mode") not in {"one-click", "http", "mailto", "manual"}:
            raise ValueError("an unsubscribe action has an unknown mode")
    return result


def plan_summary_lines(plan: Plan, limit: int = 25) -> list[str]:
    lines = []
    for group in plan.groups[:limit]:
        if group.actionable == 0 and group.category in KEEP_CATEGORIES:
            continue
        shield = "PROTECTED " if group.protected else ""
        lines.append(
            f"{shield}{group.category:<12} {group.domain[:34]:<34} "
            f"{group.count:>5} msgs  {group.unread:>5} unread  "
            f"{group.recommended:<22} {truncate('; '.join(group.samples[:1]), 48)}"
        )
    return lines
