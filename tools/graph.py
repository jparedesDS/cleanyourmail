"""Microsoft Graph mail client with the same surface as MailClient. Headers only, no deletion.

Every request goes through one allowlist: only GET, and POST to a few action paths. Message
requests select at most HEADER_SELECT, so bodies and attachments are never requested. Graph
immutable IDs are mapped to stable local integer UIDs by IdMap.
"""
from __future__ import annotations

import datetime as dt
import email.header
import email.utils
import http.client
import json
import math
import re
import time
import urllib.error
import urllib.request
from typing import Callable
from urllib.parse import parse_qsl, quote, unquote, urlencode, urlsplit

from config import Account
from errors import coded
from graph_ids import IdMap
from imap import Fetched, Folder, MailError, SafetyError
from util import safe_folder_name

GRAPH_BASE = "https://graph.microsoft.com/v1.0"
HEADER_SELECT = ("id,parentFolderId,receivedDateTime,isRead,flag,internetMessageId,"
                 "conversationId,from,sender,toRecipients,subject,internetMessageHeaders")
LIST_SELECT = "id,parentFolderId,receivedDateTime"
FLAG_SELECT = "id,parentFolderId,isRead,flag,conversationId"
MESSAGE_ID_SELECT = "id,parentFolderId,internetMessageId"
SENT_SELECT = "conversationId"
SENT_TOP = "1000"
# PR_LAST_VERB_EXECUTED: 102 reply, 103 reply all, 104 forward.
LAST_VERB_EXPAND = "singleValueExtendedProperties($filter=id eq 'Integer 0x1081')"
ANSWERED_VERBS = {"102", "103", "104"}
PREFER = 'IdType="ImmutableId"'
PAGE_TOP = "100"
# uids() lists with the full HEADER_SELECT so a scan needs no per-message requests.
LIST_TOP = "50"
# Outlook allows 4 concurrent requests per mailbox and throttles $batch sub-requests one by one.
BATCH_SIZE = 4
FOLDER_DEPTH = 4
RETRY_STATUSES = {429, 503, 504}
# A 503/504 can arrive after Exchange accepted the email, so sendMail is retried only on 429.
SEND_PATH = "/me/sendMail"
SEND_RETRY_STATUSES = {429}
SEND_UNCONFIRMED = ("Microsoft did not confirm the unsubscribe email (HTTP {status}). It was not "
                    "sent again, so check Sent Items before trying it by hand.")
MAX_RETRIES = 3
MAX_WAIT = 60
DEFAULT_WAIT = 5
THROTTLED_MESSAGE = ("Microsoft is limiting requests right now. Wait a few minutes and run the "
                     "same command again.")
SIGN_IN_AGAIN = ("Microsoft refused the sign-in token. Run `python tools/mail.py connect "
                 "outlook` to sign in again.")
POST_SUFFIXES = ("/move", "/mailFolders", "/childFolders", "/$batch", "/sendMail")
QUERY_KEYS = {"$select", "$top", "$skip", "$skiptoken", "$filter", "$expand"}
FORBIDDEN_SEGMENTS = {"$value", "mime", "attachments", "body", "bodypreview", "uniquebody",
                      "permanentdelete", "unsubscribe", "$batch"}
WELL_KNOWN = (("inbox", "\\Inbox"), ("junkemail", "\\Junk"), ("archive", "\\Archive"),
              ("deleteditems", "\\Trash"), ("sentitems", "\\Sent"))
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
_SELECT_FIELDS = frozenset(HEADER_SELECT.split(","))
_HEADER_NAME = re.compile(r"^[!-9;-~]+$")  # printable ASCII without ':' or spaces


class ThrottledError(MailError):
    """Graph kept answering 429/503/504 after the allowed retries."""

    code = "throttled"


class GraphError(MailError):
    """A Graph request failed. Carries the HTTP status and Graph's error code, never headers.

    `graph_code` is Graph's own code (for example ErrorAccessDenied); `code` is the stable
    CleanYourMail code (errors.CODES): a 401 means sign in again.
    """

    def __init__(self, message: str, status: int = 0, graph_code: str = ""):
        super().__init__(message)
        self.status = status
        self.graph_code = graph_code
        self.code = "signin_needed" if status == 401 else "unknown"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never follow a redirect: it would carry the bearer token to another URL."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _clean(value) -> str:
    """One line of text: a line break could forge another header."""
    return re.sub(r"[\r\n]+[ \t]*", " ", str(value or "")).strip()


def _encoded(value: str) -> str:
    """RFC 2047 for non-ASCII text, on a single line."""
    if value.isascii():
        return value
    return re.sub(r"\s*[\r\n]+\s*", " ", email.header.Header(value, "utf-8").encode())


def _sender_text(item: dict) -> str:
    for key in ("from", "sender"):
        box = item.get(key)
        address = box.get("emailAddress") if isinstance(box, dict) else None
        if not isinstance(address, dict):
            continue
        addr = _clean(address.get("address"))
        if not addr or any(ch in addr for ch in " <>\"(),;"):
            continue
        name = _clean(address.get("name"))
        if not name:
            return addr
        if name.isascii():
            quoted = name.replace("\\", "\\\\").replace('"', '\\"')
            return f'"{quoted}" <{addr}>'
        return f"{_encoded(name)} <{addr}>"
    return ""


def _properties_block(item: dict) -> bytes:
    """Minimal headers from Graph properties, for items whose internetMessageHeaders is empty."""
    sender = _sender_text(item)
    message_id = _clean(item.get("internetMessageId"))
    if not sender and not message_id:
        return b""
    lines = []
    if sender:
        lines.append(f"From: {sender}\r\n")
    subject = _clean(item.get("subject"))
    if subject:
        lines.append(f"Subject: {_encoded(subject)}\r\n")
    received = _clean(item.get("receivedDateTime"))
    if received:
        try:
            parsed = dt.datetime.fromisoformat(received.replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=dt.timezone.utc)
            lines.append(f"Date: {email.utils.format_datetime(parsed)}\r\n")
        except ValueError:
            pass
    if message_id:
        lines.append(f"Message-ID: {message_id}\r\n")
    return "".join(lines).encode("utf-8")


def header_block(item: dict) -> bytes:
    """internetMessageHeaders as a raw `Name: value` header block.

    When Graph omits them (seen on old mail), a minimal block is built from the from, subject,
    receivedDateTime and internetMessageId properties; b"" when there is neither sender nor id.
    """
    lines = []
    for header in item.get("internetMessageHeaders") or []:
        if not isinstance(header, dict):
            continue
        name = str(header.get("name") or "").strip()
        if not _HEADER_NAME.match(name):
            continue
        value = str(header.get("value") or "")
        # A line break in a value would let it forge another header line.
        value = re.sub(r"[\r\n]+[ \t]*", " ", value)
        lines.append(f"{name}: {value}\r\n")
    if not lines:
        return _properties_block(item)
    return "".join(lines).encode("utf-8")


def _internaldate(value: str | None) -> str | None:
    if not value:
        return None
    try:
        parsed = dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt.timezone.utc)
    parsed = parsed.astimezone(dt.timezone.utc)
    return (f"{parsed.day:02d}-{MONTHS[parsed.month - 1]}-{parsed.year} "
            f"{parsed:%H:%M:%S} +0000")


def _iso(value: dt.datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=dt.timezone.utc)
    return value.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _query(params: dict[str, str]) -> str:
    return urlencode(params, quote_via=quote, safe="$,'()")


def _segment(value: str) -> str:
    return quote(str(value), safe="=")


def _wait(retry_after) -> float:
    try:
        seconds = float(str(retry_after).strip())
    except (TypeError, ValueError):
        seconds = DEFAULT_WAIT
    if not math.isfinite(seconds):
        seconds = DEFAULT_WAIT
    return min(max(seconds, 0), MAX_WAIT)


def _clean_code(payload) -> str:
    error = payload.get("error") if isinstance(payload, dict) else None
    code = error.get("code") if isinstance(error, dict) else ""
    return re.sub(r"[^A-Za-z0-9_.-]", "", str(code or ""))[:80]


def _check_request(method: str, path: str) -> None:
    """The allowlist. Raises SafetyError for anything but GET and allow-listed POSTs."""
    split = urlsplit(path)
    if split.scheme or split.netloc or not split.path.startswith("/"):
        raise SafetyError("Refusing a Graph request outside the Graph base URL.")
    # Compare segments without an OData key suffix: attachments('id') is attachments.
    segments = [unquote(part).split("(", 1)[0].lower() for part in split.path.split("/") if part]
    params = parse_qsl(split.query, keep_blank_values=True)
    if method == "GET":
        if any(part in FORBIDDEN_SEGMENTS for part in segments):
            raise SafetyError("Refusing a Graph request for message content (headers only).")
        if "messages" in segments and not any(key == "$select" for key, _ in params):
            # Without $select Graph returns the body; every message read names its fields.
            raise SafetyError("Refusing a Graph message read without $select (headers only).")
    elif method == "POST":
        if not split.path.endswith(POST_SUFFIXES):
            raise SafetyError("Refusing a Graph POST that is not a move, folder creation, "
                              "batch or sendMail.")
        if any(part in FORBIDDEN_SEGMENTS for part in segments[:-1]):
            raise SafetyError("Refusing a Graph POST to a forbidden path.")
        if segments[-1] == "move" and not (len(segments) >= 3 and segments[-3] == "messages"):
            raise SafetyError("Refusing a Graph move that is not a single message move.")
    else:
        raise SafetyError(f"Refusing Graph method {method}: only GET and POST are allowed.")
    for key, value in params:
        if key not in QUERY_KEYS:
            raise SafetyError(f"Refusing Graph query parameter {key!r}.")
        if key == "$select" and not set(value.split(",")) <= _SELECT_FIELDS:
            raise SafetyError("Refusing a Graph $select outside the header fields.")
        if key == "$expand" and value != LAST_VERB_EXPAND:
            raise SafetyError("Refusing a Graph $expand other than the reply marker.")


class GraphClient:
    """Graph mail client. It takes ownership of `ids`: close() closes the IdMap."""

    transport = "graph"

    def __init__(self, account: Account, token: str, ids: IdMap, base: str = GRAPH_BASE,
                 sleep=time.sleep, timeout: int | None = None,
                 refresh: Callable[[], str] | None = None):
        split = urlsplit(base)
        if not (split.scheme == "https" and split.hostname) and not (
                split.scheme == "http" and split.hostname == "127.0.0.1"):
            raise SafetyError("Refusing a Microsoft Graph URL that is not HTTPS.")
        self.account = account
        self.ids = ids
        self.base = base.rstrip("/")
        self.sleep = sleep
        self.timeout = int(timeout if timeout is not None else account.timeout)
        self.capabilities = {"GRAPH", "MOVE"}
        self.delimiter = "/"
        self.folders_cache: list[Folder] | None = None
        self._token = token
        # Called once on a 401 to get a fresh access token (an access token lasts about an hour).
        self._refresh = refresh
        self._opener = urllib.request.build_opener(urllib.request.ProxyHandler({}),
                                                   _NoRedirect())
        self._connected = False
        self._folder_ids: dict[str, str] = {}  # lower-cased path -> folder id
        self._ambiguous: set[str] = set()  # lower-cased paths two folders map to
        self._selected: str | None = None
        self._expand_ok = True
        self._sent_conversations: set[str] | None = None
        # Full header items read by uids() for the selected folder, served once by
        # iter_fetch_headers. Cleared on every select().
        self._listed: dict[int, dict] = {}

    # --- transport --------------------------------------------------------

    def _request(self, method: str, path: str, body=None) -> dict:
        """One Graph call: allowlist, auth and Prefer headers, retries, error mapping."""
        method = method.upper()
        if path.startswith(self.base + "/"):
            path = path[len(self.base):]  # an absolute @odata.nextLink on our own base
        _check_request(method, path)
        if not self._connected:
            raise MailError("Not connected. Call connect() first.")
        data = json.dumps(body).encode("utf-8") if body is not None else None
        sending = path == SEND_PATH
        retry_statuses = SEND_RETRY_STATUSES if sending else RETRY_STATUSES
        refreshed = False
        attempt = 0
        while attempt <= MAX_RETRIES:
            request = urllib.request.Request(self.base + path, data=data, method=method)
            request.add_header("Authorization", f"Bearer {self._token}")
            request.add_header("Prefer", PREFER)
            request.add_header("Accept", "application/json")
            if data is not None:
                request.add_header("Content-Type", "application/json")
            retry_after = None
            try:
                with self._opener.open(request, timeout=self.timeout) as response:
                    return self._json(response.read())
            except urllib.error.HTTPError as exc:
                with exc:
                    status = exc.code
                    retry_after = exc.headers.get("Retry-After") if exc.headers else None
                    try:
                        payload = json.loads(exc.read() or b"{}")
                    except (ValueError, OSError):
                        payload = {}
            except (urllib.error.URLError, OSError, http.client.HTTPException) as exc:
                reason = getattr(exc, "reason", exc)
                raise MailError(f"Cannot reach Microsoft Graph: {reason}") from None
            if status == 401 and self._refresh is not None and not refreshed:
                refreshed = True
                self._token = self._fresh_token()
                continue  # the same request once more; this is not a throttling retry
            if sending and status in RETRY_STATUSES - retry_statuses:
                raise GraphError(SEND_UNCONFIRMED.format(status=status), status,
                                 _clean_code(payload))
            if status in retry_statuses:
                if attempt < MAX_RETRIES:
                    self.sleep(_wait(retry_after))
                    attempt += 1
                    continue
                raise ThrottledError(THROTTLED_MESSAGE)
            raise self._error(method, path, status, payload)
        raise ThrottledError(THROTTLED_MESSAGE)  # pragma: no cover - loop always returns

    def _fresh_token(self) -> str:
        """A new access token from the refresh callback; any failure means sign in again."""
        try:
            token = str(self._refresh() or "")  # type: ignore[misc]
        except Exception:  # the cause may quote the store; the token itself is never shown
            token = ""
        if not token:
            raise GraphError(SIGN_IN_AGAIN, 401)
        return token

    @staticmethod
    def _json(raw: bytes) -> dict:
        if not raw:
            return {}
        try:
            payload = json.loads(raw)
        except ValueError:
            raise MailError("Microsoft Graph sent a response that is not JSON.") from None
        return payload if isinstance(payload, dict) else {}

    @staticmethod
    def _error(method: str, path: str, status: int, payload) -> GraphError:
        code = _clean_code(payload)
        if status == 401:
            return GraphError(SIGN_IN_AGAIN, status, code)
        where = urlsplit(path).path
        return GraphError(f"Microsoft Graph {method} {where} failed: HTTP {status}"
                          + (f" {code}" if code else ""), status, code)

    def _batch(self, requests: list[tuple[str, str, dict | None]]) -> list[tuple[int, dict]]:
        """Run up to BATCH_SIZE requests in one $batch; retry only the throttled ones.

        If some stay throttled after the retries, raise ThrottledError whose `results` holds one
        entry per request, None for each throttled one, so the caller can keep the answers.
        """
        if not 1 <= len(requests) <= BATCH_SIZE:
            raise ValueError(f"a $batch holds 1 to {BATCH_SIZE} requests")
        subs = {}
        for index, (method, url, body) in enumerate(requests):
            method = method.upper()
            _check_request(method, url)
            if "$batch" in urlsplit(url).path:
                raise SafetyError("Refusing a $batch inside a $batch.")
            headers = {"Prefer": PREFER}
            sub = {"id": str(index + 1), "method": method, "url": url, "headers": headers}
            if body is not None:
                headers["Content-Type"] = "application/json"
                sub["body"] = body
            subs[sub["id"]] = (index, sub)
        results: list[tuple[int, dict] | None] = [None] * len(requests)
        pending = dict(subs)
        for attempt in range(MAX_RETRIES + 1):
            payload = self._request("POST", "/$batch",
                                    {"requests": [sub for _, sub in pending.values()]})
            throttled: dict = {}
            wait = 0.0
            for response in payload.get("responses") or []:
                if not isinstance(response, dict) or str(response.get("id")) not in pending:
                    continue
                key = str(response.get("id"))
                try:
                    status = int(response.get("status") or 0)
                except (TypeError, ValueError):
                    status = 0
                if status in RETRY_STATUSES:
                    throttled[key] = pending[key]
                    headers = {str(k).lower(): v
                               for k, v in (response.get("headers") or {}).items()}
                    wait = max(wait, _wait(headers.get("retry-after")))
                    continue
                body = response.get("body")
                results[pending[key][0]] = (status, body if isinstance(body, dict) else {})
            if any(results[index] is None for key, (index, _) in pending.items()
                   if key not in throttled):
                raise MailError("Microsoft Graph left part of a batch unanswered.")
            if not throttled:
                return results  # type: ignore[return-value]
            if attempt == MAX_RETRIES:
                break
            pending = throttled
            self.sleep(wait)
        error = ThrottledError(THROTTLED_MESSAGE)
        error.results = results
        raise error

    def _pages(self, path: str):
        """Yield every item of a list endpoint, following @odata.nextLink on our base only."""
        while path:
            payload = self._request("GET", path)
            yield from (item for item in payload.get("value") or [] if isinstance(item, dict))
            path = payload.get("@odata.nextLink") or ""
            if path and not path.startswith(self.base + "/"):
                raise SafetyError("Refusing a Graph next page outside the Graph base URL.")

    # --- connection -------------------------------------------------------

    def connect(self) -> "GraphClient":
        self._connected = True
        try:
            # Not GET /me: it needs User.Read, which CleanYourMail does not ask for,
            # and Graph answers 403 without it. The inbox needs only Mail.ReadWrite.
            self._request("GET", "/me/mailFolders/inbox?$select=id")
        except MailError:
            self._connected = False
            raise
        self.folders_cache = None
        return self

    def close(self) -> None:
        self._connected = False
        self._selected = None
        self._listed = {}
        self.ids.close()

    # --- folders ----------------------------------------------------------

    def _well_known(self) -> dict[str, str]:
        """Folder id -> IMAP special-use flag, found by Graph's well-known names only."""
        found = {}
        for alias, flag in WELL_KNOWN:
            try:
                body = self._request("GET", f"/me/mailFolders/{alias}")
            except GraphError as exc:
                if exc.status == 404:
                    continue  # missing means missing; never guessed by display name
                raise
            if body.get("id"):
                found[str(body["id"])] = flag
        return found

    def folders(self, refresh: bool = False) -> list[Folder]:
        if self.folders_cache is not None and not refresh:
            return self.folders_cache
        specials = self._well_known()
        folders: list[Folder] = []
        index: dict[str, str] = {}
        ambiguous: set[str] = set()

        def walk(path: str, prefix: str, depth: int) -> None:
            for item in self._pages(path + "?" + _query({"$top": PAGE_TOP})):
                folder_id = str(item.get("id") or "")
                name = str(item.get("displayName") or "")
                if not folder_id or not name:
                    continue
                flag = specials.get(folder_id)
                if flag == "\\Inbox":
                    full = "INBOX"
                else:
                    full = f"{prefix}/{name}" if prefix else name
                if "/" in name:
                    ambiguous.add(full.lower())  # reads as a nested path
                if full.lower() in index:
                    ambiguous.add(full.lower())
                    continue
                index[full.lower()] = folder_id
                folders.append(Folder(full, [flag] if flag else [], "/"))
                if depth < FOLDER_DEPTH and int(item.get("childFolderCount") or 0) > 0:
                    walk(f"/me/mailFolders/{_segment(folder_id)}/childFolders", full, depth + 1)

        walk("/me/mailFolders", "", 1)
        self._folder_ids = index
        self._ambiguous = ambiguous
        self.folders_cache = folders
        return folders

    def folder_names(self, refresh: bool = False) -> dict[str, str]:
        return {folder.name.lower(): folder.name for folder in self.folders(refresh)}

    def special(self, flag: str) -> Folder | None:
        flag = flag.lower()
        for folder in self.folders():
            if flag in {item.lower() for item in folder.flags}:
                return folder
        return None

    def resolve_special(self, flag: str, fallbacks: tuple[str, ...]) -> Folder | None:
        """Only Graph's well-known folders count; a display name is never a match."""
        return self.special(flag)

    def server_name(self, path: str) -> str:
        return path

    # --- selection --------------------------------------------------------

    def _folder_ref(self, mailbox: str) -> str:
        if mailbox.lower() == "inbox":
            return "inbox"
        self.folders()
        if mailbox.lower() in self._ambiguous:
            raise SafetyError(f"Folder path {mailbox!r} is ambiguous: two folders map to it "
                              "(a name containing '/'). Rename one in Outlook first.")
        folder_id = self._folder_ids.get(mailbox.lower())
        if folder_id is None:
            raise coded(MailError(f"Folder {mailbox!r} does not exist."), "folder_missing")
        return folder_id

    def _folder_json(self, mailbox: str) -> dict:
        ref = self._folder_ref(mailbox)
        try:
            folder = self._request("GET", f"/me/mailFolders/{_segment(ref)}")
        except GraphError as exc:
            if exc.status == 404:
                raise coded(MailError(f"Folder {mailbox!r} does not exist."),
                            "folder_missing") from None
            raise
        if not folder.get("id"):
            raise MailError(f"Folder {mailbox!r} has no id.")
        return folder

    def select(self, mailbox: str, readonly: bool = False) -> int:
        folder = self._folder_json(mailbox)
        self._selected = str(folder["id"])
        self._listed = {}
        return self.uidvalidity()

    def uidvalidity(self) -> int:
        if self._selected is None:
            return 0
        return self.ids.uidvalidity(self._selected)

    def status(self, mailbox: str) -> dict:
        folder = self._folder_json(mailbox)
        return {"messages": int(folder.get("totalItemCount") or 0),
                "unseen": int(folder.get("unreadItemCount") or 0)}

    def _require_selected(self) -> str:
        if self._selected is None:
            raise MailError("No folder selected. Call select() first.")
        return self._selected

    # --- search and fetch -------------------------------------------------

    def _list_items(self, params: dict[str, str]) -> dict[int, dict]:
        """uid -> item for the selected folder. Paging is by $skip, so a message that
        arrives or moves during the listing can be missed this run; duplicates collapse."""
        folder_id = self._require_selected()
        path = f"/me/mailFolders/{_segment(folder_id)}/messages?" + _query(params)
        return {self.ids.uid(str(item["id"])): item for item in self._pages(path)
                if item.get("id") and item.get("parentFolderId") == folder_id}

    def _list_uids(self, params: dict[str, str]) -> list[int]:
        return sorted(self._list_items({"$select": LIST_SELECT, "$top": PAGE_TOP, **params}))

    def uids(self, since=None) -> list[int]:
        """List the selected folder with full header items, kept for iter_fetch_headers."""
        params = {"$select": HEADER_SELECT, "$top": LIST_TOP}
        if since is not None:
            params["$filter"] = f"receivedDateTime ge {_iso(since)}"
        items = None
        if self._expand_ok:
            try:
                items = self._list_items({**params, "$expand": LAST_VERB_EXPAND})
            except GraphError as exc:
                if exc.status != 400:
                    raise
                # The extended reply marker is refused here; use Sent Items instead.
                self._expand_ok = False
        if items is None:
            items = self._list_items(params)
        self._listed = items
        return sorted(items)

    def _message_path(self, immutable_id: str, select: str, expand: bool) -> str:
        params = {"$select": select}
        if expand:
            params["$expand"] = LAST_VERB_EXPAND
        return f"/me/messages/{_segment(immutable_id)}?" + _query(params)

    def _iter_items(self, uids: list[int], select: str, with_flags: bool):
        """Yield (uid, item) for known UIDs whose message is still in the selected folder."""
        folder_id = self._require_selected()
        known = [(uid, self.ids.immutable_id(uid)) for uid in uids]
        known = [(uid, immutable_id) for uid, immutable_id in known if immutable_id]
        for start in range(0, len(known), BATCH_SIZE):
            chunk = known[start:start + BATCH_SIZE]
            expand = with_flags and self._expand_ok
            replies = self._batch([("GET", self._message_path(i, select, expand), None)
                                   for _, i in chunk])
            if expand and all(status == 400 for status, _ in replies):
                # The extended reply marker is refused here; use Sent Items instead.
                self._expand_ok = False
                replies = self._batch([("GET", self._message_path(i, select, False), None)
                                       for _, i in chunk])
            for (uid, _), (status, item) in zip(chunk, replies):
                if status == 200:
                    if item.get("parentFolderId") == folder_id:
                        yield uid, item
                elif status != 404:
                    raise self._error("GET", "/me/messages", status, item)

    def _answered_conversations(self) -> set[str]:
        if self._sent_conversations is None:
            path = "/me/mailFolders/sentitems/messages?" + _query(
                {"$select": SENT_SELECT, "$top": SENT_TOP})
            try:
                self._sent_conversations = {str(item["conversationId"])
                                            for item in self._pages(path)
                                            if item.get("conversationId")}
            except GraphError as exc:
                if exc.status != 404:
                    raise
                self._sent_conversations = set()
        return self._sent_conversations

    def _flags(self, item: dict) -> list[str]:
        flags = []
        if item.get("isRead"):
            flags.append("\\Seen")
        if (item.get("flag") or {}).get("flagStatus") == "flagged":
            flags.append("\\Flagged")
        properties = item.get("singleValueExtendedProperties")
        if properties is not None:
            answered = any(str(prop.get("value")) in ANSWERED_VERBS
                           for prop in properties if isinstance(prop, dict))
        elif not self._expand_ok:
            answered = str(item.get("conversationId") or "") in self._answered_conversations()
        else:
            answered = False
        if answered:
            flags.append("\\Answered")
        return flags

    def fetch_headers(self, uids: list[int], batch_size: int = 200) -> list[Fetched]:
        return list(self.iter_fetch_headers(uids, batch_size=batch_size))

    def iter_fetch_headers(self, uids: list[int], batch_size: int = 200):
        """Serve items listed by uids() once; fetch the rest in $batch groups of BATCH_SIZE.

        batch_size is accepted for MailClient parity only.
        """
        pending: list[int] = []

        def flush():
            items = self._iter_items(pending, HEADER_SELECT, with_flags=True)
            fetched = [self._fetched(uid, item) for uid, item in items]
            pending.clear()
            return fetched

        for uid in uids:
            item = self._listed.pop(uid, None)
            if item is None:
                pending.append(uid)
                if len(pending) == BATCH_SIZE:
                    yield from flush()
                continue
            if pending:
                yield from flush()
            yield self._fetched(uid, item)
        if pending:
            yield from flush()

    def _fetched(self, uid: int, item: dict) -> Fetched:
        return Fetched(uid, self._flags(item), _internaldate(item.get("receivedDateTime")),
                       0, header_block(item))

    def fetch_flags(self, uids: list[int]) -> dict[int, list[str]]:
        return {uid: self._flags(item)
                for uid, item in self._iter_items(list(uids), FLAG_SELECT, with_flags=True)}

    def message_ids(self, uids: list[int]) -> dict[int, str]:
        """Read Message-ID for the selected folder, used to verify an undo."""
        if not uids:
            return {}
        return {uid: str(item.get("internetMessageId") or "").strip().strip("<>").strip()
                for uid, item in self._iter_items(list(uids), MESSAGE_ID_SELECT,
                                                  with_flags=False)}

    def find_by_message_id(self, mailbox: str, message_id: str) -> list[int]:
        if not message_id:
            return []
        value = f"<{message_id.strip('<>')}>"
        if "\r" in value or "\n" in value:
            raise MailError("Search by Message-ID failed: line break in the Message-ID")
        self.select(mailbox, readonly=True)
        quoted = value.replace("'", "''")
        return self._list_uids({"$filter": f"internetMessageId eq '{quoted}'"})

    # --- folder creation and moves ----------------------------------------

    def _create_folder(self, parent_id: str | None, name: str) -> None:
        path = ("/me/mailFolders" if parent_id is None
                else f"/me/mailFolders/{_segment(parent_id)}/childFolders")
        try:
            self._request("POST", path, {"displayName": name})
        except GraphError as exc:
            if exc.status != 409:
                raise  # 409: it exists already (another run or the Outlook app made it)

    def ensure_folder(self, name: str) -> str:
        """Create the folder and any missing parents under the top level. Returns the path."""
        name = name.strip("/")
        if any(ord(ch) < 32 or ch == "\x7f" for ch in name):
            raise MailError(f"Invalid folder name {name!r}: control characters")
        if name.count("/") + 1 > FOLDER_DEPTH:
            raise MailError(f"Folder path {name!r} is deeper than {FOLDER_DEPTH} levels.")
        parts = []
        for part in name.split("/"):
            try:
                parts.append(safe_folder_name(part))
            except ValueError as exc:
                raise MailError(f"Invalid folder name {name!r}: {exc}") from exc
        self.folders()
        for end in range(1, len(parts) + 1):
            if "/".join(parts[:end]).lower() in self._ambiguous:
                raise SafetyError(f"Folder path {'/'.join(parts[:end])!r} collides with another "
                                  "folder (a name containing '/'). Rename it in Outlook first.")
        prefix = ""
        for part in parts:
            parent = prefix
            prefix = f"{prefix}/{part}" if prefix else part
            if prefix.lower() in self._folder_ids:
                continue
            self._create_folder(self._folder_ids[parent.lower()] if parent else None, part)
            self.folders(refresh=True)
            if prefix.lower() not in self._folder_ids:
                raise MailError(f"Could not create folder {prefix!r}.")
        if prefix.lower() in self._ambiguous:
            raise SafetyError(f"Folder path {prefix!r} became ambiguous while creating it.")
        return next(f.name for f in self.folders() if f.name.lower() == prefix.lower())

    def move(self, uids: list[int], destination: str) -> dict[int, int]:
        """Move messages of the selected folder. Returns {uid: new uid} for those moved."""
        if not uids:
            return {}
        destination_id = self._folder_ref(destination)
        moved: dict[int, int] = {}
        known = [(uid, self.ids.immutable_id(uid)) for uid in uids]
        by_uid = {uid: item for uid, item in
                  self._iter_items([u for u, i in known if i], FLAG_SELECT, with_flags=False)}
        # Graph has no conditional move: a message can still leave between this check and the POST.
        pending = [(uid, immutable_id) for uid, immutable_id in known
                   if immutable_id and uid in by_uid]
        for start in range(0, len(pending), BATCH_SIZE):
            chunk = pending[start:start + BATCH_SIZE]
            try:
                replies = self._batch([("POST", f"/me/messages/{_segment(i)}/move",
                                        {"destinationId": destination_id}) for _, i in chunk])
                throttled = False
            except ThrottledError as exc:
                replies = getattr(exc, "results", None)
                if replies is None or all(reply is None for reply in replies):
                    if moved:
                        break  # report what moved; the caller journals it as incomplete
                    raise
                throttled = True
            except MailError:
                if moved:
                    break
                raise
            for (uid, _), reply in zip(chunk, replies):
                if reply is None:
                    continue  # throttled: it stays in the source
                status, body = reply
                if status != 201:
                    continue  # stays in the source; the caller sees it missing
                new_id = str(body.get("id") or "")
                moved[uid] = self.ids.uid(new_id) if new_id else uid
            if throttled:
                break  # report what moved; the caller journals it as incomplete
        return moved

    def send_mail(self, to: list[str], subject: str, body: str) -> None:
        """Send one plain-text message as the signed-in user (Graph answers 202, empty body)."""
        self._request("POST", SEND_PATH, {
            "message": {
                "subject": subject,
                "body": {"contentType": "Text", "content": body},
                "toRecipients": [{"emailAddress": {"address": item}} for item in to],
            },
            "saveToSentItems": True,
        })

    def unmark_deleted(self, uids: list[int]) -> None:
        """Graph has no Deleted flag, so there is nothing to undo."""

    def id_for(self, uid: int) -> str:
        immutable_id = self.ids.immutable_id(uid)
        if immutable_id is None:
            raise MailError(f"Unknown message UID {uid}.")
        return immutable_id

    def remember(self, graph_ids: dict[str, str]) -> None:
        """Re-seed uid -> Graph id mappings from the journal."""
        for uid, immutable_id in graph_ids.items():
            try:
                self.ids.adopt(int(uid), str(immutable_id))
            except ValueError as exc:
                raise MailError(str(exc)) from None

    def remap_entry(self, entry: dict) -> dict:
        """A journal move entry with its UIDs translated to the current IdMap.

        The local map can be deleted or rebuilt (a rescan hands out small UIDs again), so
        journaled UIDs are only trusted through the entry's graph_ids. A UID without a
        Graph id becomes a negative placeholder: never a real UID, so undo looks it up by
        Message-ID instead. Message-ID verification is unchanged.
        """
        graph_ids = {str(k): str(v) for k, v in (entry.get("graph_ids") or {}).items() if v}
        if not graph_ids:
            return entry

        def current(uid) -> int:
            immutable_id = graph_ids.get(str(uid))
            return self.ids.uid(immutable_id) if immutable_id else -abs(int(uid))

        mapping = {}
        for old, new in (entry.get("mapping") or {}).items():
            if str(old) in graph_ids and str(new) in graph_ids:
                mapping[str(current(old))] = current(new)
        messages = [{**item, "uid": current(item["uid"])} if item.get("uid") is not None
                    else dict(item) for item in entry.get("messages") or []]
        return {**entry, "uids": [current(uid) for uid in entry.get("uids") or []],
                "mapping": mapping, "messages": messages}

    def archive(self, uids: list[int]) -> None:
        raise SafetyError("archive by label removal is Gmail only")

    def add_inbox_label(self, uids: list[int]) -> None:
        raise SafetyError("add_inbox_label is Gmail only")

    def gm_msgids(self, uids: list[int]) -> dict[int, str]:
        raise SafetyError("gm_msgids is Gmail only")

    def find_by_gm_msgid(self, message_id: str) -> list[int]:
        raise SafetyError("find_by_gm_msgid is Gmail only")
