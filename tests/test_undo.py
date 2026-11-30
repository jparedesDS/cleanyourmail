from __future__ import annotations

import contextlib
import io
import unittest

import helpers  # noqa: F401  (sets sys.path)
from imap import MailError
from mail import _resolve_archive_uids, _undo_move


class FakeClient:
    def __init__(self):
        self.moves = []
        self.selected = []
        self.unmarked = []
        self.ids = {}
        self.by_message_id = {}
        self.by_gm = {}
        self.search_errors = set()

    def select(self, mailbox, readonly=False):
        self.selected.append((mailbox, readonly))
        return 1

    def message_ids(self, uids):
        return {uid: self.ids.get(uid, "") for uid in uids}

    def find_by_message_id(self, mailbox, message_id):
        if (mailbox, message_id) in self.search_errors:
            raise MailError("SEARCH by Message-ID failed: [BADCHARSET]")
        return list(self.by_message_id.get((mailbox, message_id), []))

    def find_by_gm_msgid(self, message_id):
        return list(self.by_gm.get(message_id, []))

    def unmark_deleted(self, uids):
        self.unmarked.append(list(uids))

    def move(self, uids, destination):
        self.moves.append((list(uids), destination))
        return {}


class UndoTest(unittest.TestCase):
    def test_undo_move_verifies_message_id(self):
        client = FakeClient()
        client.ids[10] = "wrong@test"
        entry = {
            "src": "INBOX", "dst": "CleanYourMail/Newsletters", "uids": [1],
            "mapping": {"1": 10},
            "messages": [{"uid": 1, "message_id": "expected@test"}],
        }
        self.assertEqual(_undo_move(client, entry), (0, 1))
        self.assertEqual(client.moves, [])

    def test_undo_move_matching_message_id(self):
        client = FakeClient()
        client.ids[10] = "expected@test"
        entry = {
            "src": "INBOX", "dst": "CleanYourMail/Newsletters", "uids": [1],
            "mapping": {"1": 10},
            "messages": [{"uid": 1, "message_id": "expected@test"}],
        }
        self.assertEqual(_undo_move(client, entry), (1, 0))
        self.assertEqual(client.moves, [([10], "INBOX")])

    def test_undo_move_skips_copy_when_source_already_has_message(self):
        client = FakeClient()
        client.ids[10] = "expected@test"
        client.by_message_id[("INBOX", "expected@test")] = [1]
        entry = {
            "src": "INBOX", "dst": "CleanYourMail/Newsletters", "uids": [1],
            "mapping": {"1": 10}, "incomplete": True,
            "messages": [{"uid": 1, "message_id": "expected@test"}],
        }
        self.assertEqual(_undo_move(client, entry), (1, 0))
        self.assertEqual(client.moves, [])
        self.assertEqual(client.unmarked, [[1]])

    def test_undo_complete_move_ignores_a_source_duplicate(self):
        # A1-05: a complete move expunged the original, so a source message with
        # the same Message-ID is a duplicate delivery; the copy still goes back.
        client = FakeClient()
        client.ids[10] = "expected@test"
        client.by_message_id[("INBOX", "expected@test")] = [2]
        entry = {
            "src": "INBOX", "dst": "CleanYourMail/Newsletters", "uids": [1],
            "mapping": {"1": 10},
            "messages": [{"uid": 1, "message_id": "expected@test"}],
        }
        self.assertEqual(_undo_move(client, entry), (1, 0))
        self.assertEqual(client.moves, [([10], "INBOX")])
        self.assertEqual(client.unmarked, [])

    def test_undo_moves_back_one_copy_per_recorded_message(self):
        # The destination already held a copy with the same Message-ID (UID 5)
        # before the move added UID 10; only the moved copy goes back.
        client = FakeClient()
        client.by_message_id[("Archive", "dup@test")] = [5, 10]
        client.ids.update({5: "dup@test", 10: "dup@test"})
        entry = {
            "src": "INBOX", "dst": "Archive", "uids": [1], "mapping": {},
            "messages": [{"uid": 1, "message_id": "dup@test"}],
        }
        self.assertEqual(_undo_move(client, entry), (1, 0))
        self.assertEqual(client.moves, [([10], "INBOX")])

    def test_undo_falls_back_to_the_next_match_that_verifies(self):
        # The highest UID no longer carries the Message-ID (the search was stale);
        # the next match does and goes back.
        client = FakeClient()
        client.by_message_id[("Archive", "dup@test")] = [5, 10]
        client.ids.update({5: "dup@test", 10: "other@test"})
        entry = {
            "src": "INBOX", "dst": "Archive", "uids": [1], "mapping": {},
            "messages": [{"uid": 1, "message_id": "dup@test"}],
        }
        self.assertEqual(_undo_move(client, entry), (1, 0))
        self.assertEqual(client.moves, [([5], "INBOX")])

    def test_undo_moves_back_two_copies_when_two_were_moved(self):
        client = FakeClient()
        client.by_message_id[("Archive", "dup@test")] = [5, 10, 11]
        client.ids.update({5: "dup@test", 10: "dup@test", 11: "dup@test"})
        entry = {
            "src": "INBOX", "dst": "Archive", "uids": [1, 2], "mapping": {},
            "messages": [{"uid": 1, "message_id": "dup@test"},
                         {"uid": 2, "message_id": "dup@test"}],
        }
        self.assertEqual(_undo_move(client, entry), (2, 0))
        self.assertEqual(client.moves, [([10, 11], "INBOX")])

    def test_undo_move_without_copyuid_uses_message_id(self):
        client = FakeClient()
        client.by_message_id[("Archive", "expected@test")] = [10]
        client.ids[10] = "expected@test"
        entry = {
            "src": "INBOX", "dst": "Archive", "uids": [1],
            "mapping": {},
            "messages": [{"uid": 1, "message_id": "expected@test"}],
        }
        self.assertEqual(_undo_move(client, entry), (1, 0))
        self.assertEqual(client.moves, [([10], "INBOX")])

    def test_undo_move_refuses_when_source_check_cannot_search(self):
        # The source check cannot run, so the copy is not moved back blindly;
        # the other message of the batch is still restored.
        client = FakeClient()
        client.ids.update({10: "café@test", 11: "plain@test"})
        client.search_errors.add(("INBOX", "café@test"))
        entry = {
            "src": "INBOX", "dst": "Archive", "uids": [1, 2],
            "mapping": {"1": 10, "2": 11}, "incomplete": True,
            "messages": [{"uid": 1, "message_id": "café@test"},
                         {"uid": 2, "message_id": "plain@test"}],
        }
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(_undo_move(client, entry), (1, 1))
        self.assertIn("Message-ID", err.getvalue())
        self.assertEqual(client.moves, [([11], "INBOX")])

    def test_undo_move_reports_unsearchable_destination(self):
        client = FakeClient()
        client.by_message_id[("Archive", "plain@test")] = [11]
        client.ids[11] = "plain@test"
        client.search_errors.add(("Archive", "café@test"))
        entry = {
            "src": "INBOX", "dst": "Archive", "uids": [1, 2], "mapping": {},
            "messages": [{"uid": 1, "message_id": "café@test"},
                         {"uid": 2, "message_id": "plain@test"}],
        }
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(_undo_move(client, entry), (1, 1))
        self.assertIn("Message-ID", err.getvalue())
        self.assertEqual(client.moves, [([11], "INBOX")])

    def test_resolve_archive_uids_reports_unsearchable_message_id(self):
        client = FakeClient()
        client.search_errors.add(("All Mail", "café@test"))
        entry = {"msgids": {}, "messages": [{"uid": 1, "message_id": "café@test"}]}
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(_resolve_archive_uids(client, entry, "All Mail"), ([], 1))
        self.assertIn("Message-ID", err.getvalue())

    def test_resolve_archive_uids_with_gm_msgid(self):
        client = FakeClient()
        client.by_gm["9001"] = [7]
        entry = {
            "msgids": {"1": "9001"},
            "messages": [{"uid": 1, "message_id": "id@test"}],
        }
        self.assertEqual(_resolve_archive_uids(client, entry, "All Mail"), ([7], 0))

    def test_resolve_archive_uids_falls_back_to_message_id(self):
        client = FakeClient()
        client.by_message_id[("All Mail", "id@test")] = [8]
        entry = {
            "msgids": {},
            "messages": [{"uid": 1, "message_id": "id@test"}],
        }
        self.assertEqual(_resolve_archive_uids(client, entry, "All Mail"), ([8], 0))

    def test_resolve_archive_uids_reports_missing(self):
        client = FakeClient()
        entry = {
            "msgids": {},
            "messages": [{"uid": 1, "message_id": "id@test"}],
        }
        self.assertEqual(_resolve_archive_uids(client, entry, "All Mail"), ([], 1))


if __name__ == "__main__":
    unittest.main()
