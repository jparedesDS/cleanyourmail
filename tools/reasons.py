"""Plain-English reasons why a message stays where it is."""
from __future__ import annotations

_TEXT = {
    "too_recent": "kept because they are newer than your minimum age",
    "starred": "kept because they are starred",
    "answered": "kept because you already replied to them",
    "protected": "kept because they look important (orders, security, banking, personal)",
    "protected_sender": "kept because you protected this sender",
    "important_in_group": "kept because another message from the same sender looks important",
    "kept_by_category": "kept because personal and transactional mail is never moved",
    "unknown_date": "kept because their date could not be read",
    "no_sender": "kept because they have no sender to group them by",
    "no_headers": "kept because it has no sender headers, so CleanYourMail cannot tell what it is",
    "no_message_id": "kept because they have no Message-ID, so a move could not be safely undone",
    "low_confidence_spam": "kept because we are not sure they are spam",
    "already_junk": "already in your Junk folder",
    "already_filed": "already in the folder they would be filed to",
    "not_in_inbox": "kept because Gmail archive only takes mail out of the inbox",
    "policy": "kept because your settings say so",
    "group_limit": "kept because of the per-sender limit for one run",
    "run_limit": "kept for a later run because of the per-run limit",
    "deferred": "kept for a later batch: only the largest senders were chosen this time",
}

KEPT_CODES: tuple[str, ...] = tuple(_TEXT)

READ_STATE_LINE = "Moved mail keeps its read or unread state."


def explain(code: str, count: int) -> str:
    """One plain sentence for a kept-code. Unknown codes raise KeyError."""
    return f"{count} {_TEXT[code]}"


def stay_lines(stays: dict[str, int]) -> list[str]:
    return [explain(code, stays[code]) for code in KEPT_CODES if stays.get(code)]
