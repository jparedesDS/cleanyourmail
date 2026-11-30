"""Where the person is, and the next step. Read-only and offline: never connects to a server.

`gather` reads the config, whether a secret or Microsoft sign-in is present (without running a
password_command or refreshing a token), the cache, the plan file and the journal.
`next_step` is a pure function of that state.

Three milestones cannot be read from mail state, so they live in one cache meta key,
MILESTONES_KEY (a JSON object): "doctor" and "rules" hold the time `doctor` last passed and `rules`
last exported; "unsubscribe" holds the `created` time of the plan whose unsubscribe step was
decided (`unsubscribe --skip`, or `unsubscribe --yes`). Plans are told apart by that timestamp, to
the second.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import time
from pathlib import Path

import oauth_ms
from journal import JOURNAL_NAME, UNDOABLE_OPS, Journal
from planning import Plan, plan_from_dict
from store import Store
from util import from_iso, to_iso, utcnow

CACHE_NAME = "cache.sqlite3"
MILESTONES_KEY = "milestones"
CLI = "python tools/mail.py"

# Every step the guided skill knows. `status` never returns install_python (it already runs
# under Python 3.11+) or apply_small (the skill's step after the person approves a plan; a
# review leaves no trace status could read).
STEPS = (
    "install_python", "init", "save_secret", "connect", "doctor", "scan", "plan",
    "review_plan", "apply_small", "verify_folder", "next_batch", "unsubscribe", "rules",
    "close_out", "done",
)

HINTS = {
    "install_python": "Install Python 3.11 or newer.",
    "init": f"Create the config: {CLI} init --user-config --email you@example.com",
    "save_secret": f"Save the app password: {CLI} secret (or set the environment variable "
                   "the config names).",
    "connect": f"Sign in with Microsoft: {CLI} connect outlook",
    "doctor": f"Check the connection: {CLI} doctor",
    "scan": f"Read the inbox headers: {CLI} scan",
    "plan": f"Make a small plan (nothing moves yet): {CLI} plan --senders 5",
    "review_plan": f"Review the plan, then move it: {CLI} apply --yes --action move",
    "apply_small": f"Move the plan the person approved: {CLI} apply --yes --action move",
    "verify_folder": "Open the folders the mail went to and check it, then read the inbox "
                     f"again: {CLI} scan. Every move can be undone: {CLI} undo --yes",
    "next_batch": f"Move the next batch: {CLI} plan --senders 5, review it, then "
                  f"{CLI} apply --yes --action move",
    "unsubscribe": f"Review the unsubscribe requests: {CLI} unsubscribe. Sending them "
                   f"(--yes) cannot be undone. To decline: {CLI} unsubscribe --skip",
    "rules": f"Export rules for new mail: {CLI} rules --from-journal --format gmail|sieve "
             "--out <file>",
    "close_out": "Wrap up: say what moved, where, and how to undo it.",
    "done": "Nothing left to do in this plan. Scan again later.",
}
CONNECT_WAIT = (f"Approve the Microsoft code, then finish the sign-in: {CLI} connect outlook "
                "--wait")
CLOSE_OUT_GRAPH = ("Wrap up: say what moved, where, and how to undo it. For new mail, set "
                   "Outlook rules by hand (Outlook rules guide).")

PUBLIC_KEYS = ("config", "transport", "account", "secret", "last_scan", "messages_cached",
               "plan", "last_run", "undo_available")


# --- milestones -----------------------------------------------------------

def _marks(store: Store) -> dict:
    try:
        marks = json.loads(store.get_meta(MILESTONES_KEY) or "{}")
    except ValueError:
        return {}
    return marks if isinstance(marks, dict) else {}


def mark(config, name: str, value: str | None = None) -> None:
    """Record a milestone: `value`, or the current time."""
    store = Store(config.state_path() / CACHE_NAME)
    try:
        marks = _marks(store)
        marks[name] = value if value is not None else to_iso(utcnow())
        store.set_meta(MILESTONES_KEY, json.dumps(marks, sort_keys=True))
    finally:
        store.close()


# --- gathering ------------------------------------------------------------

def _same_account(stored, email: str) -> bool:
    stored = str(stored or "").strip()
    return not stored or stored.lower() == email.lower()


def secret_state(account) -> str:
    """"ok", "missing" or "device_pending". Never runs a command and never calls the network."""
    if account.oauth:
        try:
            token = oauth_ms.stored_token(transport=account.transport)
        except oauth_ms.OAuthError:
            token = None
        configured = account.oauth_client_id.strip()
        stored_client = str((token or {}).get("client_id") or "").strip()
        if (token and token.get("refresh_token")
                and _same_account(token.get("email"), account.email)
                and not (configured and stored_client and configured != stored_client)):
            return "ok"
        try:
            pending = oauth_ms.load_device()
        except oauth_ms.OAuthError:
            pending = None
        try:
            expires_at = int((pending or {}).get("expires_at") or 0)
        except (TypeError, ValueError):
            expires_at = 0
        if (pending and str(pending.get("transport") or "imap") == account.transport
                and _same_account(pending.get("email"), account.email)
                and expires_at > time.time()):
            return "device_pending"
        return "missing"
    if account.password_env:
        return "ok" if os.environ.get(account.password_env) else "missing"
    if account.password_command:
        return "ok"  # running it could prompt or unlock a vault; doctor checks it
    if account.password_file:
        path = Path(os.path.expanduser(account.password_file))
        try:
            return "ok" if path.is_file() and path.read_text(encoding="utf-8").strip() \
                else "missing"
        except OSError:
            return "missing"
    return "ok" if account.password else "missing"


def _at(value) -> dt.datetime | None:
    return from_iso(value) if isinstance(value, str) else None


def _not_before(value, reference) -> bool:
    """value >= reference; False when either is unknown."""
    left, right = _at(value), _at(reference)
    return left is not None and right is not None and left >= right


def _read_plan(path: Path | None, email: str) -> Plan | None:
    if path is None or not path.is_file():
        return None
    try:
        plan = plan_from_dict(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError):
        return None
    if plan.account and plan.account.lower() != email.lower():
        return None
    return plan


def _plan_state(plan: Plan, path: Path, entries: list[dict]) -> tuple[dict, dict]:
    moves = [item for item in plan.actions if item.get("type") == "move"]
    summary = {
        "path": str(path),
        "created": plan.generated,
        "actions": len(plan.actions),
        "moves": sum(len(item.get("uids") or []) for item in moves),
        "unsubscribes": sum(1 for item in plan.actions if item.get("type") == "unsubscribe"),
    }
    undone = {entry["source_run"] for entry in entries if entry.get("source_run")}
    since = [entry for entry in entries if _not_before(entry.get("ts"), plan.generated)]
    moved: set[tuple[str, int]] = set()
    for entry in since:
        if entry.get("op") in UNDOABLE_OPS and entry.get("run") not in undone:
            mailbox = entry.get("src") or entry.get("mailbox") or "INBOX"
            moved.update((mailbox, int(uid)) for uid in entry.get("uids") or [])
    remaining = sum(1 for item in moves for uid in item.get("uids") or []
                    if (item.get("mailbox") or "INBOX", int(uid)) not in moved)
    progress = {
        "remaining_moves": remaining,
        "deferred": sum(1 for group in plan.groups if group.deferred),
        "unsubs_sent": any(entry.get("op") == "unsubscribe" for entry in since),
    }
    return summary, progress


def gather(config, plan_path: Path | None) -> dict:
    """The status state: the public keys plus what next_step needs."""
    state = {
        "config": None, "transport": None, "account": None, "secret": "missing",
        "oauth": False, "last_scan": None, "messages_cached": 0, "plan": None,
        "last_run": None, "undo_available": False, "doctor_ok": None,
        "rules_exported": None, "unsubscribe_decided": None, "undone_at": None,
        "progress": {"remaining_moves": 0, "deferred": 0, "unsubs_sent": False},
    }
    if config is None:
        return state
    account = config.account
    state.update(config=str(config.path), transport=account.transport, account=account.email,
                 secret=secret_state(account), oauth=bool(account.oauth))
    state_dir = config.state_path()
    cache = state_dir / CACHE_NAME
    if cache.exists():
        store = Store(cache)
        try:
            scans = [row["last_scan"] for row in store.mailbox_info() if row.get("last_scan")]
            state["last_scan"] = max(scans) if scans else None  # all from to_iso: UTC
            state["messages_cached"] = store.total_messages()
            marks = _marks(store)
        finally:
            store.close()
        state["doctor_ok"] = marks.get("doctor")
        state["rules_exported"] = marks.get("rules")
        state["unsubscribe_decided"] = marks.get("unsubscribe")

    journal = Journal(state_dir) if (state_dir / JOURNAL_NAME).exists() else None
    entries = journal.entries() if journal else []
    run = journal.latest_undoable_run() if journal else None
    if run:
        run_entries = journal.run_entries(run)
        undoer = journal.undone_by(run)
        state["last_run"] = {
            "run": run,
            "when": run_entries[-1].get("ts"),
            "moved": sum(len(entry.get("uids") or []) for entry in run_entries
                         if entry.get("op") in UNDOABLE_OPS),
            "undone": bool(undoer),
        }
        state["undo_available"] = not undoer
        if undoer:
            state["undone_at"] = journal.run_entries(undoer)[-1].get("ts")

    plan = _read_plan(plan_path, account.email)
    if plan is not None:
        state["plan"], state["progress"] = _plan_state(plan, plan_path, entries)
    return state


def public(state: dict) -> dict:
    return {key: state.get(key) for key in PUBLIC_KEYS}


# --- the next step --------------------------------------------------------

def _step(name: str) -> tuple[str, str]:
    return name, HINTS[name]


def next_step(state: dict) -> tuple[str, str]:
    """The first unfinished step, from the status state alone.

    Times compare to the second, and a tie counts as "after" in workflow order: a run in the
    same second as its plan is that plan's run, and a scan only verifies a run when it is
    strictly later.
    """
    if not state.get("config"):
        return _step("init")
    if state.get("secret") == "device_pending":
        return "connect", CONNECT_WAIT
    if state.get("secret") != "ok":
        return _step("connect" if state.get("oauth") else "save_secret")
    last_scan = state.get("last_scan")
    if not last_scan:
        return _step("scan" if state.get("doctor_ok") else "doctor")
    run = state.get("last_run")
    plan = state.get("plan")
    progress = state.get("progress") or {}
    undone = bool(run and run.get("undone"))
    if undone and _not_before(state.get("undone_at") or run.get("when"), last_scan):
        return _step("scan")  # the mail came back: read the inbox again
    if plan is None:
        return _step("plan")
    if not plan.get("actions"):
        return _step("done")
    run_after_plan = bool(run) and _not_before(run.get("when"), plan.get("created"))
    if run_after_plan and undone:
        return _step("plan")  # that plan was undone; plan again from the fresh scan
    pending = progress.get("remaining_moves", 0) > 0
    # Unsubscribes are offered per batch: a re-plan after a batch drops the earlier senders.
    unsubscribe_open = bool(plan.get("unsubscribes")) and not (
        progress.get("unsubs_sent") or state.get("unsubscribe_decided") == plan.get("created"))
    if run_after_plan:
        if _not_before(run.get("when"), last_scan):
            return _step("verify_folder")
        if unsubscribe_open:
            return _step("unsubscribe")
        if pending or progress.get("deferred", 0) > 0:
            return _step("next_batch")
    elif pending:
        return _step("review_plan")
    if unsubscribe_open:
        return _step("unsubscribe")
    if progress.get("deferred", 0) > 0:
        return _step("next_batch")  # senders still wait, even when this plan moved nothing
    if state.get("transport") == "graph":
        return "close_out", CLOSE_OUT_GRAPH  # Sieve is refused on Graph; rules are set by hand
    if not _not_before(state.get("rules_exported"), plan.get("created")):
        return _step("rules")
    return _step("close_out")
