from __future__ import annotations

import datetime as dt
import json
import os
import sqlite3
import unittest
from pathlib import Path
from unittest import mock

from helpers import TempDir, imap_date, raw_message, run_cli
from fakeimap import FakeIMAPServer, FakeIMAPState


NOW = dt.datetime.now(dt.timezone.utc)
OLD = NOW - dt.timedelta(days=100)


def _config(port: int, state_dir: str) -> str:
    return f"""
state_dir = "{state_dir.replace(chr(92), '/')}"

[account]
name = "test"
email = "me@example.com"
imap_host = "127.0.0.1"
imap_port = {port}
imap_ssl = false
auth = "login"
password_env = "CYM_PASSWORD"

[scan]
mailboxes = ["INBOX"]
days = 365
batch_size = 50

[policy]
min_age_days = 30
protect_answered = true
protect_flagged = true
protect_domains = ["bank.example"]
max_messages_per_run = 500
max_messages_per_group = 100

[unsubscribe]
enabled = true
one_click = true
mailto = true
http_get = false
allow_http = false
max_requests = 5
delay_seconds = 0
verify_days = 7

[folders]
root = "CleanYourMail"
create = true

[taxonomy]
newsletter = "Newsletters"
promotion = "Promotions"
social = "Social"
notification = "Notifications"
transactional = "Receipts"
cold = "Cold"
spam = "Spam"
"""


def _seed_inbox(state):
    state.add_message("INBOX", raw_message(
        "news@example.com", "Weekly newsletter: the news",
        OLD, {
            "List-Unsubscribe": "<https://example.com/u/abc>",
            "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
            "List-Id": "<news.example.com>",
        }, message_id="news-1"), imap_date(OLD))
    state.add_message("INBOX", raw_message(
        "deals@shop.example", "50% off the sale", OLD, {
            "List-Unsubscribe": "<mailto:unsub@shop.example>",
            "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
        }, message_id="deal-1"), imap_date(OLD))
    state.add_message("INBOX", raw_message(
        "alerts@bank.example", "Your statement is ready", OLD,
        message_id="bank-1"), imap_date(OLD))
    state.add_message("INBOX", raw_message(
        "friend@example.com", "Re: lunch tomorrow", OLD,
        message_id="friend-1"), imap_date(OLD))
    state.add_message("INBOX", raw_message(
        "notifications@linkedin.com", "You have a new connection", OLD,
        message_id="social-1"), imap_date(OLD))
    state.add_message("INBOX", raw_message(
        "winner@spam.example", "You are a winner, act now", OLD, {
            "Authentication-Results": "mx.test; dmarc=fail",
        }, message_id="spam-1"), imap_date(OLD))
    state.add_message("INBOX", raw_message(
        "starred@example.com", "Weekly digest", OLD, {
            "List-Unsubscribe": "<https://example.com/u/star>",
        }, message_id="starred-1"), imap_date(OLD), flags=["\\Flagged"])
    state.add_message("INBOX", raw_message(
        "recent@example.com", "Daily digest", NOW - dt.timedelta(days=5), {
            "List-Unsubscribe": "<https://example.com/u/recent>",
        }, message_id="recent-1"), imap_date(NOW - dt.timedelta(days=5)))
    state.add_message("INBOX", raw_message(
        "old@example.com", "Last chance sale", OLD, {
            "List-Unsubscribe": "<https://example.com/u/old>",
        }, message_id="old-1"), imap_date(OLD))


class IntegrationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.state = FakeIMAPState()
        cls.server = FakeIMAPServer(cls.state).start()
        _seed_inbox(cls.state)

    @classmethod
    def tearDownClass(cls):
        cls.server.stop()

    def setUp(self):
        for box in self.state.boxes.values():
            box.messages.clear()
        _seed_inbox(self.state)
        self._temp = TempDir()
        self.dir = self._temp.__enter__()
        self.config = self.dir / "cleanyourmail.toml"
        self.config.write_text(_config(self.server.port, str(self.dir / "state")),
                               encoding="utf-8")
        os.environ["CYM_PASSWORD"] = "secret"
        self.extra_args = ("--config", str(self.config))

    def tearDown(self):
        os.environ.pop("CYM_PASSWORD", None)
        self._temp.__exit__(None, None, None)

    def _disable_unsubscribe(self):
        text = self.config.read_text(encoding="utf-8")
        old = "[unsubscribe]\nenabled = true"
        self.assertIn(old, text)
        self.config.write_text(text.replace(old, "[unsubscribe]\nenabled = false"),
                               encoding="utf-8")

    def test_scan_classifies_and_caches(self):
        code, out, err = run_cli("scan", *self.extra_args)
        self.assertEqual(code, 0, err)
        self.assertIn("9/9 cached", out)
        code, out, err = run_cli("report", *self.extra_args, "--json")
        self.assertEqual(code, 0, err)
        self.assertIn('"newsletter"', out)
        self.assertIn('"spam"', out)

    def test_spanish_folder_with_space_move_and_undo(self):
        self.config.write_text(self.config.read_text(encoding="utf-8")
                               .replace('social = "Social"', 'social = "Redes sociales"'),
                               encoding="utf-8")
        self.assertEqual(run_cli("scan", *self.extra_args)[0], 0)
        self.assertEqual(run_cli("plan", *self.extra_args)[0], 0)
        plan_file = next((self.dir / "state").glob("*/plan.json"))
        code, out, err = run_cli("apply", str(plan_file), *self.extra_args,
                                 "--yes", "--action", "move")
        self.assertEqual(code, 0, err + out)

        def subjects(name):
            return [m.headers for m in self.state.box(name).messages.values()]
        self.assertTrue(any(b"new connection" in raw
                            for raw in subjects("CleanYourMail/Redes sociales")))
        code, out, err = run_cli("undo", *self.extra_args, "--yes")
        self.assertEqual(code, 0, err + out)
        self.assertTrue(any(b"new connection" in raw for raw in subjects("INBOX")))
        self.assertEqual(subjects("CleanYourMail/Redes sociales"), [])

    def test_message_without_message_id_is_kept_outside_gmail(self):
        self.state.add_message("INBOX", raw_message(
            "noid@example.com", "Weekly digest without id", OLD, {
                "List-Unsubscribe": "<https://example.com/u/noid>",
            }, include_message_id=False), imap_date(OLD))
        self.assertEqual(run_cli("scan", *self.extra_args)[0], 0)
        code, out, err = run_cli("plan", *self.extra_args, "--json")
        self.assertEqual(code, 0, err)
        plan = json.loads(out)["plan"]
        self.assertEqual(plan["stats"]["stays"].get("no_message_id"), 1)
        group = next(g for g in plan["groups"] if "noid@example.com" in g["senders"])
        self.assertEqual(group["actionable"], 0)

    def test_apply_skips_a_message_without_message_id_from_an_edited_plan(self):
        # An old or edited plan can still name it; apply must not move what undo
        # could not find again.
        noid = self.state.add_message("INBOX", raw_message(
            "news@example.com", "Weekly without id", OLD, {
                "List-Unsubscribe": "<https://example.com/u/abc>",
            }, include_message_id=False), imap_date(OLD))
        self.assertEqual(run_cli("scan", *self.extra_args)[0], 0)
        code, out, err = run_cli("plan", *self.extra_args, "--json")
        self.assertEqual(code, 0, err)
        plan_file = Path(json.loads(out)["path"])
        data = json.loads(plan_file.read_text(encoding="utf-8"))
        move = next(a for a in data["actions"] if a["type"] == "move"
                    and a["category"] == "newsletter")
        move["uids"] = sorted(set(move["uids"]) | {noid.uid})
        plan_file.write_text(json.dumps(data), encoding="utf-8")
        code, out, err = run_cli("apply", str(plan_file), *self.extra_args,
                                 "--yes", "--action", "move")
        self.assertIn(noid.uid, self.state.box("INBOX").messages)
        self.assertIn("no Message-ID", err)
        self.assertIn("1 problem(s)", out)

    def test_undo_restores_a_move_when_the_source_holds_a_duplicate(self):
        # A1-05: duplicate delivery. The starred copy stays; undo must still bring
        # the moved copy back instead of counting the starred one as restored.
        for box in self.state.boxes.values():
            box.messages.clear()
        headers = {"List-Unsubscribe": "<https://list.example/u>"}
        for flags in ([], ["\\Flagged"]):
            self.state.add_message("INBOX", raw_message(
                "news@list.example", "Weekly digest", OLD, headers, message_id="dup-1"),
                imap_date(OLD), flags=flags)
        self.assertEqual(run_cli("scan", *self.extra_args)[0], 0)
        self.assertEqual(run_cli("plan", *self.extra_args)[0], 0)
        plan_file = next((self.dir / "state").glob("*/plan.json"))
        code, out, err = run_cli("apply", str(plan_file), *self.extra_args,
                                 "--yes", "--action", "move")
        self.assertEqual(code, 0, err + out)
        self.assertEqual(len(self.state.box("INBOX").messages), 1)
        code, out, err = run_cli("undo", *self.extra_args, "--yes")
        self.assertEqual(code, 0, err + out)
        self.assertEqual(len(self.state.box("INBOX").messages), 2)
        self.assertEqual(self.state.box("CleanYourMail/Newsletters").messages, {})
        # A1-06: the summary counts messages, not operations.
        self.assertIn("1 messages restored, 0 missing, 0 operations refused", out)

    def test_apply_limit_moves_the_oldest_messages_of_a_large_group(self):
        # A4-12: --limit inside one group keeps its oldest UIDs.
        for box in self.state.boxes.values():
            box.messages.clear()
        headers = {"List-Unsubscribe": "<https://list.example/u>"}
        for days in (60, 200, 100):
            when = NOW - dt.timedelta(days=days)
            self.state.add_message("INBOX", raw_message(
                "news@list.example", f"Digest {days}", when, headers,
                message_id=f"age-{days}"), imap_date(when))
        self.assertEqual(run_cli("scan", *self.extra_args)[0], 0)
        self.assertEqual(run_cli("plan", *self.extra_args)[0], 0)
        plan_file = next((self.dir / "state").glob("*/plan.json"))
        code, out, err = run_cli("apply", str(plan_file), *self.extra_args,
                                 "--yes", "--action", "move", "--limit", "2")
        self.assertEqual(code, 0, err + out)
        moved = {m.message_id for m in self.state.box("CleanYourMail/Newsletters")
                 .messages.values()}
        self.assertEqual(moved, {"age-200@test", "age-100@test"})

    def test_move_that_leaves_the_source_is_journaled_incomplete(self):
        # Undo keeps its source duplicate check only for incomplete entries.
        self.assertEqual(run_cli("scan", *self.extra_args)[0], 0)
        self.assertEqual(run_cli("plan", *self.extra_args)[0], 0)
        plan_file = next((self.dir / "state").glob("*/plan.json"))
        self.state.move_keeps_source = True
        self.addCleanup(setattr, self.state, "move_keeps_source", False)
        before = len(self.state.box("INBOX").messages)
        code, out, err = run_cli("apply", str(plan_file), *self.extra_args,
                                 "--yes", "--action", "move")
        self.assertIn("still in source", err)
        journal = next((self.dir / "state").glob("*/journal.jsonl"))
        moves = [json.loads(line) for line in journal.read_text(encoding="utf-8").splitlines()
                 if line.strip() and json.loads(line).get("op") == "move"]
        self.assertTrue(moves)
        self.assertTrue(all(entry.get("incomplete") for entry in moves))
        # Undo sees the originals still in the source and does not duplicate them.
        self.state.move_keeps_source = False
        code, out, err = run_cli("undo", *self.extra_args, "--yes")
        self.assertEqual(code, 0, err + out)
        self.assertEqual(len(self.state.box("INBOX").messages), before)

    def test_move_is_journaled_when_the_leftover_check_fails(self):
        # A successful move must never be left without a journal entry.
        import imap

        self.assertEqual(run_cli("scan", *self.extra_args)[0], 0)
        self.assertEqual(run_cli("plan", *self.extra_args)[0], 0)
        before = len(self.state.box("INBOX").messages)
        original_move, original_flags = imap.MailClient.move, imap.MailClient.fetch_flags
        moved = {"done": False}

        def move(client, *args, **kwargs):
            result = original_move(client, *args, **kwargs)
            moved["done"] = True
            return result

        def fetch_flags(client, uids):
            if moved["done"]:
                raise imap.MailError("FETCH FLAGS failed: connection dropped")
            return original_flags(client, uids)

        with mock.patch.object(imap.MailClient, "move", move), \
                mock.patch.object(imap.MailClient, "fetch_flags", fetch_flags):
            code, out, err = run_cli("apply", *self.extra_args, "--yes", "--action", "move")
        self.assertNotEqual(code, 0, out + err)
        self.assertLess(len(self.state.box("INBOX").messages), before)
        journal = next((self.dir / "state").glob("*/journal.jsonl"))
        moves = [json.loads(line) for line in journal.read_text(encoding="utf-8").splitlines()
                 if line.strip() and json.loads(line).get("op") == "move"]
        self.assertEqual(len(moves), 1)
        self.assertTrue(moves[0].get("incomplete"))
        code, out, err = run_cli("undo", *self.extra_args, "--yes")
        self.assertEqual(code, 0, err + out)
        self.assertEqual(len(self.state.box("INBOX").messages), before)

    def test_scan_days_zero_reads_old_mail(self):
        ancient = NOW - dt.timedelta(days=800)
        self.state.add_message("INBOX", raw_message(
            "ancient@example.com", "Very old note", ancient, {}, message_id="ancient-1"),
            imap_date(ancient))
        code, out, err = run_cli("scan", *self.extra_args)
        self.assertEqual(code, 0, err)
        self.assertIn("9/9 cached", out)
        self.config.write_text(self.config.read_text(encoding="utf-8")
                               .replace("days = 365", "days = 0"), encoding="utf-8")
        code, out, err = run_cli("scan", *self.extra_args)
        self.assertEqual(code, 0, err)
        self.assertIn("10/10 cached", out)

    def test_plan_is_reversible_and_excludes_protected(self):
        self.assertEqual(run_cli("scan", *self.extra_args)[0], 0)
        code, out, err = run_cli("plan", *self.extra_args)
        self.assertEqual(code, 0, err)
        plan_text = (self.dir / "state").glob("*/plan.json")
        plan_file = next(plan_text, None)
        self.assertIsNotNone(plan_file, "plan.json was not written")
        plan = plan_file.read_text(encoding="utf-8")
        self.assertIn("bank.example", plan)
        data = json.loads(plan)
        protected = [group for group in data["groups"]
                     if group["domain"] == "bank.example"]
        self.assertTrue(protected, "protected sender missing from plan")
        self.assertTrue(protected[0]["protected"])
        self.assertEqual(protected[0]["actionable"], 0)
        protected_keys = {group["key"] for group in protected}
        for action in data["actions"]:
            self.assertNotIn(action["group"], protected_keys)
            if action["type"] == "move":
                self.assertTrue(action["uids"])
        self.assertTrue(any(action["type"] == "unsubscribe"
                            for action in data["actions"]))
        self.assertTrue(any(action["type"] == "move"
                            for action in data["actions"]))

    def test_apply_requires_confirmation_then_moves_and_undoes(self):
        self.assertEqual(run_cli("scan", *self.extra_args)[0], 0)
        self.assertEqual(run_cli("plan", *self.extra_args)[0], 0)
        plan_file = next((self.dir / "state").glob("*/plan.json"))
        code, out, err = run_cli("apply", str(plan_file), *self.extra_args)
        self.assertEqual(code, 3, err)
        self.assertIn("--yes", out)
        before = len(self.state.box("INBOX").messages)
        code, out, err = run_cli("apply", str(plan_file), *self.extra_args,
                                 "--yes", "--action", "move")
        self.assertEqual(code, 0, err + out)
        after = len(self.state.box("INBOX").messages)
        self.assertLess(after, before)
        self.assertGreater(len(self.state.box("CleanYourMail/Newsletters").messages), 0)
        self.assertGreater(len(self.state.box("Junk").messages), 0)
        code, out, err = run_cli("undo", *self.extra_args, "--yes")
        self.assertEqual(code, 0, err + out)
        self.assertEqual(len(self.state.box("INBOX").messages), before)

    def test_rules_export_has_no_bank(self):
        self.assertEqual(run_cli("scan", *self.extra_args)[0], 0)
        self.assertEqual(run_cli("plan", *self.extra_args)[0], 0)
        code, out, err = run_cli("rules", *self.extra_args, "--format", "gmail")
        self.assertEqual(code, 0, err)
        self.assertIn("apps:property", out)
        self.assertNotIn("alerts@bank.example", out)

    def test_apply_rechecks_protected_domains(self):
        self.assertEqual(run_cli("scan", *self.extra_args)[0], 0)
        self.assertEqual(run_cli("plan", *self.extra_args)[0], 0)
        plan_file = next((self.dir / "state").glob("*/plan.json"))
        text = self.config.read_text(encoding="utf-8")
        self.config.write_text(
            text.replace('protect_domains = ["bank.example"]',
                         'protect_domains = ["bank.example", "example.com"]'),
            encoding="utf-8")
        before = len(self.state.box("INBOX").messages)
        code, out, err = run_cli("apply", str(plan_file), *self.extra_args,
                                 "--yes", "--action", "move", "--action", "unsubscribe")
        self.assertEqual(code, 1, err + out)
        self.assertIn("skipped by policy", err)
        journal = next((self.dir / "state").glob("*/journal.jsonl"))
        entries = [json.loads(line) for line in
                   journal.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertFalse(any(entry.get("op") == "unsubscribe" for entry in entries))
        inbox_subjects = b" ".join(
            message.headers for message in self.state.box("INBOX").messages.values())
        self.assertIn(b"Weekly newsletter", inbox_subjects)
        self.assertLess(len(self.state.box("INBOX").messages), before)

    def test_apply_skips_uid_whose_cached_verdict_is_protected(self):
        # A1-04: plans are data; a move naming a protected UID must not run.
        self.state.add_message("INBOX", raw_message(
            "offers@shop.example", "Account upgrade sale: last chance", OLD,
            message_id="acct-1"), imap_date(OLD))
        uid = max(self.state.box("INBOX").messages)
        self.assertEqual(run_cli("scan", *self.extra_args)[0], 0)
        db = next((self.dir / "state").glob("*/cache.sqlite3"))
        conn = sqlite3.connect(str(db))
        try:
            category, protected = conn.execute(
                "SELECT category, protected FROM messages WHERE uid = ?", (uid,)).fetchone()
        finally:
            conn.close()
        self.assertTrue(protected)
        self.assertNotIn(category, {"transactional", "personal"})
        self.assertEqual(run_cli("plan", *self.extra_args)[0], 0)
        plan_file = next((self.dir / "state").glob("*/plan.json"))
        plan = json.loads(plan_file.read_text(encoding="utf-8"))
        self.assertFalse(any(uid in action.get("uids", []) for action in plan["actions"]))
        plan["actions"] = [{"id": "x1", "type": "move", "group": "g", "category": category,
                            "mailbox": "INBOX", "uids": [uid],
                            "dest": "CleanYourMail/Promotions"}]
        plan_file.write_text(json.dumps(plan), encoding="utf-8")
        code, out, err = run_cli("apply", str(plan_file), *self.extra_args,
                                 "--yes", "--action", "move")
        self.assertIn(uid, self.state.box("INBOX").messages, out + err)
        self.assertIn("skipped by policy", err)
        self.assertIn("0 messages filed", out)

    def test_unsubscribe_rechecks_current_policy(self):
        self.assertEqual(run_cli("scan", *self.extra_args)[0], 0)
        self.assertEqual(run_cli("plan", *self.extra_args)[0], 0)
        plan_file = next((self.dir / "state").glob("*/plan.json"))
        text = self.config.read_text(encoding="utf-8")
        text = text.replace('protect_domains = ["bank.example"]',
                            'protect_domains = ["bank.example", "example.com"]')
        text = text.replace("mailto = true", "mailto = false")
        self.config.write_text(text, encoding="utf-8")
        code, out, err = run_cli("unsubscribe", str(plan_file), *self.extra_args, "--yes")
        self.assertEqual(code, 0, err + out)
        self.assertIn("skip", out.lower())
        journal = next((self.dir / "state").glob("*/journal.jsonl"))
        entries = [json.loads(line) for line in
                   journal.read_text(encoding="utf-8").splitlines() if line.strip()]
        unsubs = [entry for entry in entries if entry.get("op") == "unsubscribe"]
        self.assertTrue(unsubs)
        self.assertTrue(all(entry.get("status") == "skipped" for entry in unsubs))

    def _plan_file(self):
        self.assertEqual(run_cli("scan", *self.extra_args)[0], 0)
        self.assertEqual(run_cli("plan", *self.extra_args)[0], 0)
        return next((self.dir / "state").glob("*/plan.json"))

    def _unsubscribe_offline(self, plan_file):
        import mail
        from unsub import UnsubResult

        def fake(account, secret, chosen, options, dry_run=False, graph=None):
            return UnsubResult("sent", chosen["mode"], chosen.get("url") or chosen["address"])

        with mock.patch.object(mail, "perform", side_effect=fake) as perform:
            code, out, err = run_cli("unsubscribe", str(plan_file), *self.extra_args, "--yes")
        sent = [call.args[2].get("url") or call.args[2].get("address")
                for call in perform.call_args_list]
        return code, out, err, sent

    def _edit_unsubscribe(self, plan_file, current, **changes):
        plan = json.loads(plan_file.read_text(encoding="utf-8"))
        action = next(a for a in plan["actions"]
                      if a["type"] == "unsubscribe" and a["target"] == current)
        action.update(changes)
        plan_file.write_text(json.dumps(plan), encoding="utf-8")

    def test_unsubscribe_refuses_a_target_not_in_the_cache(self):
        # A4-03: the target and sender of an edited plan are checked against the
        # cached List-Unsubscribe headers.
        plan_file = self._plan_file()
        self._edit_unsubscribe(plan_file, "unsub@shop.example", target="unsub@other.example")
        code, out, err, sent = self._unsubscribe_offline(plan_file)
        self.assertEqual(code, 0, err + out)
        self.assertEqual(sent, [])
        self.assertIn("not in the cached List-Unsubscribe headers", out)
        plan_file = self._plan_file()
        self._edit_unsubscribe(plan_file, "unsub@shop.example", sender="x@unrelated.example")
        code, out, err, sent = self._unsubscribe_offline(plan_file)
        self.assertEqual(code, 0, err + out)
        self.assertEqual(sent, [])
        self.assertIn("sender did not send", out)

    def test_unsubscribe_checks_every_sender_of_a_list(self):
        # A4-04: one list, two sending domains; the second becomes protected.
        for box in self.state.boxes.values():
            box.messages.clear()
        headers = {"List-Unsubscribe": "<https://lists.example/u/1>",
                   "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
                   "List-Id": "<weekly.lists.example>"}
        for index, sender in enumerate(("a@news.example", "b@other.example")):
            self.state.add_message("INBOX", raw_message(
                sender, f"Weekly {index}", OLD, headers, message_id=f"list-{index}"),
                imap_date(OLD))
        plan_file = self._plan_file()
        text = self.config.read_text(encoding="utf-8")
        self.config.write_text(text.replace('protect_domains = ["bank.example"]',
                                            'protect_domains = ["other.example"]'),
                               encoding="utf-8")
        code, out, err, sent = self._unsubscribe_offline(plan_file)
        self.assertEqual(code, 0, err + out)
        self.assertEqual(sent, [])

    def test_unsubscribe_remembers_a_sent_request_behind_a_skip(self):
        # A5-02: a later skipped row must not hide an earlier sent one.
        plan_file = self._plan_file()
        from store import Store

        store = Store(next((self.dir / "state").glob("*/cache.sqlite3")))
        try:
            for status in ("sent", "skipped"):
                store.record_unsub(run="r0", domain="shop.example", sender="deals@shop.example",
                                   target="unsub@shop.example", mode="mailto",
                                   status=status, code=None, note="")
        finally:
            store.close()
        code, out, err, sent = self._unsubscribe_offline(plan_file)
        self.assertEqual(code, 0, err + out)
        self.assertEqual(sent, [])
        self.assertIn("already requested", out)

    def test_plan_drops_an_unsubscribe_requested_in_the_last_30_days(self):
        # Final review I1: plan uses the same history as the send-time "already requested".
        plan_file = self._plan_file()
        before = json.loads(plan_file.read_text(encoding="utf-8"))
        unsubs = [a for a in before["actions"] if a["type"] == "unsubscribe"]
        self.assertTrue(unsubs)
        from store import Store

        store = Store(next((self.dir / "state").glob("*/cache.sqlite3")))
        try:
            for action in unsubs:
                store.record_unsub(run="r0", domain=action["domain"], sender=action["sender"],
                                   target=action["target"], mode=action["mode"],
                                   status="sent", code=None, note="")
        finally:
            store.close()
        self.assertEqual(run_cli("plan", *self.extra_args)[0], 0)
        after = json.loads(plan_file.read_text(encoding="utf-8"))
        self.assertFalse([a for a in after["actions"] if a["type"] == "unsubscribe"])

    def test_printed_unsubscribe_hint_reviews_first_without_a_limit(self):
        # Final review M4: --limit marks the plan decided, so the hint never carries it.
        self._newsletter_only()
        self.assertEqual(run_cli("scan", *self.extra_args)[0], 0)
        code, out, err = run_cli("plan", *self.extra_args)
        self.assertEqual(code, 0, err + out)
        plan_file = next((self.dir / "state").glob("*/plan.json"))
        self.assertIn(f"python tools/mail.py unsubscribe {plan_file}\n", out)
        self.assertNotIn("--limit", out)
        plan = json.loads(plan_file.read_text(encoding="utf-8"))
        plan["actions"] = [a for a in plan["actions"] if a["type"] == "unsubscribe"]
        self.assertTrue(plan["actions"])
        plan_file.write_text(json.dumps(plan), encoding="utf-8")
        code, out, err = run_cli("apply", str(plan_file), *self.extra_args)
        self.assertIn("only has unsubscribe actions", out)
        self.assertNotIn("--limit", out)

    def test_a_declined_unsubscribe_is_not_counted_as_sent(self):
        # A decline only stops the planner from offering the sender again; an explicit
        # request in an existing plan is still sent, and no journal entry is written.
        plan_file = self._plan_file()
        original = plan_file.read_text(encoding="utf-8")
        targets = [a["target"] for a in json.loads(original)["actions"]
                   if a["type"] == "unsubscribe"]
        self.assertTrue(targets)
        code, out, err = run_cli("unsubscribe", str(plan_file), *self.extra_args, "--skip")
        self.assertEqual(code, 0, err + out)
        self.assertFalse(list((self.dir / "state").glob("*/journal.jsonl")))
        self.assertEqual(run_cli("plan", *self.extra_args)[0], 0)
        replanned = json.loads(plan_file.read_text(encoding="utf-8"))
        self.assertFalse([a for a in replanned["actions"] if a["type"] == "unsubscribe"])
        plan_file.write_text(original, encoding="utf-8")
        code, out, err, sent = self._unsubscribe_offline(plan_file)
        self.assertEqual(code, 0, err + out)
        self.assertEqual(sorted(sent), sorted(targets))
        self.assertNotIn("already requested", out)

    def _newsletter_only(self):
        for box in self.state.boxes.values():
            box.messages.clear()
        self.state.add_message("INBOX", raw_message(
            "news@letters.example", "Weekly letter", OLD, {
                "List-Unsubscribe": "<https://letters.example/u/1>",
                "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
                "List-Id": "<weekly.letters.example>",
            }, message_id="letter-1"), imap_date(OLD))

    def test_unsubscribe_after_moving_and_rescanning_sends(self):
        # Guided flow: scan, plan, apply, scan again, unsubscribe. The moved mail has left
        # the inbox cache; the header seen at scan time still vouches for the target.
        self._newsletter_only()
        plan_file = self._plan_file()
        code, out, err = run_cli("apply", str(plan_file), *self.extra_args,
                                 "--yes", "--action", "move")
        self.assertEqual(code, 0, err + out)
        self.assertEqual(run_cli("scan", *self.extra_args)[0], 0)
        code, out, err, sent = self._unsubscribe_offline(plan_file)
        self.assertEqual(code, 0, err + out)
        self.assertEqual(sent, ["https://letters.example/u/1"])

    def test_unsubscribe_after_moving_still_refuses_targets_not_from_a_header(self):
        self._newsletter_only()
        plan_file = self._plan_file()
        self.assertEqual(run_cli("apply", str(plan_file), *self.extra_args,
                                 "--yes", "--action", "move")[0], 0)
        self.assertEqual(run_cli("scan", *self.extra_args)[0], 0)
        self._edit_unsubscribe(plan_file, "https://letters.example/u/1",
                               target="https://letters.example/u/2")
        code, out, err, sent = self._unsubscribe_offline(plan_file)
        self.assertEqual(sent, [])
        self.assertIn("not in the cached List-Unsubscribe headers", out)
        self._edit_unsubscribe(plan_file, "https://letters.example/u/2",
                               target="https://letters.example/u/1",
                               sender="x@unrelated.example")
        code, out, err, sent = self._unsubscribe_offline(plan_file)
        self.assertEqual(sent, [])
        self.assertIn("sender did not send", out)

    def test_unsubscribe_dry_run_shows_the_skips_of_the_real_run(self):
        plan_file = self._plan_file()
        self._edit_unsubscribe(plan_file, "unsub@shop.example", target="unsub@other.example")
        code, out, err = run_cli("unsubscribe", str(plan_file), *self.extra_args)
        self.assertEqual(code, 3, err + out)
        self.assertIn("not in the cached List-Unsubscribe headers", out)
        code, out, err = run_cli("unsubscribe", str(plan_file), *self.extra_args, "--json")
        self.assertEqual(code, 3, err + out)
        preview = {item["target"]: item for item in json.loads(out)["results"]}
        self.assertEqual(preview["unsub@other.example"]["status"], "skipped")
        # The dry run sends and records nothing.
        journal = next((self.dir / "state").glob("*/journal.jsonl"), None)
        if journal is not None:
            self.assertNotIn('"op": "unsubscribe"', journal.read_text(encoding="utf-8"))
        cache = next((self.dir / "state").glob("*/cache.sqlite3"))
        connection = sqlite3.connect(str(cache))
        try:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM unsubs").fetchone()[0], 0)
        finally:
            connection.close()
        code, out, err, sent = self._unsubscribe_offline(plan_file)
        self.assertEqual(sent, [])
        journal = next((self.dir / "state").glob("*/journal.jsonl"))
        real = {entry["target"]: entry for entry in
                (json.loads(line) for line in journal.read_text(encoding="utf-8").splitlines())
                if entry.get("op") == "unsubscribe"}
        self.assertEqual(real["unsub@other.example"]["status"], "skipped")
        self.assertEqual(real["unsub@other.example"]["note"],
                         preview["unsub@other.example"]["note"])

    def test_unsubscribe_dry_run_marks_what_would_be_sent(self):
        self._newsletter_only()
        plan_file = self._plan_file()
        code, out, err = run_cli("unsubscribe", str(plan_file), *self.extra_args, "--json")
        self.assertEqual(code, 3, err + out)
        results = json.loads(out)["results"]
        self.assertEqual([(item["target"], item["status"]) for item in results],
                         [("https://letters.example/u/1", "ready")])

    def test_scan_keeps_spam_headers_only_as_a_taint(self):
        self.state.add_message("INBOX", raw_message(
            "winner@prize.example", "You are a winner, act now", OLD, {
                "Authentication-Results": "mx.test; dmarc=fail",
                "List-Unsubscribe": "<https://prize.example/u>",
            }, message_id="spam-2"), imap_date(OLD))
        self.assertEqual(run_cli("scan", *self.extra_args)[0], 0)
        cache = next((self.dir / "state").glob("*/cache.sqlite3"))
        connection = sqlite3.connect(str(cache))
        try:
            row = connection.execute(
                "SELECT category FROM unsub_sources WHERE sender = 'winner@prize.example'"
            ).fetchone()
        finally:
            connection.close()
        self.assertEqual(row[0], "spam")
        from store import Store

        store = Store(cache)
        try:
            store.prune_mailbox("INBOX", [])
            senders = {sender for sender, _header in store.unsubscribe_headers()}
        finally:
            store.close()
        self.assertNotIn("winner@prize.example", senders)
        self.assertIn("news@example.com", senders)

    def _leave_the_cache(self, *, keep=()):
        """The person archives the mail elsewhere; the next scan no longer sees it."""
        box = self.state.box("INBOX")
        for uid in [uid for uid, item in box.messages.items()
                    if not any(word.encode() in item.headers for word in keep)]:
            box.messages.pop(uid)
        self.assertEqual(run_cli("scan", *self.extra_args)[0], 0)

    def _add_unsubscribe(self, plan_file, **action):
        plan = json.loads(plan_file.read_text(encoding="utf-8"))
        plan["actions"].append({"id": "u99", "type": "unsubscribe", "group": "edited",
                                "mode": "one-click", **action})
        plan_file.write_text(json.dumps(plan), encoding="utf-8")

    def test_unsubscribe_after_moves_still_sees_spam_of_the_domain(self):
        # Review 9a (a): the domain's spam went to Junk in the same run; no cached row is left.
        self._newsletter_only()
        self.state.add_message("INBOX", raw_message(
            "promo@letters.example", "You are a winner, act now", OLD, {
                "Authentication-Results": "mx.test; dmarc=fail",
            }, message_id="letter-spam"), imap_date(OLD))
        plan_file = self._plan_file()
        plan = json.loads(plan_file.read_text(encoding="utf-8"))
        self.assertTrue(any(a["type"] == "move" and a["dest"] == "__junk__"
                            for a in plan["actions"]))
        code, out, err = run_cli("apply", str(plan_file), *self.extra_args,
                                 "--yes", "--action", "move")
        self.assertEqual(code, 0, err + out)
        self.assertEqual(run_cli("scan", *self.extra_args)[0], 0)
        code, out, err, sent = self._unsubscribe_offline(plan_file)
        self.assertEqual(sent, [])
        self.assertIn("classified as spam", out)

    def test_unsubscribe_refuses_a_target_seen_in_spam_while_a_newsletter_carries_it(self):
        # Final review M3: the sender's spam taint applies even with clean cache rows.
        self._newsletter_only()
        plan_file = self._plan_file()
        from store import Store

        store = Store(next((self.dir / "state").glob("*/cache.sqlite3")))
        try:
            header = next(h for s, h in store.unsubscribe_headers()
                          if s == "news@letters.example")
            store.remember_unsubscribe_source("news@letters.example", header, "spam", False)
            store.connection.commit()
            self.assertTrue(store.sender_state("letters.example")[0])  # cache rows exist
        finally:
            store.close()
        code, out, err, sent = self._unsubscribe_offline(plan_file)
        self.assertEqual(code, 0, err + out)
        self.assertEqual(sent, [])
        self.assertIn("spam", out)

    def test_unsubscribe_refuses_a_sender_with_kept_protected_mail_while_cached(self):
        # Final review M3: the same for a protected taint.
        self._newsletter_only()
        plan_file = self._plan_file()
        from store import Store

        store = Store(next((self.dir / "state").glob("*/cache.sqlite3")))
        try:
            store.remember_unsubscribe_source("news@letters.example", "", "newsletter", True)
            store.connection.commit()
        finally:
            store.close()
        code, out, err, sent = self._unsubscribe_offline(plan_file)
        self.assertEqual(sent, [])
        self.assertIn("protected", out)

    def test_unsubscribe_refuses_a_protected_header_after_the_mail_left(self):
        # Review 9a (b): a protected notice carried List-Unsubscribe, then left the inbox.
        for box in self.state.boxes.values():
            box.messages.clear()
        self.state.add_message("INBOX", raw_message(
            "billing@store.example", "Your invoice is ready", OLD, {
                "List-Unsubscribe": "<https://store.example/u>",
                "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
            }, message_id="invoice-1"), imap_date(OLD))
        plan_file = self._plan_file()
        self._leave_the_cache()
        self._add_unsubscribe(plan_file, category="newsletter", domain="store.example",
                              sender="billing@store.example",
                              target="https://store.example/u")
        code, out, err, sent = self._unsubscribe_offline(plan_file)
        self.assertEqual(sent, [])
        self.assertIn("not in the cached List-Unsubscribe headers", out)

    def test_unsubscribe_refuses_a_spam_plan_relabelled_after_the_rows_left(self):
        # Review 9a (c): the same sender and header were seen as advertising and as spam.
        for box in self.state.boxes.values():
            box.messages.clear()
        headers = {"List-Unsubscribe": "<https://mixed.example/u>",
                   "List-Unsubscribe-Post": "List-Unsubscribe=One-Click"}
        self.state.add_message("INBOX", raw_message(
            "deals@mixed.example", "Big summer sale", OLD, headers,
            message_id="mixed-1"), imap_date(OLD))
        self.state.add_message("INBOX", raw_message(
            "deals@mixed.example", "You are a winner, act now", OLD, {
                **headers, "Authentication-Results": "mx.test; dmarc=fail"},
            message_id="mixed-2"), imap_date(OLD))
        plan_file = self._plan_file()
        self._leave_the_cache()
        self._add_unsubscribe(plan_file, category="newsletter", domain="mixed.example",
                              sender="deals@mixed.example",
                              target="https://mixed.example/u")
        code, out, err, sent = self._unsubscribe_offline(plan_file)
        self.assertEqual(sent, [])
        self.assertIn("not in the cached List-Unsubscribe headers", out)

    def test_unsubscribe_after_moves_ignores_the_plan_category(self):
        # A cold sender's header is never a kept source, whatever the plan says.
        for box in self.state.boxes.values():
            box.messages.clear()
        self.state.add_message("INBOX", raw_message(
            "news@kept.example", "Weekly letter", OLD, {
                "List-Unsubscribe": "<https://kept.example/u>",
                "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
                "List-Id": "<weekly.kept.example>",
            }, message_id="kept-1"), imap_date(OLD))
        self.state.add_message("INBOX", raw_message(
            "owner@kept.example", "Re: lunch tomorrow", OLD,
            message_id="kept-2"), imap_date(OLD))
        plan_file = self._plan_file()
        self._leave_the_cache()
        self._add_unsubscribe(plan_file, category="newsletter", domain="kept.example",
                              sender="news@kept.example", target="https://kept.example/u")
        code, out, err, sent = self._unsubscribe_offline(plan_file)
        self.assertEqual(sent, [])
        self.assertIn("now classified as personal", out)

    def test_apply_says_why_unsubscribes_did_not_run(self):
        # A1-08: a skipped move stops the unsubscribes; the output must say so.
        plan_file = self._plan_file()
        for message in self.state.box("INBOX").messages.values():
            if b"Weekly newsletter" in message.headers:
                message.flags.add("\\Flagged")
        code, out, err = run_cli("apply", str(plan_file), *self.extra_args,
                                 "--yes", "--action", "move", "--action", "unsubscribe")
        self.assertEqual(code, 1, err + out)
        self.assertIn("Unsubscribe requests were not sent", err)

    def test_unsubscribe_rechecks_current_category(self):
        self.assertEqual(run_cli("scan", *self.extra_args)[0], 0)
        self.assertEqual(run_cli("plan", *self.extra_args)[0], 0)
        plan_file = next((self.dir / "state").glob("*/plan.json"))
        cache = next((self.dir / "state").glob("*/cache.sqlite3"))
        connection = sqlite3.connect(str(cache))
        try:
            connection.execute(
                "UPDATE messages SET category = 'transactional' "
                "WHERE from_addr = 'deals@shop.example'")
            connection.commit()
        finally:
            connection.close()
        code, out, err = run_cli("unsubscribe", str(plan_file), *self.extra_args, "--yes")
        self.assertEqual(code, 0, err + out)
        self.assertIn("now classified", out)
        journal = next((self.dir / "state").glob("*/journal.jsonl"))
        entries = [json.loads(line) for line in
                   journal.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertFalse(any(entry.get("op") == "unsubscribe"
                             and entry.get("status") == "sent" for entry in entries))

    def test_apply_refuses_plan_without_uidvalidity(self):
        self.assertEqual(run_cli("scan", *self.extra_args)[0], 0)
        self.assertEqual(run_cli("plan", *self.extra_args)[0], 0)
        plan_file = next((self.dir / "state").glob("*/plan.json"))
        plan = json.loads(plan_file.read_text(encoding="utf-8"))
        plan["uidvalidity"] = {}
        plan_file.write_text(json.dumps(plan), encoding="utf-8")
        before = len(self.state.box("INBOX").messages)
        code, out, err = run_cli("apply", str(plan_file), *self.extra_args,
                                 "--yes", "--action", "move")
        self.assertEqual(code, 2, err + out)
        self.assertEqual(len(self.state.box("INBOX").messages), before)

    def test_apply_refuses_old_trash_plan(self):
        self.assertEqual(run_cli("scan", *self.extra_args)[0], 0)
        self.assertEqual(run_cli("plan", *self.extra_args)[0], 0)
        plan_file = next((self.dir / "state").glob("*/plan.json"))
        plan = json.loads(plan_file.read_text(encoding="utf-8"))
        for action in plan["actions"]:
            if action["type"] == "move":
                action["dest"] = "__trash__"
        plan_file.write_text(json.dumps(plan), encoding="utf-8")
        before = len(self.state.box("INBOX").messages)
        code, out, err = run_cli("apply", str(plan_file), *self.extra_args,
                                 "--yes", "--action", "move")
        self.assertEqual(code, 2, err + out)
        self.assertIn("run plan again", err + out)
        self.assertEqual(len(self.state.box("INBOX").messages), before)

    def test_apply_move_limit_and_undo(self):
        self.assertEqual(run_cli("scan", *self.extra_args)[0], 0)
        self.assertEqual(run_cli("plan", *self.extra_args)[0], 0)
        plan_file = next((self.dir / "state").glob("*/plan.json"))
        before = len(self.state.box("INBOX").messages)
        code, out, err = run_cli("apply", str(plan_file), *self.extra_args,
                                 "--yes", "--action", "move", "--limit", "1")
        self.assertEqual(code, 0, err + out)
        self.assertEqual(len(self.state.box("INBOX").messages), before - 1)
        code, out, err = run_cli("undo", *self.extra_args, "--yes")
        self.assertEqual(code, 0, err + out)
        self.assertEqual(len(self.state.box("INBOX").messages), before)

    def test_copy_fallback_journals_copyuid_and_undoes(self):
        # UIDPLUS without MOVE: COPYUID arrives in the tagged OK of COPY.
        self.state.move = False
        self.addCleanup(setattr, self.state, "move", True)
        self.assertEqual(run_cli("scan", *self.extra_args)[0], 0)
        self.assertEqual(run_cli("plan", *self.extra_args)[0], 0)
        plan_file = next((self.dir / "state").glob("*/plan.json"))
        before = len(self.state.box("INBOX").messages)
        code, out, err = run_cli("apply", str(plan_file), *self.extra_args,
                                 "--yes", "--action", "move")
        self.assertEqual(code, 0, err + out)
        self.assertLess(len(self.state.box("INBOX").messages), before)
        journal = next((self.dir / "state").glob("*/journal.jsonl"))
        moves = [json.loads(line) for line in journal.read_text(encoding="utf-8").splitlines()
                 if line.strip() and json.loads(line).get("op") == "move"]
        self.assertTrue(moves)
        for entry in moves:
            self.assertEqual(sorted(int(uid) for uid in entry["mapping"]),
                             sorted(entry["uids"]), entry)
            dest = self.state.box(entry["dst"])
            for new_uid in entry["mapping"].values():
                self.assertIn(int(new_uid), dest.messages)
        code, out, err = run_cli("undo", *self.extra_args, "--yes")
        self.assertEqual(code, 0, err + out)
        self.assertEqual(len(self.state.box("INBOX").messages), before)

    def test_undo_restores_non_ascii_message_id(self):
        # A sender-controlled Message-ID with non-ASCII characters must not
        # crash undo with a traceback.
        for box in self.state.boxes.values():
            box.messages.clear()
        self.state.add_message("INBOX", raw_message(
            "news@list.example", "Weekly digest", OLD,
            {"List-Unsubscribe": "<https://list.example/u>"},
            message_id="café-1"), imap_date(OLD))
        self.assertEqual(run_cli("scan", *self.extra_args)[0], 0)
        self.assertEqual(run_cli("plan", *self.extra_args)[0], 0)
        code, out, err = run_cli("apply", *self.extra_args, "--yes", "--action", "move")
        self.assertEqual(code, 0, err + out)
        self.assertEqual(self.state.box("INBOX").messages, {})
        code, out, err = run_cli("undo", *self.extra_args, "--yes")
        self.assertEqual(code, 0, err + out)
        self.assertEqual(len(self.state.box("INBOX").messages), 1)

    def test_undo_reports_non_ascii_message_id_the_server_cannot_search(self):
        for box in self.state.boxes.values():
            box.messages.clear()
        self.state.add_message("INBOX", raw_message(
            "news@list.example", "Weekly digest", OLD,
            {"List-Unsubscribe": "<https://list.example/u>"},
            message_id="café-1"), imap_date(OLD))
        self.assertEqual(run_cli("scan", *self.extra_args)[0], 0)
        self.assertEqual(run_cli("plan", *self.extra_args)[0], 0)
        code, out, err = run_cli("apply", *self.extra_args, "--yes", "--action", "move")
        self.assertEqual(code, 0, err + out)
        # Without the COPYUID mapping undo must search the destination by Message-ID.
        journal = next((self.dir / "state").glob("*/journal.jsonl"))
        entries = [json.loads(line) for line in
                   journal.read_text(encoding="utf-8").splitlines() if line.strip()]
        for entry in entries:
            if entry.get("op") == "move":
                entry["mapping"] = {}
        journal.write_text("".join(json.dumps(entry) + "\n" for entry in entries),
                           encoding="utf-8")
        self.state.charset_search = False
        self.addCleanup(setattr, self.state, "charset_search", True)
        code, out, err = run_cli("undo", *self.extra_args, "--yes")
        self.assertEqual(code, 1, err + out)
        self.assertIn("1 missing", out)
        self.assertIn("Message-ID", err)
        self.assertEqual(self.state.box("INBOX").messages, {})

    def test_undo_last_skips_a_later_unsubscribe_run(self):
        # Documented flow: apply moves, then unsubscribe, then `undo --yes`.
        self.assertEqual(run_cli("scan", *self.extra_args)[0], 0)
        self.assertEqual(run_cli("plan", *self.extra_args)[0], 0)
        before = len(self.state.box("INBOX").messages)
        code, out, err = run_cli("apply", *self.extra_args, "--yes", "--action", "move")
        self.assertEqual(code, 0, err + out)
        self.assertLess(len(self.state.box("INBOX").messages), before)
        move_run = json.loads(run_cli("journal", "--json", *self.extra_args)[1])["runs"][0]["run"]
        # No network: with unsubscribe disabled the skips are still journaled as a run.
        self._disable_unsubscribe()
        code, out, err = run_cli("unsubscribe", *self.extra_args, "--yes")
        self.assertEqual(code, 0, err + out)
        # Both runs can share a second; date the move run earlier so the
        # unsubscribe run is unambiguously the newest.
        journal = next((self.dir / "state").glob("*/journal.jsonl"))
        entries = [json.loads(line) for line in
                   journal.read_text(encoding="utf-8").splitlines() if line.strip()]
        for entry in entries:
            if entry["run"] == move_run:
                entry["ts"] = "2000-01-01T00:00:00+00:00"
        journal.write_text("".join(json.dumps(entry) + "\n" for entry in entries),
                           encoding="utf-8")
        runs = json.loads(run_cli("journal", "--json", *self.extra_args)[1])["runs"]
        self.assertEqual(len(runs), 2)
        self.assertNotEqual(runs[0]["run"], move_run)
        code, out, err = run_cli("undo", *self.extra_args, "--yes")
        self.assertEqual(code, 0, err + out)
        self.assertIn(f"Picked run {move_run}", out)
        self.assertEqual(len(self.state.box("INBOX").messages), before)
        # A second `undo --yes` does not retry the same run or reach further back.
        code, out, err = run_cli("undo", *self.extra_args, "--yes")
        self.assertEqual(code, 0, err + out)
        self.assertIn("Nothing to undo", out)
        self.assertIn("was already undone (fully or partly)", out)
        self.assertIn(f"undo --run {move_run} --yes", out)
        code, out, err = run_cli("undo", *self.extra_args, "--yes", "--json")
        self.assertEqual(code, 0, err + out)
        payload = json.loads(out)
        self.assertIsNone(payload["run"])
        self.assertEqual(payload["already_undone"], move_run)

    def test_undo_last_with_only_unsubscribe_runs_says_nothing_to_undo(self):
        self.assertEqual(run_cli("scan", *self.extra_args)[0], 0)
        self.assertEqual(run_cli("plan", *self.extra_args)[0], 0)
        self._disable_unsubscribe()
        code, out, err = run_cli("unsubscribe", *self.extra_args, "--yes")
        self.assertEqual(code, 0, err + out)
        code, out, err = run_cli("undo", *self.extra_args, "--yes")
        self.assertEqual(code, 0, err + out)
        self.assertIn("Nothing to undo", out)
        self.assertNotIn("has no reversible actions", out)

    def test_apply_limit_never_splits_a_sender(self):
        box = self.state.box("INBOX")
        box.messages.clear()
        for n, sender in enumerate(("a@big.example", "a@big.example", "b@small.example", "b@small.example")):
            self.state.add_message("INBOX", raw_message(
                sender, "Weekly newsletter", OLD, {
                    "List-Unsubscribe": "<https://example.com/u/%d>" % n,
                }, message_id="split-%d" % n), imap_date(OLD))
        self.assertEqual(run_cli("scan", *self.extra_args)[0], 0)
        self.assertEqual(run_cli("plan", *self.extra_args)[0], 0)
        plan_file = next((self.dir / "state").glob("*/plan.json"))
        code, out, err = run_cli("apply", str(plan_file), *self.extra_args,
                                 "--yes", "--action", "move", "--limit", "3")
        self.assertEqual(code, 0, err + out)
        left = self.state.box("INBOX").messages
        self.assertEqual({m.message_id for m in left.values()}, {"split-2@test", "split-3@test"})
        moved = {m.message_id for name, other in self.state.boxes.items()
                 if name != "INBOX" for m in other.messages.values()}
        self.assertEqual(moved, {"split-0@test", "split-1@test"})

    def test_doctor_rejects_bad_password(self):
        os.environ["CYM_PASSWORD"] = "wrong"
        code, out, err = run_cli("doctor", *self.extra_args)
        self.assertEqual(code, 2)
        self.assertIn("authentication failed", (out + err).lower())

class GmailArchiveIntegrationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.state = FakeIMAPState(gmail=True)
        cls.server = FakeIMAPServer(cls.state).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.stop()

    def setUp(self):
        for box in self.state.boxes.values():
            box.messages.clear()
        if "All Mail" not in self.state.boxes:
            self.state.add_box("All Mail", ["\\All"])
        self.state.add_message("INBOX", raw_message(
            "news@example.com", "Weekly newsletter", OLD, {
                "List-Unsubscribe": "<https://example.com/u>",
                "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
            }, message_id="gmail-news-1"), imap_date(OLD))
        self._temp = TempDir()
        self.dir = self._temp.__enter__()
        self.config = self.dir / "cleanyourmail.toml"
        self.config.write_text(_config(self.server.port, str(self.dir / "state")),
                               encoding="utf-8")
        os.environ["CYM_PASSWORD"] = "secret"
        self.extra_args = ("--config", str(self.config))

    def tearDown(self):
        os.environ.pop("CYM_PASSWORD", None)
        self._temp.__exit__(None, None, None)

    def _prepare(self):
        self.assertEqual(run_cli("scan", *self.extra_args)[0], 0)
        code, out, err = run_cli("plan", *self.extra_args, "--mode", "archive")
        self.assertEqual(code, 0, err)
        return next((self.dir / "state").glob("*/plan.json"))

    def test_gmail_archive_and_undo(self):
        plan_file = self._prepare()
        code, out, err = run_cli("apply", str(plan_file), *self.extra_args,
                                 "--yes", "--action", "move")
        self.assertEqual(code, 0, err + out)
        self.assertEqual(len(self.state.box("INBOX").messages), 0)
        self.assertEqual(len(self.state.box("All Mail").messages), 1)
        journal = next((self.dir / "state").glob("*/journal.jsonl"))
        entries = [json.loads(line) for line in journal.read_text(encoding="utf-8").splitlines()
                   if line.strip()]
        archive_entry = next(entry for entry in entries if entry["op"] == "label_remove")
        self.assertTrue(archive_entry["msgids"])
        code, out, err = run_cli("undo", *self.extra_args, "--yes")
        self.assertEqual(code, 0, err + out)
        self.assertEqual(len(self.state.box("INBOX").messages), 1)
        self.assertEqual(len(self.state.box("All Mail").messages), 0)

    def test_gmail_archive_undo_without_gm_msgid(self):
        plan_file = self._prepare()
        code, out, err = run_cli("apply", str(plan_file), *self.extra_args,
                                 "--yes", "--action", "move")
        self.assertEqual(code, 0, err + out)
        journal = next((self.dir / "state").glob("*/journal.jsonl"))
        lines = []
        for line in journal.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            entry = json.loads(line)
            if entry.get("op") == "label_remove":
                entry["msgids"] = {}
            lines.append(json.dumps(entry))
        journal.write_text("\n".join(lines) + "\n", encoding="utf-8")
        code, out, err = run_cli("undo", *self.extra_args, "--yes")
        self.assertEqual(code, 0, err + out)
        self.assertEqual(len(self.state.box("INBOX").messages), 1)

    def test_undo_refuses_without_all_mail(self):
        plan_file = self._prepare()
        code, out, err = run_cli("apply", str(plan_file), *self.extra_args,
                                 "--yes", "--action", "move")
        self.assertEqual(code, 0, err + out)
        del self.state.boxes["All Mail"]
        code, out, err = run_cli("undo", *self.extra_args, "--yes")
        self.assertEqual(code, 2, err + out)

    def test_gmail_archive_skips_mail_outside_the_inbox(self):
        # A1-07: Gmail archive removes the Inbox label; mail in another label has none.
        if "Receipts old" not in self.state.boxes:
            self.state.add_box("Receipts old")
        self.state.box("Receipts old").messages.clear()
        self.state.add_message("Receipts old", raw_message(
            "news@example.com", "Older newsletter", OLD, {
                "List-Unsubscribe": "<https://example.com/u>",
            }, message_id="gmail-news-old"), imap_date(OLD))
        self.assertEqual(run_cli("scan", *self.extra_args, "--mailbox", "INBOX",
                                 "--mailbox", "Receipts old")[0], 0)
        code, out, err = run_cli("plan", *self.extra_args, "--mode", "archive", "--json")
        self.assertEqual(code, 0, err)
        payload = json.loads(out)
        self.assertEqual(payload["plan"]["stats"]["stays"].get("not_in_inbox"), 1)
        moves = [a for a in payload["plan"]["actions"] if a["type"] == "move"]
        self.assertEqual({a["mailbox"] for a in moves}, {"INBOX"})
        # An edited plan that archives from the label is refused for those messages.
        plan_file = Path(payload["path"])
        data = json.loads(plan_file.read_text(encoding="utf-8"))
        uid = next(iter(self.state.box("Receipts old").messages))
        data["actions"].append({**moves[0], "id": "a99", "mailbox": "Receipts old",
                                "uids": [uid]})
        plan_file.write_text(json.dumps(data), encoding="utf-8")
        code, out, err = run_cli("apply", str(plan_file), *self.extra_args,
                                 "--yes", "--action", "move")
        self.assertIn("not in the inbox", err)
        journal = next((self.dir / "state").glob("*/journal.jsonl"))
        entries = [json.loads(line) for line in journal.read_text(encoding="utf-8").splitlines()
                   if line.strip()]
        self.assertEqual({e.get("mailbox") for e in entries if e.get("op") == "label_remove"},
                         {"INBOX"})

    def test_gmail_folder_move_skips_a_message_without_message_id(self):
        # Only Gmail archive journals X-GM-MSGID; a folder move of an edited plan
        # must leave a message without a Message-ID in place.
        for box in self.state.boxes.values():
            box.messages.clear()
        noid = self.state.add_message("INBOX", raw_message(
            "news@example.com", "Weekly newsletter", OLD, {
                "List-Unsubscribe": "<https://example.com/u>",
            }, include_message_id=False), imap_date(OLD))
        self.assertEqual(run_cli("scan", *self.extra_args)[0], 0)
        code, out, err = run_cli("plan", *self.extra_args, "--json")
        self.assertEqual(code, 0, err)
        payload = json.loads(out)
        self.assertEqual(payload["plan"]["stats"]["stays"].get("no_message_id"), 1)
        plan_file = Path(payload["path"])
        data = json.loads(plan_file.read_text(encoding="utf-8"))
        data["actions"].append({"id": "a9", "type": "move", "group": "g",
                                "category": "newsletter", "mailbox": "INBOX",
                                "uids": [noid.uid], "dest": "CleanYourMail/Newsletters"})
        plan_file.write_text(json.dumps(data), encoding="utf-8")
        code, out, err = run_cli("apply", str(plan_file), *self.extra_args,
                                 "--yes", "--action", "move")
        self.assertIn(noid.uid, self.state.box("INBOX").messages)
        self.assertIn("no Message-ID", err)

    def test_gmail_archive_without_message_id_uses_gm_msgid(self):
        for box in self.state.boxes.values():
            box.messages.clear()
        self.state.add_message("INBOX", raw_message(
            "news@example.com", "Weekly newsletter", OLD, {
                "List-Unsubscribe": "<https://example.com/u>",
                "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
            }, include_message_id=False), imap_date(OLD))
        plan_file = self._prepare()
        code, out, err = run_cli("apply", str(plan_file), *self.extra_args,
                                 "--yes", "--action", "move")
        self.assertEqual(code, 0, err + out)
        self.assertEqual(len(self.state.box("INBOX").messages), 0)
        journal = next((self.dir / "state").glob("*/journal.jsonl"))
        entry = next(json.loads(line) for line in
                     journal.read_text(encoding="utf-8").splitlines()
                     if line.strip() and json.loads(line).get("op") == "label_remove")
        self.assertTrue(entry["msgids"])
        code, out, err = run_cli("undo", *self.extra_args, "--yes")
        self.assertEqual(code, 0, err + out)
        self.assertEqual(len(self.state.box("INBOX").messages), 1)
