"""Stable error codes. A guided agent turns each code into plain words.

An exception carries its code as an optional `code` attribute, set where it is raised (with
`coded`) or on the class. `code_of` maps everything else to "unknown". No imports from the
other modules, so any of them can use this one.
"""
from __future__ import annotations

from typing import TypeVar

CODES: dict[str, str] = {
    "config_missing": "No config file was found.",
    "config_invalid": "The config file cannot be read or has an invalid value.",
    "secret_missing": "The app password is not where the config says it is.",
    "auth_failed": "The mail server refused the login.",
    "imap_disabled": "IMAP is turned off for this account, or the server refuses the session.",
    "signin_needed": "The Microsoft sign-in is missing, expired or for another account.",
    "consent_blocked": "The organization has not approved CleanYourMail.",
    "throttled": "Microsoft is limiting requests for now.",
    "folder_missing": "A needed folder (Junk, Archive, All Mail or a target) does not exist.",
    "uidvalidity_changed": "The server renumbered the mailbox since the plan was made.",
    "plan_other_account": "The plan or run belongs to another account.",
    "plan_invalid": "The plan file is missing or invalid.",
    "locked": "Another CleanYourMail command is changing this mailbox.",
    "unsafe_target": "An unsubscribe target is not safe to contact.",
    "unknown": "Anything else.",
}

E = TypeVar("E", bound=BaseException)


def coded(exc: E, code: str) -> E:
    """Attach a stable code to an exception and return it, for one-line raise sites."""
    if code not in CODES:
        raise ValueError(f"unknown error code {code!r}")
    exc.code = code  # type: ignore[attr-defined]
    return exc


def code_of(exc: BaseException) -> str:
    code = getattr(exc, "code", None)
    return code if isinstance(code, str) and code in CODES else "unknown"
