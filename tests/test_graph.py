from __future__ import annotations

import datetime as dt
import unittest
from unittest import mock
from urllib.parse import parse_qsl, urlsplit

from helpers import TempDir

from fakegraph import FakeGraphServer, FakeGraphState

import graph
from config import Account
from graph import HEADER_SELECT, GraphClient, ThrottledError, header_block
from graph_ids import IdMap
from imap import Fetched, Folder, MailClient, MailError, SafetyError
from mailparse import parse_headers
from util import parse_imap_date

FORBIDDEN = ("body", "bodypreview", "uniquebody", "attachments", "$value", "/mime")
SELECT_FIELDS = set(HEADER_SELECT.split(","))


def newsletter(n: int) -> list[tuple[str, str]]:
    return [("From", f"Shop {n} <shop{n}@example.com>"), ("To", "tester@outlook.com"),
            ("Subject", f"Offer {n}"), ("Message-ID", f"<m{n}@example.com>"),
            ("List-Unsubscribe", f"<https://example.com/u/{n}>")]


class GraphTestCase(unittest.TestCase):
    def setUp(self):
        self._temp = TempDir()
        self.temp = self._temp.__enter__()
        self.addCleanup(self._temp.__exit__, None, None, None)
        self.state = FakeGraphState()
        self.server = FakeGraphServer(self.state)
        self.server.__enter__()
        self.addCleanup(self.server.__exit__, None, None, None)
        self.sleeps: list[float] = []
        self.ids = IdMap(self.temp / "graph-ids.sqlite3")
        self.addCleanup(self.ids.close)
        self.client = self.make_client()

    def make_client(self, connect: bool = True) -> GraphClient:
        account = Account(email="tester@outlook.com", transport="graph", oauth="microsoft",
                          auth="xoauth2")
        client = GraphClient(account, "secret-token", self.ids, base=self.server.base,
                             sleep=self.sleeps.append)
        if connect:
            client.connect()
        return client

    def message_requests(self) -> list[tuple[str, str]]:
        return [(m, p) for m, p in self.state.requests if "/messages" in p]


class HeaderBlockTest(unittest.TestCase):
    def test_header_block_round_trips_through_parse_headers(self):
        item = {"internetMessageHeaders": [
            {"name": "From", "value": "Shop <shop@example.com>"},
            {"name": "Subject", "value": "=?utf-8?B?w5FhbmR1?="},
            {"name": "Message-ID", "value": "<abc@example.com>"},
            {"name": "List-Id", "value": "Deals <deals.example.com>"},
            {"name": "List-Unsubscribe", "value": "<https://example.com/u>"},
        ]}
        block = header_block(item)
        self.assertIsInstance(block, bytes)
        self.assertTrue(block.endswith(b"\r\n"))
        parsed = parse_headers(block)
        self.assertEqual(parsed.message_id, "abc@example.com")
        self.assertEqual(parsed.subject, "Ñandu")
        self.assertEqual(parsed.from_addr, "shop@example.com")
        self.assertIn("deals.example.com", parsed.list_id)
        self.assertIn("https://example.com/u", parsed.list_unsub)

    def test_header_less_item_yields_empty_headers(self):
        self.assertEqual(header_block({}), b"")
        self.assertEqual(header_block({"internetMessageHeaders": []}), b"")
        self.assertEqual(header_block({"internetMessageHeaders": None}), b"")

    def hidden(self, **extra):
        item = {"internetMessageHeaders": [],
                "from": {"emailAddress": {"name": "Shop", "address": "shop@example.com"}},
                "subject": "Hello", "receivedDateTime": "2018-05-04T10:20:30Z",
                "internetMessageId": "<abc@example.com>"}
        item.update(extra)
        return item

    def test_properties_build_a_block_when_headers_are_empty(self):
        parsed = parse_headers(header_block(self.hidden()))
        self.assertEqual(parsed.from_addr, "shop@example.com")
        self.assertEqual(parsed.subject, "Hello")
        self.assertEqual(parsed.message_id, "abc@example.com")
        self.assertIn("2018", parsed.date)
        self.assertFalse(parsed.list_unsub)

    def test_properties_fall_back_to_sender(self):
        item = self.hidden()
        item["sender"] = item.pop("from")
        self.assertEqual(parse_headers(header_block(item)).from_addr, "shop@example.com")

    def test_properties_round_trip_non_ascii(self):
        item = self.hidden(subject="Oferta única, Ñandú")
        item["from"]["emailAddress"]["name"] = "Tienda Ñandú"
        parsed = parse_headers(header_block(item))
        self.assertEqual(parsed.subject, "Oferta única, Ñandú")
        self.assertEqual(parsed.from_addr, "shop@example.com")

    def test_properties_cannot_inject_headers(self):
        item = self.hidden(subject="Hi\r\nList-Unsubscribe: <https://evil.example/u>")
        item["from"]["emailAddress"]["name"] = "A\r\nBcc: x@example.com"
        block = header_block(item)
        self.assertEqual(block.count(b"\r\n"), 4)
        parsed = parse_headers(block)
        self.assertFalse(parsed.list_unsub)
        self.assertEqual(parsed.from_addr, "shop@example.com")

    def test_only_message_id_gives_message_id_only(self):
        block = header_block({"internetMessageHeaders": [],
                              "internetMessageId": "<only@example.com>"})
        self.assertEqual(block, b"Message-ID: <only@example.com>\r\n")
        parsed = parse_headers(block)
        self.assertEqual(parsed.message_id, "only@example.com")
        self.assertFalse(parsed.from_addr)

    def test_nothing_present_gives_nothing(self):
        self.assertEqual(header_block({"internetMessageHeaders": [],
                                       "receivedDateTime": "2018-05-04T10:20:30Z"}), b"")


class GraphMoveTest(GraphTestCase):
    def folder_id(self, path: str) -> str:
        self.client.folders(refresh=True)
        return self.client._folder_ids[path.lower()]

    def posts(self, suffix: str) -> list[str]:
        return [p for m, p in self.state.requests if m == "POST" and p.endswith(suffix)]

    def test_ensure_folder_creates_nested_path_once(self):
        self.assertEqual(self.client.ensure_folder("CleanYourMail/Promotions"),
                         "CleanYourMail/Promotions")
        self.assertEqual(len(self.posts("/mailFolders")), 1)
        self.assertEqual(len(self.posts("/childFolders")), 1)
        self.assertIn("CleanYourMail/Promotions", self.client.folder_names().values())
        self.assertEqual(self.client.ensure_folder("CleanYourMail/Promotions"),
                         "CleanYourMail/Promotions")
        self.assertEqual(len(self.posts("/mailFolders")) + len(self.posts("/childFolders")), 2)

    def test_ensure_folder_rejects_unsafe_names(self):
        for name in ("..", "a/../b", "bad\x01name", "", "  /  "):
            with self.assertRaises(MailError, msg=name):
                self.client.ensure_folder(name)
        self.assertEqual(self.posts("/mailFolders") + self.posts("/childFolders"), [])

    def test_ensure_folder_409_returns_existing(self):
        self.client.folders()  # cache is now stale after the next line
        self.state.add_folder("Existing")
        self.assertEqual(self.client.ensure_folder("Existing"), "Existing")

    def test_ensure_folder_refuses_slash_collision(self):
        self.state.add_folder("A/B")
        with self.assertRaises(SafetyError):
            self.client.ensure_folder("A/B")
        self.assertEqual(self.posts("/mailFolders") + self.posts("/childFolders"), [])

    def setup_inbox(self, count: int) -> list[int]:
        for n in range(count):
            self.state.add_message(headers=newsletter(n))
        self.client.select("INBOX")
        return self.client.uids()

    def test_move_keeps_uid_and_changes_folder(self):
        uids = self.setup_inbox(2)
        self.client.ensure_folder("Promos")
        result = self.client.move(uids, "Promos")
        self.assertEqual(result, {uid: uid for uid in uids})
        target = self.folder_id("Promos")
        self.assertEqual({m["parentFolderId"] for m in self.state.messages.values()}, {target})
        self.client.select("Promos")
        self.assertEqual(self.client.uids(), uids)

    def test_move_to_inbox_uses_well_known(self):
        uids = self.setup_inbox(1)
        self.client.ensure_folder("Promos")
        self.client.move(uids, "Promos")
        self.client.select("Promos")
        self.assertEqual(self.client.move(uids, "inbox"), {uids[0]: uids[0]})
        self.assertEqual([m["parentFolderId"] for m in self.state.messages.values()],
                         ["folder-inbox"])

    def test_move_unknown_destination_creates_nothing(self):
        uids = self.setup_inbox(1)
        with self.assertRaises(MailError):
            self.client.move(uids, "Nope")
        self.assertEqual(self.posts("/mailFolders") + self.posts("/childFolders"), [])
        self.assertEqual(self.posts("/$batch"), [])

    def test_move_partial_failure_returns_only_moved(self):
        uids = self.setup_inbox(3)
        self.client.ensure_folder("Promos")
        bad = self.client.id_for(uids[1])
        self.state.fail_move_ids.add(bad)
        result = self.client.move(uids, "Promos")
        self.assertEqual(sorted(result), [uids[0], uids[2]])
        self.assertEqual(self.state.messages[bad]["parentFolderId"], "folder-inbox")

    def test_move_batches_of_4(self):
        uids = self.setup_inbox(45)
        self.client.ensure_folder("Promos")
        sizes = []
        original = self.client._batch

        def spy(requests):
            if requests[0][0] == "POST":
                sizes.append(len(requests))
            return original(requests)

        self.client._batch = spy
        self.assertEqual(len(self.client.move(uids, "Promos")), 45)
        self.assertEqual(sizes, [4] * 11 + [1])
        self.assertEqual(len(self.posts("/move")), 45)

    def test_move_throttled_midway_returns_what_moved(self):
        uids = self.setup_inbox(8)
        self.client.ensure_folder("Promos")
        original = self.client._batch
        calls = []

        def spy(requests):
            if requests[0][0] == "POST":
                calls.append(len(requests))
                if len(calls) == 2:
                    self.state.throttle_next(1000)
            return original(requests)

        self.client._batch = spy
        result = self.client.move(uids, "Promos")
        self.assertEqual(len(result), 4)
        self.assertEqual(len(calls), 2)
        self.state.throttle_next(0)
        target = self.folder_id("Promos")
        moved = [m for m in self.state.messages.values() if m["parentFolderId"] == target]
        self.assertEqual(len(moved), 4)

    def test_move_keeps_moves_from_a_chunk_that_ended_throttled(self):
        uids = self.setup_inbox(8)
        self.client.ensure_folder("Promos")
        original = self.client._batch
        rearm = []

        def spy(requests):
            if requests[0][0] == "POST" and len(rearm) == 0:
                rearm.append(1)
            elif requests[0][0] == "POST":
                # Second chunk: the first two sub-requests stay 429 through every retry.
                self.state.throttle_next(2)
                self.client.sleep = lambda _s: self.state.throttle_next(2)
            return original(requests)

        self.client._batch = spy
        result = self.client.move(uids, "Promos")
        self.state.throttle_next(0)
        self.assertEqual(sorted(result), sorted(uids[:4] + uids[6:8]))
        target = self.folder_id("Promos")
        moved = [m for m in self.state.messages.values() if m["parentFolderId"] == target]
        self.assertEqual(len(moved), 6)

    def test_move_throttled_first_batch_raises(self):
        uids = self.setup_inbox(2)
        self.client.ensure_folder("Promos")
        original = self.client._batch

        def spy(requests):
            if requests[0][0] == "POST":
                self.state.throttle_next(1000)
            return original(requests)

        self.client._batch = spy
        with self.assertRaises(ThrottledError):
            self.client.move(uids, "Promos")

    def test_ambiguous_path_refused_by_select_and_move(self):
        self.state.add_folder("A/B")
        self.state.add_folder("A")
        self.client.folders(refresh=True)
        with self.assertRaises(SafetyError):
            self.client.select("A/B")
        self.state.add_message()
        self.client.select("INBOX")
        with self.assertRaises(SafetyError):
            self.client.move(self.client.uids(), "A/B")

    def test_ensure_folder_refuses_too_deep_before_posting(self):
        with self.assertRaises(MailError):
            self.client.ensure_folder("a/b/c/d/e")
        self.assertEqual(self.posts("/mailFolders") + self.posts("/childFolders"), [])

    def test_move_only_moves_selected_folder_and_known_uids(self):
        uids = self.setup_inbox(2)
        self.client.ensure_folder("Promos")
        elsewhere = self.state.add_message(folder="folder-archive", headers=newsletter(9))
        other = self.ids.uid(elsewhere)
        result = self.client.move(uids + [other, 99999], "Promos")
        self.assertEqual(sorted(result), uids)
        self.assertEqual(self.state.messages[elsewhere]["parentFolderId"], "folder-archive")

    def test_move_remaps_uid_when_id_changes(self):
        uids = self.setup_inbox(1)
        self.client.ensure_folder("Promos")
        original = self.client._batch

        def changed(requests):
            if requests[0][0] == "GET":
                return original(requests)
            return [(201, {"id": "NEWID"}) for _ in requests]

        self.client._batch = changed
        result = self.client.move(uids, "Promos")
        self.client._batch = original
        self.assertEqual(result, {uids[0]: self.ids.uid("NEWID")})
        self.assertNotEqual(result[uids[0]], uids[0])

    def test_move_subrequests_send_headers(self):
        uids = self.setup_inbox(1)
        self.client.ensure_folder("Promos")
        seen = []
        original = self.client._request

        def spy(method, path, body=None):
            if path == "/$batch":
                seen.extend(sub for sub in body["requests"] if sub["method"] == "POST")
            return original(method, path, body)

        self.client._request = spy
        self.client.move(uids, "Promos")
        sub = seen[0]
        self.assertEqual(sub["headers"]["Prefer"], 'IdType="ImmutableId"')
        self.assertEqual(sub["headers"]["Content-Type"], "application/json")
        self.assertTrue(sub["url"].endswith("/move"))
        self.assertEqual(sub["body"], {"destinationId": self.folder_id("Promos")})

    def test_only_get_and_allowed_posts(self):
        uids = self.setup_inbox(3)
        self.client.ensure_folder("A/B")
        self.client.move(uids, "A/B")
        self.client.select("A/B")
        self.client.fetch_flags(self.client.uids())
        for method, path in self.state.requests:
            route = urlsplit(path).path
            self.assertIn(method, {"GET", "POST"})
            if method == "POST":
                self.assertTrue(route.endswith(("/move", "/mailFolders", "/childFolders",
                                                "/$batch")), path)

    def test_unmark_deleted_is_noop_and_remember_wraps_adopt(self):
        before = list(self.state.requests)
        self.client.unmark_deleted([1, 2])
        self.assertEqual(self.state.requests, before)
        self.client.remember({"7": "IMMUTABLE-X"})
        self.assertEqual(self.client.id_for(7), "IMMUTABLE-X")
        with self.assertRaises(MailError):
            self.client.id_for(8)

    def test_gmail_only_methods_refuse(self):
        for call in (lambda: self.client.archive([1]), lambda: self.client.add_inbox_label([1]),
                     lambda: self.client.gm_msgids([1]),
                     lambda: self.client.find_by_gm_msgid("1")):
            with self.assertRaises(SafetyError) as caught:
                call()
            self.assertIn("Gmail only", str(caught.exception))


class GraphRemapEntryTest(GraphTestCase):
    def test_remap_translates_through_graph_ids(self):
        self.ids.uid("AAMk-other=")  # uid 1 now names another message
        entry = {"op": "move", "uids": [1, 2, 3], "mapping": {"1": 1, "2": 2},
                 "messages": [{"uid": 1, "message_id": "a"}, {"uid": 2, "message_id": "b"},
                              {"uid": 3, "message_id": "c"}],
                 "graph_ids": {"1": "AAMk-a=", "2": "AAMk-b="}}
        view = self.client.remap_entry(entry)
        a, b = self.ids.uid("AAMk-a="), self.ids.uid("AAMk-b=")
        self.assertNotIn(1, (a, b))
        self.assertEqual(view["uids"], [a, b, -3])  # no Graph id: never a real UID
        self.assertEqual(view["mapping"], {str(a): a, str(b): b})
        self.assertEqual([m["uid"] for m in view["messages"]], [a, b, -3])
        self.assertEqual([m["message_id"] for m in view["messages"]], ["a", "b", "c"])
        self.assertEqual(entry["uids"], [1, 2, 3])  # the journal entry is not changed

    def test_entry_without_graph_ids_is_unchanged(self):
        entry = {"op": "move", "uids": [1], "mapping": {"1": 5}, "messages": []}
        self.assertIs(self.client.remap_entry(entry), entry)


class GraphClientTest(GraphTestCase):
    def test_transport_attributes(self):
        self.assertEqual(GraphClient.transport, "graph")
        self.assertEqual(MailClient.transport, "imap")
        self.assertEqual(self.client.capabilities, {"GRAPH", "MOVE"})
        self.assertEqual(self.client.timeout, 30)

    def test_every_request_prefers_immutable_ids(self):
        seen = []
        original = graph.urllib.request.OpenerDirector.open

        def spy(opener, request, *args, **kwargs):
            seen.append(dict(request.header_items()))
            return original(opener, request, *args, **kwargs)

        self.state.add_message(headers=newsletter(1))
        with mock.patch.object(graph.urllib.request.OpenerDirector, "open", spy):
            self.client.select("INBOX")
            list(self.client.iter_fetch_headers(self.client.uids()))
        self.assertTrue(seen)
        for headers in seen:
            self.assertEqual(headers.get("Prefer"), 'IdType="ImmutableId"')
            self.assertEqual(headers.get("Authorization"), "Bearer secret-token")

    def test_headers_only_select(self):
        for n in range(1, 26):
            self.state.add_message(headers=newsletter(n), is_read=n % 2 == 0)
        self.client.folders()
        self.client.select("INBOX", readonly=True)
        self.client.uidvalidity()
        uids = self.client.uids(since=dt.datetime(2025, 1, 1, tzinfo=dt.timezone.utc))
        fetched = list(self.client.iter_fetch_headers(uids, batch_size=200))
        self.assertEqual(len(fetched), 25)
        self.client.fetch_flags(uids)
        self.client.message_ids(uids)
        self.client.find_by_message_id("INBOX", "m3@example.com")
        gets = [p for m, p in self.message_requests() if m == "GET"]
        self.assertTrue(gets)
        for path in gets:
            query = dict(parse_qsl(urlsplit(path).query))
            self.assertIn("$select", query, path)
            self.assertLessEqual(set(query["$select"].split(",")), SELECT_FIELDS, path)
        for _method, path in self.state.requests:
            for word in FORBIDDEN:
                self.assertNotIn(word, path.lower(), path)
        self.assertTrue(any(m == "POST" and p == "/$batch" for m, p in self.state.requests))
        self.assertEqual({m for m, _ in self.state.requests}, {"GET", "POST"})

    def test_fetched_shape_and_internaldate(self):
        self.state.add_message(headers=newsletter(1), received="2026-03-04T05:06:07Z")
        self.client.select("INBOX")
        [uid] = self.client.uids()
        [item] = self.client.fetch_headers([uid])
        self.assertIsInstance(item, Fetched)
        self.assertEqual(item.uid, uid)
        self.assertEqual(item.size, 0)
        self.assertEqual(item.internaldate, "04-Mar-2026 05:06:07 +0000")
        self.assertEqual(parse_imap_date(item.internaldate),
                         dt.datetime(2026, 3, 4, 5, 6, 7, tzinfo=dt.timezone.utc))
        self.assertEqual(parse_headers(item.headers).message_id, "m1@example.com")

    def test_header_less_message_fetches_empty_headers(self):
        self.state.add_message(headers=[])
        self.client.select("INBOX")
        [item] = self.client.fetch_headers(self.client.uids())
        self.assertEqual(item.headers, b"")

    def test_inbox_named_INBOX_and_localized_specials(self):
        self.state.add_folder("Junk Email")
        parent = self.state.add_folder("Proyectos")
        self.state.add_folder("2026", parent)
        folders = self.client.folders()
        self.assertIn(Folder("INBOX", ["\\Inbox"], "/"), folders)
        names = self.client.folder_names()
        self.assertEqual(names["inbox"], "INBOX")
        self.assertEqual(names["proyectos/2026"], "Proyectos/2026")
        junk = self.client.special("\\Junk")
        self.assertEqual(junk.name, "Correo no deseado")
        self.assertEqual(junk.special, "\\Junk")
        self.assertEqual(self.client.special("\\Trash").name, "Elementos eliminados")
        self.assertEqual(self.client.special("\\Sent").name, "Elementos enviados")
        self.assertEqual(self.client.special("\\Archive").name, "Archivo")
        self.assertEqual(self.client.resolve_special("\\Junk", ("Junk Email", "Junk")).name,
                         "Correo no deseado")
        self.assertEqual(self.client.server_name("Proyectos/2026"), "Proyectos/2026")
        validity = self.client.select("INBOX")
        self.assertGreater(validity, 0)
        self.assertEqual(validity, self.client.uidvalidity())
        self.assertEqual(self.client.select("inbox"), validity)
        inbox_gets = [p for m, p in self.state.requests if p == "/me/mailFolders/inbox"]
        self.assertGreaterEqual(len(inbox_gets), 2)

    def test_user_folder_named_junk_is_not_junk(self):
        del self.state.folders["folder-junkemail"]
        self.state.add_folder("Junk Email")
        self.assertIsNone(self.client.special("\\Junk"))
        self.assertIsNone(self.client.resolve_special("\\Junk", ("Junk Email", "Junk")))
        self.assertIn("junk email", self.client.folder_names())

    def test_missing_archive_is_none(self):
        del self.state.folders["folder-archive"]
        self.state.add_folder("Archive")
        self.assertIsNone(self.client.special("\\Archive"))
        self.assertIsNone(self.client.resolve_special("\\Archive", ("Archive", "Archives")))

    def test_child_folders_listed_only_where_present_and_depth_limited(self):
        parent = self.state.add_folder("A")
        for name in ("B", "C", "D", "E"):
            parent = self.state.add_folder(name, parent)
        names = self.client.folder_names()
        self.assertIn("a/b/c/d", names)
        self.assertNotIn("a/b/c/d/e", names)
        child_gets = [p for m, p in self.state.requests if "/childFolders" in p]
        # Only A, A/B and A/B/C are expanded; the default folders have no children.
        self.assertEqual(len(child_gets), 3)

    def test_select_and_status(self):
        self.state.add_message(headers=newsletter(1), is_read=True)
        self.state.add_message(headers=newsletter(2))
        validity = self.client.select("INBOX")
        self.assertGreater(validity, 0)
        self.assertEqual(validity, self.client.uidvalidity())
        self.assertEqual(self.client.status("INBOX"), {"messages": 2, "unseen": 1})
        self.client.select("Correo no deseado")
        self.assertNotEqual(self.client.uidvalidity(), validity)
        with self.assertRaises(MailError):
            self.client.select("No such folder")

    def test_uids_since_filters_and_pages(self):
        start = dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc)
        for n in range(250):
            when = (start + dt.timedelta(hours=n)).strftime("%Y-%m-%dT%H:%M:%SZ")
            self.state.add_message(headers=newsletter(n), received=when)
        self.client.select("INBOX")
        uids = self.client.uids(since=start + dt.timedelta(hours=50))
        self.assertEqual(len(uids), 200)
        self.assertEqual(len(set(uids)), 200)
        self.assertEqual(uids, sorted(uids))
        lists = [p for m, p in self.state.requests if p.startswith("/me/mailFolders/")
                 and "/messages" in p]
        self.assertEqual(len(lists), 4)
        query = dict(parse_qsl(urlsplit(lists[0]).query))
        self.assertEqual(query["$top"], "50")
        self.assertEqual(query["$select"], HEADER_SELECT)
        self.assertIn("Integer 0x1081", query["$expand"])
        self.assertEqual(query["$filter"], "receivedDateTime ge 2026-01-03T02:00:00Z")
        self.assertEqual(len(self.client.uids()), 250)

    def test_scan_of_120_does_no_batch(self):
        for n in range(120):
            self.state.add_message(headers=newsletter(n), last_verb=102 if n == 7 else None)
        self.client.folders()
        self.client.select("INBOX", readonly=True)
        self.client.uidvalidity()
        uids = self.client.uids()
        fetched = list(self.client.iter_fetch_headers(uids, batch_size=200))
        self.assertEqual([f.uid for f in fetched], uids)
        self.assertEqual(sum("\\Answered" in f.flags for f in fetched), 1)
        self.assertEqual(parse_headers(fetched[0].headers).message_id, "m0@example.com")
        self.assertFalse(any(p == "/$batch" for _, p in self.state.requests))
        self.assertFalse(any(p.startswith("/me/messages/") for _, p in self.state.requests))

    def test_uncached_fetch_batches_of_4_in_order(self):
        for n in range(10):
            self.state.add_message(headers=newsletter(n))
        self.client.select("INBOX")
        uids = self.client.uids()
        # Two listed items are served from the listing; re-reading drops the rest.
        listed = dict(self.client._listed)
        self.client.select("INBOX")
        self.client._listed = {uids[0]: listed[uids[0]], uids[5]: listed[uids[5]]}
        fetched = list(self.client.iter_fetch_headers(uids, batch_size=200))
        self.assertEqual([f.uid for f in fetched], uids)
        batches = [p for m, p in self.state.requests if m == "POST" and p == "/$batch"]
        # uids[1:5] is one batch of 4; uids[6:10] is another.
        self.assertEqual(len(batches), 2)
        self.assertEqual(graph.BATCH_SIZE, 4)
        with self.assertRaises(ValueError):
            self.client._batch([("GET", "/me/mailFolders/inbox", None)] * 5)

    def test_fetch_after_reselect_batches_of_4(self):
        for n in range(45):
            self.state.add_message(headers=newsletter(n))
        self.client.select("INBOX")
        uids = self.client.uids()
        self.client.select("INBOX")  # a new selection drops the listing
        fetched = list(self.client.iter_fetch_headers(uids, batch_size=200))
        self.assertEqual([f.uid for f in fetched], uids)
        batches = [p for m, p in self.state.requests if m == "POST" and p == "/$batch"]
        self.assertEqual(len(batches), 12)

    def test_flags_seen_flagged_answered(self):
        read = self.state.add_message(headers=newsletter(1), is_read=True)
        starred = self.state.add_message(headers=newsletter(2), flagged=True)
        replied = self.state.add_message(headers=newsletter(3), last_verb=102)
        forwarded = self.state.add_message(headers=newsletter(4), last_verb=104)
        other = self.state.add_message(headers=newsletter(5), last_verb=1)
        self.client.select("INBOX")
        self.client.uids()
        uid = {key: self.ids.uid(key) for key in (read, starred, replied, forwarded, other)}
        flags = self.client.fetch_flags(list(uid.values()))
        self.assertEqual(flags[uid[read]], ["\\Seen"])
        self.assertEqual(flags[uid[starred]], ["\\Flagged"])
        self.assertEqual(flags[uid[replied]], ["\\Answered"])
        self.assertEqual(flags[uid[forwarded]], ["\\Answered"])
        self.assertEqual(flags[uid[other]], [])
        fetched = {f.uid: f.flags for f in self.client.fetch_headers(list(uid.values()))}
        self.assertEqual(fetched, flags)
        self.assertFalse(any("sentitems/messages" in p for _, p in self.state.requests))

    def test_answered_fallback_via_sent_items(self):
        self.state.reject_extended_props = True
        replied = self.state.add_message(headers=newsletter(1), conversation_id="conv-a")
        plain = self.state.add_message(headers=newsletter(2), conversation_id="conv-b")
        self.state.add_message(folder="sentitems", headers=newsletter(3),
                               conversation_id="conv-a")
        self.client.select("INBOX")
        self.client.uids()
        uids = [self.ids.uid(replied), self.ids.uid(plain)]
        flags = self.client.fetch_flags(uids)
        self.assertEqual(flags, {uids[0]: ["\\Answered"], uids[1]: []})
        fetched = {f.uid: f.flags for f in self.client.fetch_headers(uids)}
        self.assertEqual(fetched, flags)
        sent_lists = [p for _, p in self.state.requests if "sentitems/messages" in p]
        self.assertEqual(len(sent_lists), 1)
        self.assertIn("conversationId", sent_lists[0])

    def test_message_moved_elsewhere_is_not_in_selected_folder(self):
        stays = self.state.add_message(headers=newsletter(1))
        moved = self.state.add_message(headers=newsletter(2))
        self.client.select("INBOX")
        uids = self.client.uids()
        self.assertEqual(len(uids), 2)
        # Moved in Outlook's own UI between scan and apply.
        self.state.messages[moved]["parentFolderId"] = "folder-archive"
        self.client.select("INBOX")
        flags = self.client.fetch_flags(uids)
        self.assertEqual(list(flags), [self.ids.uid(stays)])
        self.assertEqual(list(self.client.message_ids(uids)), [self.ids.uid(stays)])
        self.assertEqual([f.uid for f in self.client.fetch_headers(uids)], [self.ids.uid(stays)])
        # A UID that IdMap never assigned, and a message that is gone, are both absent.
        del self.state.messages[stays]
        self.assertEqual(self.client.fetch_flags(uids + [9999]), {})

    def test_message_ids_strip_brackets(self):
        message = self.state.add_message(headers=newsletter(7))
        self.client.select("INBOX")
        self.client.uids()
        uid = self.ids.uid(message)
        self.assertEqual(self.client.message_ids([uid]), {uid: "m7@example.com"})
        self.assertEqual(self.client.message_ids([]), {})

    def test_find_by_message_id_uses_filter(self):
        headers = newsletter(1)
        headers[3] = ("Message-ID", "<o'neil@example.com>")
        wanted = self.state.add_message(headers=headers)
        self.state.add_message(headers=newsletter(2))
        found = self.client.find_by_message_id("INBOX", "o'neil@example.com")
        self.assertEqual(found, [self.ids.uid(wanted)])
        filters = [dict(parse_qsl(urlsplit(p).query)).get("$filter")
                   for _, p in self.state.requests if "/messages" in p]
        self.assertIn("internetMessageId eq '<o''neil@example.com>'", filters)
        self.assertEqual(self.client.find_by_message_id("INBOX", ""), [])
        with self.assertRaises(MailError):
            self.client.find_by_message_id("INBOX", "a\r\nb@example.com")

    def test_throttle_retries_then_succeeds(self):
        self.state.throttle_next(2, 429, retry_after=7)
        self.assertEqual(self.client.status("INBOX")["messages"], 0)
        self.assertEqual(self.sleeps, [7, 7])

    def test_throttle_wait_is_capped(self):
        self.state.throttle_next(1, 503, retry_after=600)
        self.client.status("INBOX")
        self.assertEqual(self.sleeps, [60])

    def test_throttled_batch_retries_only_throttled_subrequests(self):
        for n in range(3):
            self.state.add_message(headers=newsletter(n))
        self.client.select("INBOX")
        uids = self.client.uids()
        self.client.select("INBOX")
        self.state.throttle_next(2, 429, retry_after=3)
        fetched = self.client.fetch_headers(uids)
        self.assertEqual([f.uid for f in fetched], uids)
        self.assertEqual(self.sleeps, [3])
        batches = [p for m, p in self.state.requests if p == "/$batch"]
        self.assertEqual(len(batches), 2)

    def test_throttle_gives_up_with_plain_message(self):
        self.state.throttle_next(10, 429, retry_after=1)
        with self.assertRaises(ThrottledError) as caught:
            self.client.status("INBOX")
        self.assertIsInstance(caught.exception, MailError)
        self.assertEqual(str(caught.exception),
                         "Microsoft is limiting requests right now. Wait a few minutes and "
                         "run the same command again.")
        self.assertEqual(self.sleeps, [1, 1, 1])

    def test_throttled_batch_gives_up(self):
        self.state.add_message(headers=newsletter(1))
        self.client.select("INBOX")
        uids = self.client.uids()
        self.client.select("INBOX")
        self.state.throttle_next(10, 429, retry_after=1)
        with self.assertRaises(ThrottledError):
            self.client.fetch_headers(uids)
        self.assertEqual(self.sleeps, [1, 1, 1])

    def send_requests(self) -> int:
        return sum(1 for _m, p in self.state.requests if p.endswith("/sendMail"))

    def test_send_mail_not_retried_on_server_errors(self):
        for status in (503, 504):
            self.state.throttle_next(1, status, retry_after=1)
            before = self.send_requests()
            with self.assertRaises(MailError) as caught:
                self.client.send_mail(["unsub@example.com"], "unsubscribe", "unsubscribe")
            self.assertEqual(self.send_requests() - before, 1, status)
            self.assertIn("not sent again", str(caught.exception))
            self.assertIn("Sent Items", str(caught.exception))
        self.assertEqual(self.sleeps, [])
        self.assertEqual(self.state.sent, [])

    def test_send_mail_retried_on_429(self):
        self.state.throttle_next(1, 429, retry_after=2)
        self.client.send_mail(["unsub@example.com"], "unsubscribe", "unsubscribe")
        self.assertEqual(self.sleeps, [2])
        self.assertEqual(len(self.state.sent), 1)

    def refreshing_client(self, *tokens: str) -> tuple[GraphClient, list[int]]:
        calls: list[int] = []
        pending = list(tokens)

        def refresh() -> str:
            calls.append(1)
            return pending.pop(0)

        account = Account(email="tester@outlook.com", transport="graph", oauth="microsoft",
                          auth="xoauth2")
        client = GraphClient(account, "secret-token", self.ids, base=self.server.base,
                             sleep=self.sleeps.append, refresh=refresh)
        return client.connect(), calls

    def test_expired_token_is_refreshed_once_and_retried(self):
        client, calls = self.refreshing_client("fresh-token")
        self.state.expire_token("secret-token", after=0)
        self.assertEqual(client.status("INBOX")["messages"], 0)
        self.assertEqual(len(calls), 1)
        client.status("INBOX")  # the fresh token is kept
        self.assertEqual(len(calls), 1)

    def test_second_401_after_refresh_says_sign_in_again(self):
        client, calls = self.refreshing_client("fresh-token")
        self.state.expire_token("secret-token", after=0)
        self.state.expire_token("fresh-token", after=0)
        with self.assertRaises(MailError) as caught:
            client.status("INBOX")
        self.assertEqual(len(calls), 1)
        self.assertIn("python tools/mail.py connect outlook", str(caught.exception))
        for token in ("secret-token", "fresh-token"):
            self.assertNotIn(token, str(caught.exception))

    def test_failed_refresh_says_sign_in_again(self):
        account = Account(email="tester@outlook.com", transport="graph", oauth="microsoft",
                          auth="xoauth2")

        def refresh() -> str:
            raise RuntimeError("refresh token revoked")

        client = GraphClient(account, "secret-token", self.ids, base=self.server.base,
                             sleep=self.sleeps.append, refresh=refresh).connect()
        self.state.expire_token("secret-token", after=0)
        with self.assertRaises(MailError) as caught:
            client.status("INBOX")
        self.assertIn("python tools/mail.py connect outlook", str(caught.exception))

    def test_connect_401_says_sign_in_again(self):
        self.state.deny_all_status = 401
        client = self.make_client(connect=False)
        with self.assertRaises(MailError) as caught:
            client.connect()
        self.assertIn("python tools/mail.py connect outlook", str(caught.exception))
        self.assertNotIn("secret-token", str(caught.exception))

    def test_errors_carry_graph_code_without_token(self):
        self.state.deny_all_status = 403
        with self.assertRaises(MailError) as caught:
            self.client.status("INBOX")
        self.assertIn("ErrorAccessDenied", str(caught.exception))
        self.assertNotIn("secret-token", str(caught.exception))
        self.assertNotIn("Bearer", str(caught.exception))

    def test_requests_require_connect(self):
        client = self.make_client(connect=False)
        with self.assertRaises(MailError):
            client.folders()

    def test_refuses_plain_http_base_off_localhost(self):
        account = Account(email="tester@outlook.com", transport="graph", oauth="microsoft")
        for base in ("http://graph.microsoft.com/v1.0", "http://localhost:8080/v1.0",
                     "ftp://127.0.0.1/v1.0", "http://127.0.0.2/v1.0"):
            with self.assertRaises(SafetyError, msg=base):
                GraphClient(account, "t", self.ids, base=base)
        GraphClient(account, "t", self.ids)  # the default https base is accepted
        self.assertEqual(graph.GRAPH_BASE, "https://graph.microsoft.com/v1.0")

    def test_allowlist_refuses_other_methods_and_paths(self):
        for method, path in (("DELETE", "/me/messages/x"), ("PATCH", "/me/messages/x"),
                             ("POST", "/me/messages/x/permanentDelete"),
                             ("POST", "/me/messages/x/unsubscribe"),
                             ("POST", "/me/messages/x/copy"),
                             ("GET", "/me/messages/x/$value"),
                             ("GET", "/me/messages/x?$select=id,body"),
                             ("GET", "/me/messages/x/attachments")):
            with self.assertRaises(SafetyError, msg=f"{method} {path}"):
                self.client._request(method, path)
        with self.assertRaises(SafetyError):
            self.client._batch([("DELETE", "/me/messages/x", None)])
        with self.assertRaises(SafetyError):
            self.client._batch([("GET", "/me/messages/x?$select=uniqueBody", None)])
        with self.assertRaises(SafetyError):
            self.client._batch([("POST", "/$batch", {"requests": []})])
        with self.assertRaises(SafetyError):
            self.client._batch([("GET", "/me/messages/x?$expand=attachments", None)])
        self.assertFalse(any(m not in {"GET", "POST"} for m, _ in self.state.requests))
        self.assertFalse(any("x" in p.split("/") for _, p in self.state.requests))

    def test_move_post_is_only_allowed_on_a_message(self):
        graph._check_request("POST", "/me/messages/abc=/move")
        for path in ("/me/mailFolders/abc/move", "/me/move", "/me/mailFolders/inbox/messages/move",
                     "/me/childFolders/abc/move"):
            with self.assertRaises(SafetyError, msg=path):
                self.client._request("POST", path, {"destinationId": "x"})
            with self.assertRaises(SafetyError, msg=path):
                self.client._batch([("POST", path, {"destinationId": "x"})])
        self.assertEqual(self.state.requests, [("GET", "/me/mailFolders/inbox?$select=id")])

    def test_message_reads_need_select_and_key_syntax_is_caught(self):
        bypasses = ("/me/messages/x", "/me/mailFolders/inbox/messages",
                    "/me/mailFolders/inbox/messages?$top=5", "/me/messages('x')",
                    "/me/messages/x/attachments('a1')?$select=id",
                    "/me/messages/x/attachments%28%27a1%27%29?$select=id",
                    "/me/messages('x')/$value?$select=id")
        for path in bypasses:
            with self.assertRaises(SafetyError, msg=path):
                self.client._request("GET", path)
            with self.assertRaises(SafetyError, msg=path):
                self.client._batch([("GET", path, None)])
        self.assertEqual(self.state.requests, [("GET", "/me/mailFolders/inbox?$select=id")])
        # The same key syntax with a header $select is fine.
        graph._check_request("GET", "/me/messages('x')?$select=id,subject")

    def test_send_mail_posts_plain_text_and_saves_to_sent(self):
        self.client.send_mail(["a@shop.example", "b@shop.example"], "unsubscribe", "hello")
        self.assertIn(("POST", "/me/sendMail"), self.state.requests)
        self.assertEqual(self.state.sent, [{
            "message": {"subject": "unsubscribe",
                        "body": {"contentType": "Text", "content": "hello"},
                        "toRecipients": [{"emailAddress": {"address": "a@shop.example"}},
                                         {"emailAddress": {"address": "b@shop.example"}}]},
            "saveToSentItems": True}])

    def test_nan_retry_after_waits_the_default(self):
        self.assertEqual(graph._wait("nan"), graph.DEFAULT_WAIT)
        self.assertEqual(graph._wait("inf"), graph.DEFAULT_WAIT)
        self.assertEqual(graph._wait("-3"), 0)

    def test_next_link_must_stay_on_base(self):
        with self.assertRaises(SafetyError):
            self.client._request("GET", "https://evil.example/v1.0/me/messages")


if __name__ == "__main__":
    unittest.main()
