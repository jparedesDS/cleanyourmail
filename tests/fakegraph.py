"""A tiny in-process Microsoft Graph (v1.0) mail server for tests. No real mail involved.

Recorded paths in ``state.requests`` are relative to the base URL (no ``/v1.0`` prefix), the same
form a ``$batch`` sub-request uses.
"""
from __future__ import annotations

import json
import re
import threading
from datetime import datetime, timezone
from email.utils import parseaddr
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, unquote, urlencode, urlsplit

HEADER_SELECT = ("id,parentFolderId,receivedDateTime,isRead,flag,internetMessageId,"
                 "conversationId,from,sender,toRecipients,subject,internetMessageHeaders")
FORBIDDEN_FIELDS = {"body", "bodypreview", "uniquebody", "attachments"}
ROOT_ID = "msgfolderroot"
PAGE_SIZE = 10
BATCH_LIMIT = 20
LAST_VERB_PROPERTY = "Integer 0x1081"
ERROR_CODES = {400: "ErrorInvalidRequest", 401: "InvalidAuthenticationToken",
               403: "ErrorAccessDenied", 404: "ErrorItemNotFound", 405: "ErrorInvalidMethod",
               409: "ErrorFolderExists", 429: "ActivityLimitReached"}
DEFAULT_FOLDERS = (("inbox", "Bandeja de entrada"), ("junkemail", "Correo no deseado"),
                   ("deleteditems", "Elementos eliminados"), ("archive", "Archivo"),
                   ("sentitems", "Elementos enviados"))


def _address(value: str) -> dict:
    name, address = parseaddr(value)
    return {"emailAddress": {"name": name, "address": address}}


class FakeGraphState:
    def __init__(self, address: str = "tester@outlook.com"):
        self.address = address
        self.lock = threading.RLock()
        self.base = ""  # set by FakeGraphServer; used for @odata.nextLink
        self.folders: dict[str, dict] = {}
        self.messages: dict[str, dict] = {}
        self.requests: list[tuple[str, str]] = []
        self.sent: list[dict] = []
        self.fail_move_ids: set[str] = set()
        self.reject_extended_props = False
        # Real Graph answers GET /me with 403 when the token has only Mail.* scopes
        # (User.Read is not requested). Keep the fake as strict by default.
        self.me_requires_user_read = True
        # Answer every top-level request with this status (e.g. 403 to simulate blocked consent).
        self.deny_all_status: int | None = None
        self._throttle = [0, 429, 0, False]
        self._token_uses: dict[str, int] = {}  # token -> requests left before it expires
        self._counter = 0
        for well_known, name in DEFAULT_FOLDERS:
            self.folders[f"folder-{well_known}"] = {
                "displayName": name, "parentFolderId": ROOT_ID, "wellKnownName": well_known}

    def record(self, method: str, target: str) -> None:
        split = urlsplit(target)
        path = split.path.removeprefix("/v1.0")
        self.requests.append((method, path + (f"?{split.query}" if split.query else "")))

    def throttle_next(self, n: int, status: int = 429, retry_after: int = 0,
                      envelope: bool = False) -> None:
        """Answer the next n requests with `status` and Retry-After.

        By default each non-$batch request (including each $batch sub-request) consumes one.
        With envelope=True only the top-level $batch calls themselves are throttled instead.
        """
        with self.lock:
            self._throttle = [n, status, retry_after, envelope]

    def expire_token(self, token: str, after: int) -> None:
        """Accept `token` for `after` more top-level requests, then answer 401."""
        with self.lock:
            self._token_uses[token] = after

    def token_expired(self, token: str) -> bool:
        with self.lock:
            if token not in self._token_uses:
                return False
            if self._token_uses[token] <= 0:
                return True
            self._token_uses[token] -= 1
            return False

    def _next_id(self, prefix: str) -> str:
        self._counter += 1
        return f"{prefix}{self._counter:06d}="

    def resolve_folder(self, ref: str) -> str | None:
        """Map a folder id or well-known alias to a folder id (None if unknown)."""
        if ref in self.folders:
            return ref
        for folder_id, folder in self.folders.items():
            if folder.get("wellKnownName") == ref.lower():
                return folder_id
        return None

    def add_folder(self, name: str, parent: str = ROOT_ID) -> str:
        folder_id = self._next_id("AAFolder")
        self.folders[folder_id] = {"displayName": name, "parentFolderId": parent}
        return folder_id

    def add_message(self, folder: str = "inbox", headers: list[tuple[str, str]] | None = None,
                    received: str = "2026-01-01T00:00:00Z", is_read: bool = False,
                    flagged: bool = False, conversation_id: str | None = None,
                    last_verb: int | None = None, headers_hidden: bool = False) -> str:
        with self.lock:
            folder_id = self.resolve_folder(folder)
            if folder_id is None:
                raise KeyError(folder)
            headers = list(headers or [])
            first = {}
            for name, value in headers:
                first.setdefault(name.lower(), value)
            message_id = self._next_id("AAMk")
            message = {
                "id": message_id, "parentFolderId": folder_id, "receivedDateTime": received,
                "isRead": is_read,
                "flag": {"flagStatus": "flagged" if flagged else "notFlagged"},
                "internetMessageId": first.get("message-id"),
                "conversationId": conversation_id or f"conv-{message_id}",
                "toRecipients": [_address(part) for part in first["to"].split(",")]
                if "to" in first else [],
                "subject": first.get("subject", ""),
                "internetMessageHeaders": [] if headers_hidden
                else [{"name": n, "value": v} for n, v in headers],
                "lastVerb": last_verb,
            }
            if "from" in first:
                message["from"] = _address(first["from"])
                message["sender"] = _address(first.get("sender", first["from"]))
            self.messages[message_id] = message
            return message_id

    # -- rendering -------------------------------------------------------------------------

    def folder_json(self, folder_id: str) -> dict:
        folder = self.folders[folder_id]
        mine = [m for m in self.messages.values() if m["parentFolderId"] == folder_id]
        result = {
            "id": folder_id, "displayName": folder["displayName"],
            "parentFolderId": folder["parentFolderId"],
            "childFolderCount": sum(f["parentFolderId"] == folder_id
                                    for f in self.folders.values()),
            "totalItemCount": len(mine),
            "unreadItemCount": sum(not m["isRead"] for m in mine),
        }
        return result

    def message_json(self, message: dict, select: list[str] | None, expand: bool) -> dict:
        if select:
            keys = ["id"] + [k for k in select if k != "id"]
        else:
            keys = [k for k in HEADER_SELECT.split(",") if k != "internetMessageHeaders"]
        result = {k: message[k] for k in keys if message.get(k) is not None}
        if expand and message.get("lastVerb") is not None:
            result["singleValueExtendedProperties"] = [
                {"id": LAST_VERB_PROPERTY, "value": str(message["lastVerb"])}]
        return result


class _Reply:
    def __init__(self, status: int, body: dict | None = None, headers: dict | None = None):
        self.status = status
        self.body = body
        self.headers = headers or {}


def _error(status: int, message: str = "", code: str | None = None,
           headers: dict | None = None) -> _Reply:
    code = code or ERROR_CODES.get(status, "generalException")
    return _Reply(status, {"error": {"code": code, "message": message or code}}, headers)


def _parse_time(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


class _Router:
    """All Graph semantics. Called with state.lock held."""

    def __init__(self, state: FakeGraphState):
        self.state = state

    def handle(self, method: str, target: str, body, in_batch: bool = False,
               headers: dict | None = None) -> _Reply:
        state = self.state
        self.headers = {k.lower(): str(v) for k, v in (headers or {}).items()}
        split = urlsplit(target)
        path = split.path.removeprefix("/v1.0")
        state.record(method, target)
        query = dict(parse_qsl(split.query, keep_blank_values=True))
        parts = [unquote(p) for p in path.split("/") if p]
        lowered = path.lower()
        if "/$value" in lowered or lowered.endswith("/mime") or "/mime/" in lowered:
            return _error(400, "Raw message content is not served by this fake.")
        if parts == ["$batch"]:
            if in_batch or method != "POST":
                return _error(400 if in_batch else 405)
            throttle = state._throttle
            if throttle[3] and throttle[0] > 0:
                throttle[0] -= 1
                return _error(throttle[1], headers={"Retry-After": str(throttle[2])})
            return self.batch(body)
        throttle = state._throttle
        if not throttle[3] and throttle[0] > 0:
            throttle[0] -= 1
            return _error(throttle[1], headers={"Retry-After": str(throttle[2])})
        route = self.route(method, parts)
        if route is None:
            return _error(405, f"{method} {path} is not supported by the fake.")
        return route(parts, query, body, split.path)

    def route(self, method: str, parts: list[str]):
        n = len(parts)
        if parts[:1] != ["me"]:
            return None
        if method == "GET":
            if n == 1:
                return self.me
            if parts[1] == "mailFolders":
                if n == 2:
                    return self.top_folders
                if n == 3:
                    return self.get_folder
                if n == 4 and parts[3] == "childFolders":
                    return self.child_folders
                if n == 4 and parts[3] == "messages":
                    return self.folder_messages
            if parts[1] == "messages" and n == 3:
                return self.get_message
        elif method == "POST":
            if parts[1:] == ["mailFolders"]:
                return self.create_folder
            if n == 4 and parts[1] == "mailFolders" and parts[3] == "childFolders":
                return self.create_folder
            if n == 4 and parts[1] == "messages" and parts[3] == "move":
                return self.move
            if parts[1:] == ["sendMail"]:
                return self.send_mail
        return None

    # -- helpers ---------------------------------------------------------------------------

    @staticmethod
    def _select(query: dict) -> tuple[list[str] | None, _Reply | None]:
        raw = query.get("$select")
        if not raw:
            return None, None
        fields = [f.strip() for f in raw.split(",") if f.strip()]
        for field in fields:
            if field.lower() in FORBIDDEN_FIELDS:
                return None, _error(400, f"Field '{field}' is not allowed (headers only).")
        return fields, None

    def _expand(self, query: dict) -> tuple[bool, _Reply | None]:
        raw = query.get("$expand")
        if not raw:
            return False, None
        if self.state.reject_extended_props or "singleValueExtendedProperties" not in raw \
                or LAST_VERB_PROPERTY not in raw:
            return False, _error(400, "Extended properties are not supported here.")
        return True, None

    def _page(self, items: list[dict], query: dict, path: str) -> _Reply:
        try:
            top = int(query.get("$top", PAGE_SIZE))
            skip = int(query.get("$skip", 0))
        except ValueError:
            return _error(400, "Bad paging parameter.")
        window = items[skip:skip + top]
        body: dict = {"value": window}
        if skip + top < len(items):
            params = dict(query)
            params["$skip"] = str(skip + top)
            body["@odata.nextLink"] = f"{self.state.base}{path[len('/v1.0'):]}?{urlencode(params)}" \
                if path.startswith("/v1.0") else f"{self.state.base}{path}?{urlencode(params)}"
        return _Reply(200, body)

    def _folder_id(self, ref: str) -> str | None:
        return ROOT_ID if ref == ROOT_ID else self.state.resolve_folder(ref)

    # -- routes ----------------------------------------------------------------------------

    def me(self, parts, query, body, path):
        if self.state.me_requires_user_read:
            return _Reply(403, {"error": {"code": "UnknownError", "message": ""}})
        address = self.state.address
        return _Reply(200, {"id": "user-1", "mail": address, "userPrincipalName": address})

    def top_folders(self, parts, query, body, path):
        state = self.state
        items = [state.folder_json(i) for i, f in state.folders.items()
                 if f["parentFolderId"] == ROOT_ID]
        return self._page(items, query, path)

    def get_folder(self, parts, query, body, path):
        folder_id = self.state.resolve_folder(parts[2])
        if folder_id is None:
            return _error(404, "Folder not found.")
        return _Reply(200, self.state.folder_json(folder_id))

    def child_folders(self, parts, query, body, path):
        state = self.state
        folder_id = self._folder_id(parts[2])
        if folder_id is None:
            return _error(404, "Folder not found.")
        items = [state.folder_json(i) for i, f in state.folders.items()
                 if f["parentFolderId"] == folder_id]
        return self._page(items, query, path)

    def create_folder(self, parts, query, body, path):
        state = self.state
        parent = ROOT_ID if len(parts) == 2 else self._folder_id(parts[2])
        if parent is None:
            return _error(404, "Parent folder not found.")
        name = (body or {}).get("displayName") if isinstance(body, dict) else None
        if not name:
            return _error(400, "displayName is required.")
        if any(f["parentFolderId"] == parent and f["displayName"].lower() == name.lower()
               for f in state.folders.values()):
            return _error(409, "A folder with that name already exists.")
        return _Reply(201, state.folder_json(state.add_folder(name, parent)))

    def folder_messages(self, parts, query, body, path):
        state = self.state
        folder_id = state.resolve_folder(parts[2])
        if folder_id is None:
            return _error(404, "Folder not found.")
        select, bad = self._select(query)
        if bad:
            return bad
        expand, bad = self._expand(query)
        if bad:
            return bad
        items = [m for m in state.messages.values() if m["parentFolderId"] == folder_id]
        flt = query.get("$filter")
        if flt:
            since = re.fullmatch(r"receivedDateTime ge (\S+)", flt)
            by_id = re.fullmatch(r"internetMessageId eq '((?:[^']|'')*)'", flt)
            if since:
                try:
                    cutoff = _parse_time(since.group(1))
                    items = [m for m in items if _parse_time(m["receivedDateTime"]) >= cutoff]
                except ValueError:
                    return _error(400, "Bad date in $filter.")
            elif by_id:
                wanted = by_id.group(1).replace("''", "'")
                items = [m for m in items if m.get("internetMessageId") == wanted]
            else:
                return _error(400, "Unsupported $filter.")
        items = [state.message_json(m, select, expand) for m in items]
        return self._page(items, query, path)

    def get_message(self, parts, query, body, path):
        state = self.state
        message = state.messages.get(parts[2])
        if message is None:
            return _error(404, "Message not found.")
        select, bad = self._select(query)
        if bad:
            return bad
        expand, bad = self._expand(query)
        if bad:
            return bad
        return _Reply(200, state.message_json(message, select, expand))

    def move(self, parts, query, body, path):
        state = self.state
        message = state.messages.get(parts[2])
        if message is None or parts[2] in state.fail_move_ids:
            return _error(404, "Message not found.")
        destination = (body or {}).get("destinationId") if isinstance(body, dict) else None
        target = self._folder_id(destination) if destination else None
        if target is None or target == ROOT_ID:
            return _error(404, "Destination folder not found.")
        message["parentFolderId"] = target
        if "immutableid" not in self.headers.get("prefer", "").lower():
            # Without Prefer: IdType="ImmutableId", real Graph's mutable ids change on move.
            del state.messages[parts[2]]
            message["id"] = state._next_id("AAMkMoved")
            state.messages[message["id"]] = message
        return _Reply(201, state.message_json(message, None, False))

    def send_mail(self, parts, query, body, path):
        self.state.sent.append(body)
        return _Reply(202)

    def batch(self, body) -> _Reply:
        requests = body.get("requests") if isinstance(body, dict) else None
        if not isinstance(requests, list) or not 1 <= len(requests) <= BATCH_LIMIT:
            return _error(400, "Batch must hold 1 to 20 requests.")
        if not all(isinstance(sub, dict) for sub in requests):
            return _error(400, "Malformed batch request.")
        ids = [sub.get("id") for sub in requests]
        if len(set(map(str, ids))) != len(ids):
            return _error(400, "Duplicate batch request ids.")
        responses = []
        for sub in requests:
            url = str(sub.get("url", ""))
            sub_headers = {str(k).lower(): str(v) for k, v in (sub.get("headers") or {}).items()}
            if not url.startswith("/") or url.lower().startswith("/v1.0/"):
                reply = _error(400, "Batch url must be relative to the API version.")
                self.state.record(str(sub.get("method", "GET")).upper(), url)
            elif sub.get("body") is not None and                     "application/json" not in sub_headers.get("content-type", "").lower():
                reply = _error(400, "A batch request with a body needs Content-Type: "
                                    "application/json.")
                self.state.record(str(sub.get("method", "GET")).upper(), url)
            else:
                reply = self.handle(str(sub.get("method", "GET")).upper(), url,
                                    sub.get("body"), in_batch=True, headers=sub_headers)
            item = {"id": sub.get("id"), "status": reply.status, "body": reply.body}
            if reply.headers:
                item["headers"] = reply.headers
            responses.append(item)
        return _Reply(200, {"responses": responses})


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):  # noqa: A002 - keep test output quiet
        pass

    def _serve(self):
        state: FakeGraphState = self.server.state
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        try:
            body = json.loads(raw) if raw else None
        except ValueError:
            body = None
        with state.lock:
            auth = self.headers.get("Authorization", "")
            if not auth.startswith("Bearer ") or not auth[7:].strip():
                state.record(self.command, self.path)
                reply = _error(401, "Access token is empty.")
            elif state.token_expired(auth[7:].strip()):
                state.record(self.command, self.path)
                reply = _error(401, "Lifetime validation failed, the token is expired.")
            elif state.deny_all_status:
                state.record(self.command, self.path)
                reply = _error(state.deny_all_status)
            else:
                reply = _Router(state).handle(self.command, self.path, body,
                                             headers=dict(self.headers.items()))
        payload = json.dumps(reply.body).encode() if reply.body is not None else b""
        self.send_response(reply.status)
        for name, value in reply.headers.items():
            self.send_header(name, value)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = do_HEAD = _serve


class FakeGraphServer:
    def __init__(self, state: FakeGraphState):
        self.state = state
        self.httpd: ThreadingHTTPServer | None = None
        self.thread: threading.Thread | None = None
        self.base = ""

    def __enter__(self) -> "FakeGraphServer":
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self.httpd.daemon_threads = True
        self.httpd.state = self.state
        self.base = f"http://127.0.0.1:{self.httpd.server_address[1]}/v1.0"
        self.state.base = self.base
        self.thread = threading.Thread(target=self.httpd.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
        self.thread.start()
        return self

    def __exit__(self, *exc) -> None:
        if self.httpd is not None:
            self.httpd.shutdown()
            self.httpd.server_close()
        if self.thread is not None:
            self.thread.join(timeout=5)
