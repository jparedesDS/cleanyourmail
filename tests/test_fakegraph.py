from __future__ import annotations

import json
import unittest
import urllib.error
import urllib.parse
import urllib.request

import helpers  # noqa: F401

from fakegraph import HEADER_SELECT, FakeGraphServer, FakeGraphState


IMMUTABLE = {"Prefer": 'IdType="ImmutableId"'}
JSON = {"Content-Type": "application/json"}


def call(server, method, path, body=None, token="tok", headers=None):
    """Return (status, headers, parsed JSON or None)."""
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(path if path.startswith("http") else server.base + path,
                                     data=data, method=method)
    if token is not None:
        request.add_header("Authorization", f"Bearer {token}")
    if data is not None:
        request.add_header("Content-Type", "application/json")
    for name, value in (headers or {}).items():
        request.add_header(name, value)
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            raw = response.read()
            return response.status, response.headers, json.loads(raw) if raw else None
    except urllib.error.HTTPError as error:
        with error:
            raw = error.read()
        return error.code, error.headers, json.loads(raw) if raw else None


class FakeGraphTest(unittest.TestCase):
    def setUp(self):
        self.state = FakeGraphState()
        # These tests use GET /me as a cheap 200 endpoint for batching and throttling.
        self.state.me_requires_user_read = False
        self.server = FakeGraphServer(self.state)
        self.server.__enter__()
        self.addCleanup(self.server.__exit__, None, None, None)

    def test_me_needs_user_read_by_default(self):
        # Real Graph answers GET /me with 403 for a token with only Mail.* scopes.
        self.state.me_requires_user_read = True
        self.assertEqual(call(self.server, "GET", "/me")[0], 403)
        self.assertEqual(call(self.server, "GET", "/me/mailFolders/inbox")[0], 200)

    def add(self, n, **kwargs):
        headers = [("From", f"Shop {n} <shop{n}@example.com>"), ("Subject", f"Offer {n}"),
                   ("Message-ID", f"<m{n}@example.com>")]
        return self.state.add_message(headers=headers, received=f"2026-01-{n:02d}T10:00:00Z",
                                      **kwargs)

    def test_paging_returns_every_message_once(self):
        ids = [self.add(n) for n in range(1, 8)]
        seen = []
        url = "/me/mailFolders/inbox/messages?$select=id&$top=3"
        pages = 0
        while url:
            status, _, body = call(self.server, "GET", url)
            self.assertEqual(status, 200)
            seen += [item["id"] for item in body["value"]]
            url = body.get("@odata.nextLink")
            pages += 1
        self.assertEqual(sorted(seen), sorted(ids))
        self.assertEqual(pages, 3)

    def test_move_keeps_id_and_changes_parent(self):
        message_id = self.add(1)
        junk = call(self.server, "GET", "/me/mailFolders/junkemail")[2]["id"]
        status, _, body = call(self.server, "POST", f"/me/messages/{message_id}/move",
                               {"destinationId": "junkemail"}, headers=IMMUTABLE)
        self.assertEqual(status, 201)
        self.assertEqual(body["id"], message_id)
        self.assertEqual(body["parentFolderId"], junk)
        self.assertEqual(self.state.messages[message_id]["parentFolderId"], junk)
        self.assertEqual(call(self.server, "POST", f"/me/messages/{message_id}/move",
                              {"destinationId": "nope"}, headers=IMMUTABLE)[0], 404)
        self.state.fail_move_ids.add(message_id)
        self.assertEqual(call(self.server, "POST", f"/me/messages/{message_id}/move",
                              {"destinationId": "inbox"}, headers=IMMUTABLE)[0], 404)

    def test_move_without_immutable_prefer_changes_id(self):
        old = self.add(1)
        status, _, body = call(self.server, "POST", f"/me/messages/{old}/move",
                               {"destinationId": "archive"})
        self.assertEqual(status, 201)
        self.assertNotEqual(body["id"], old)
        self.assertNotIn(old, self.state.messages)
        self.assertIn(body["id"], self.state.messages)
        self.assertEqual(call(self.server, "GET", f"/me/messages/{old}")[0], 404)

    def test_throttle_then_ok(self):
        self.state.throttle_next(1, retry_after=3)
        status, headers, body = call(self.server, "GET", "/me")
        self.assertEqual(status, 429)
        self.assertEqual(headers["Retry-After"], "3")
        self.assertIn("code", body["error"])
        self.assertEqual(call(self.server, "GET", "/me")[0], 200)

    def test_batch_matches_ids_and_records_sub_requests(self):
        message_id = self.add(1)
        status, _, body = call(self.server, "POST", "/$batch", {"requests": [
            {"id": "a", "method": "GET", "url": "/me"},
            {"id": "b", "method": "POST", "url": f"/me/messages/{message_id}/move",
             "body": {"destinationId": "archive"}, "headers": {**JSON, **IMMUTABLE}},
            {"id": "c", "method": "GET", "url": "/me/messages/missing"},
        ]})
        self.assertEqual(status, 200)
        self.assertEqual([r["id"] for r in body["responses"]], ["a", "b", "c"])
        self.assertEqual([r["status"] for r in body["responses"]], [200, 201, 404])
        self.assertIn(("POST", f"/me/messages/{message_id}/move"), self.state.requests)

    def test_batch_validation(self):
        message_id = self.add(1)
        move = f"/me/messages/{message_id}/move"
        batch = lambda reqs: call(self.server, "POST", "/$batch", {"requests": reqs})  # noqa: E731
        _, _, body = batch([
            {"id": "1", "method": "POST", "url": move, "body": {"destinationId": "archive"}},
            {"id": "2", "method": "GET", "url": "/v1.0/me"},
            {"id": "3", "method": "GET", "url": "http://127.0.0.1/v1.0/me"},
            {"id": "4", "method": "GET", "url": "/me"}])
        self.assertEqual([r["status"] for r in body["responses"]], [400, 400, 400, 200])
        self.assertEqual(self.state.messages[message_id]["parentFolderId"], "folder-inbox")
        dup = [{"id": "x", "method": "GET", "url": "/me"}] * 2
        self.assertEqual(batch(dup)[0], 400)
        self.assertEqual(batch([])[0], 400)
        many = [{"id": str(i), "method": "GET", "url": "/me"} for i in range(21)]
        self.assertEqual(batch(many)[0], 400)

    def test_batch_envelope_throttle(self):
        self.state.throttle_next(1, retry_after=4, envelope=True)
        req = {"requests": [{"id": "1", "method": "GET", "url": "/me"}]}
        status, headers, _ = call(self.server, "POST", "/$batch", req)
        self.assertEqual((status, headers["Retry-After"]), (429, "4"))
        self.assertEqual(call(self.server, "POST", "/$batch", req)[0], 200)

    def test_batch_throttled_sub_request(self):
        self.state.throttle_next(1, retry_after=2)
        _, _, body = call(self.server, "POST", "/$batch", {"requests": [
            {"id": "1", "method": "GET", "url": "/me"},
            {"id": "2", "method": "GET", "url": "/me"}]})
        first, second = body["responses"]
        self.assertEqual(first["status"], 429)
        self.assertEqual(first["headers"]["Retry-After"], "2")
        self.assertEqual(second["status"], 200)

    def test_delete_is_405_and_recorded(self):
        message_id = self.add(1)
        status, _, _ = call(self.server, "DELETE", f"/me/messages/{message_id}")
        self.assertEqual(status, 405)
        self.assertIn(("DELETE", f"/me/messages/{message_id}"), self.state.requests)
        self.assertIn(message_id, self.state.messages)

    def test_select_shapes_and_forbidden_fields(self):
        message_id = self.add(1, flagged=True, is_read=True)
        status, _, body = call(self.server, "GET",
                               f"/me/messages/{message_id}?$select={HEADER_SELECT}")
        self.assertEqual(status, 200)
        self.assertEqual(body["from"], {"emailAddress": {"name": "Shop 1",
                                                         "address": "shop1@example.com"}})
        self.assertEqual(body["flag"], {"flagStatus": "flagged"})
        self.assertTrue(body["isRead"])
        self.assertEqual(body["internetMessageId"], "<m1@example.com>")
        self.assertIn({"name": "Subject", "value": "Offer 1"}, body["internetMessageHeaders"])
        self.assertNotIn("body", body)
        for field in ("body", "bodyPreview", "uniqueBody", "attachments"):
            status, _, body = call(self.server, "GET", f"/me/messages/{message_id}?$select={field}")
            self.assertEqual(status, 400)
            self.assertIn("code", body["error"])
        self.assertEqual(call(self.server, "GET", f"/me/messages/{message_id}/$value")[0], 400)
        self.assertEqual(call(self.server, "GET", f"/me/messages/{message_id}/mime")[0], 400)

    def test_filters(self):
        for n in (1, 2, 3):
            self.add(n)
        flt = urllib.parse.quote("receivedDateTime ge 2026-01-02T00:00:00Z")
        _, _, body = call(self.server, "GET",
                          f"/me/mailFolders/inbox/messages?$select=id,subject&$filter={flt}")
        self.assertEqual(sorted(m["subject"] for m in body["value"]), ["Offer 2", "Offer 3"])
        odd = self.state.add_message(headers=[("Message-ID", "<o'brien@x>")],
                                     received="2026-01-04T00:00:00Z")
        flt = urllib.parse.quote("internetMessageId eq '<o''brien@x>'")
        _, _, body = call(self.server, "GET", f"/me/mailFolders/inbox/messages?$filter={flt}")
        self.assertEqual([m["id"] for m in body["value"]], [odd])

    def test_naive_timestamps_are_utc(self):
        mid = self.state.add_message(received="2026-01-02T10:00:00")
        flt = urllib.parse.quote("receivedDateTime ge 2026-01-02T10:00:00Z")
        _, _, body = call(self.server, "GET", f"/me/mailFolders/inbox/messages?$filter={flt}")
        self.assertEqual([m["id"] for m in body["value"]], [mid])

    def test_extended_property_expand(self):
        with_verb = self.add(1, last_verb=102)
        self.add(2)
        expand = urllib.parse.quote("singleValueExtendedProperties($filter=id eq 'Integer 0x1081')")
        _, _, body = call(self.server, "GET",
                          f"/me/mailFolders/inbox/messages?$select=id&$expand={expand}")
        by_id = {m["id"]: m for m in body["value"]}
        self.assertEqual(by_id[with_verb]["singleValueExtendedProperties"],
                         [{"id": "Integer 0x1081", "value": "102"}])
        self.assertEqual(sum("singleValueExtendedProperties" in m for m in body["value"]), 1)
        self.state.reject_extended_props = True
        status, _, _ = call(self.server, "GET",
                            f"/me/mailFolders/inbox/messages?$select=id&$expand={expand}")
        self.assertEqual(status, 400)

    def test_folders(self):
        _, _, body = call(self.server, "GET", "/me/mailFolders")
        self.assertTrue(all("wellKnownName" not in f for f in body["value"]))
        for alias in ("inbox", "junkemail", "deleteditems", "archive", "sentitems"):
            _, _, folder = call(self.server, "GET", f"/me/mailFolders/{alias}")
            self.assertIn(folder["id"], {f["id"] for f in body["value"]})
            self.assertNotIn("wellKnownName", folder)
        _, _, kids = call(self.server, "GET", "/me/mailFolders/msgfolderroot/childFolders")
        self.assertEqual(len(kids["value"]), len(body["value"]))
        names = {f["displayName"] for f in body["value"]}
        self.assertIn("Bandeja de entrada", names)
        self.assertIn("Correo no deseado", names)
        status, _, created = call(self.server, "POST", "/me/mailFolders", {"displayName": "News"})
        self.assertEqual(status, 201)
        self.assertEqual(call(self.server, "POST", "/me/mailFolders",
                              {"displayName": "News"})[0], 409)
        status, _, child = call(self.server, "POST",
                                f"/me/mailFolders/{created['id']}/childFolders",
                                {"displayName": "Sub"})
        self.assertEqual(status, 201)
        self.assertEqual(child["parentFolderId"], created["id"])
        _, _, kids = call(self.server, "GET", f"/me/mailFolders/{created['id']}/childFolders")
        self.assertEqual([k["displayName"] for k in kids["value"]], ["Sub"])
        _, _, top = call(self.server, "GET", "/me/mailFolders")
        self.assertNotIn("Sub", [f["displayName"] for f in top["value"]])
        _, _, again = call(self.server, "GET", f"/me/mailFolders/{created['id']}")
        self.assertEqual(again["childFolderCount"], 1)

    def test_auth_and_deny_all(self):
        status, _, body = call(self.server, "GET", "/me", token=None)
        self.assertEqual((status, body["error"]["code"]), (401, "InvalidAuthenticationToken"))
        self.state.deny_all_status = 403
        status, _, body = call(self.server, "GET", "/me")
        self.assertEqual((status, body["error"]["code"]), (403, "ErrorAccessDenied"))
        self.state.deny_all_status = None
        self.state.address = "other@outlook.com"
        _, _, me = call(self.server, "GET", "/me")
        self.assertEqual(me["mail"], "other@outlook.com")

    def test_send_mail_recorded(self):
        payload = {"message": {"subject": "x"}}
        status, _, _ = call(self.server, "POST", "/me/sendMail", payload)
        self.assertEqual(status, 202)
        self.assertEqual(self.state.sent, [payload])


if __name__ == "__main__":
    unittest.main()
