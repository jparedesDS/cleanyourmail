"""The commands over Microsoft Graph, end to end against tests/fakegraph.py. No real mailbox."""
from __future__ import annotations

import datetime as dt
import imaplib
import json
import os
import smtplib
import socket
import unittest
from unittest.mock import patch

from helpers import TempDir, run_cli
import fakegraph
from fakegraph import FakeGraphServer, FakeGraphState
import graph
import imap
import oauth_ms
from config import load_config
from graph_ids import IdMap

NOW = dt.datetime.now(dt.timezone.utc)
_CREATE_CONNECTION = socket.create_connection


def _no_network(*args, **kwargs):
    raise AssertionError("network: a Graph test tried to use IMAP/SMTP")


def _local_only(address, *args, **kwargs):
    if address[0] not in {"127.0.0.1", "localhost"}:
        raise AssertionError(f"network: a Graph test tried to reach {address[0]}")
    return _CREATE_CONNECTION(address, *args, **kwargs)


def iso(days: float) -> str:
    return (NOW - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")


def config_text(state_dir: str) -> str:
    return f"""
state_dir = "{state_dir.replace(chr(92), '/')}"

[account]
name = "test"
email = "tester@outlook.com"
imap_host = "imap.invalid"
auth = "xoauth2"
oauth = "microsoft"
transport = "graph"
oauth_client_id = "client-123"

[scan]
mailboxes = ["INBOX"]
days = 365
batch_size = 50

[policy]
min_age_days = 30
max_messages_per_run = 500
max_messages_per_group = 100

[unsubscribe]
enabled = true
one_click = true
mailto = false
http_get = false
delay_seconds = 0

[folders]
root = "CleanYourMail"
create = true
"""


class GraphCliTest(unittest.TestCase):
    def setUp(self):
        self._temp = TempDir()
        self.temp = self._temp.__enter__()
        self.state_dir = self.temp / "state"
        self.config = self.temp / "cleanyourmail.toml"
        self.config.write_text(config_text(str(self.state_dir)), encoding="utf-8")
        self.fake = FakeGraphState()
        self.server = FakeGraphServer(self.fake).__enter__()
        env = {"CYM_OAUTH_STORE": str(self.temp / "oauth.json")}
        # Offline guard: any fallback to IMAP/SMTP or a non-local host fails loudly.
        self.mail_client_init = patch.object(imap.MailClient, "__init__",
                                             side_effect=_no_network)
        self._patches = [patch.dict(os.environ, env),
                         patch.object(graph, "GRAPH_BASE", self.server.base),
                         patch("oauth_ms.access_token", return_value="t"),
                         self.mail_client_init,
                         patch.object(imap.MailClient, "connect", side_effect=_no_network),
                         patch.object(imaplib, "IMAP4", side_effect=_no_network),
                         patch.object(imaplib, "IMAP4_SSL", side_effect=_no_network),
                         patch.object(smtplib, "SMTP", side_effect=_no_network),
                         patch.object(smtplib, "SMTP_SSL", side_effect=_no_network),
                         patch.object(socket, "create_connection", side_effect=_local_only)]
        for item in self._patches:
            item.start()
        self.state_path = load_config(str(self.config)).state_path()

    def tearDown(self):
        for item in reversed(self._patches):
            item.stop()
        self.server.__exit__(None, None, None)
        self._temp.__exit__(None, None, None)

    def cli(self, *args):
        return run_cli(*args, "--config", str(self.config))

    # --- helpers ---------------------------------------------------------

    def seed(self) -> list[str]:
        """6 newsletters (index 0 newest), a bank notice, a starred promo, a header-less item."""
        news = []
        for index in range(6):
            news.append(self.fake.add_message(headers=[
                ("From", "Letters <news@letters.example>"),
                ("To", "tester@outlook.com"),
                ("Subject", f"Weekly digest {index}"),
                ("Message-ID", f"<news-{index}@letters.example>"),
                ("List-Unsubscribe", "<https://letters.example/u>"),
                ("List-Unsubscribe-Post", "List-Unsubscribe=One-Click"),
            ], received=iso(10 + index)))
        self.bank = self.fake.add_message(headers=[
            ("From", "alerts@bank.example"), ("To", "tester@outlook.com"),
            ("Subject", "Your statement is ready"), ("Message-ID", "<bank-1@bank.example>"),
        ], received=iso(40))
        self.promo = self.fake.add_message(headers=[
            ("From", "deals@shop.example"), ("To", "tester@outlook.com"),
            ("Subject", "Big sale this weekend"), ("Message-ID", "<promo-1@shop.example>"),
            ("List-Unsubscribe", "<https://shop.example/u>"),
        ], received=iso(40), flagged=True)
        self.bare = self.fake.add_message(headers=[], received=iso(40))
        return news

    def folder_id(self, name: str) -> str:
        return next(key for key, folder in self.fake.folders.items()
                    if folder["displayName"] == name)

    def where(self, message_id: str) -> str:
        return self.fake.messages[message_id]["parentFolderId"]

    def scan_and_plan(self, *plan_args):
        code, out, err = self.cli("scan")
        self.assertEqual(code, 0, err)
        code, out, err = self.cli("plan", "--save", str(self.temp / "plan.json"), *plan_args)
        self.assertEqual(code, 0, err)
        return json.loads((self.temp / "plan.json").read_text(encoding="utf-8"))

    def apply(self, *extra):
        return self.cli("apply", str(self.temp / "plan.json"), "--yes", "--action", "move",
                        "--json", *extra)

    def journal_moves(self, run: str) -> list[dict]:
        lines = (self.state_path / "journal.jsonl").read_text(encoding="utf-8").splitlines()
        entries = [json.loads(line) for line in lines if line.strip()]
        return [entry for entry in entries if entry.get("run") == run and entry["op"] == "move"]

    def moved_round(self):
        news = self.seed()
        plan = self.scan_and_plan()
        code, out, err = self.apply("--limit", "5")
        return news, plan, code, out, err

    # --- tests -----------------------------------------------------------

    def test_scan_plan_apply_undo_round_trip(self):
        news, plan, code, out, err = self.moved_round()
        groups = [g for g in plan["groups"] if g["category"] == "newsletter"]
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0]["count"], 6)
        stays = plan["stats"]["stays"]
        self.assertEqual(stays.get("protected"), 1)
        self.assertEqual(stays.get("starred"), 1)
        self.assertEqual(stays.get("no_headers"), 1)

        self.assertEqual(code, 0, err)
        result = json.loads(out)
        self.assertEqual(result["moved"], 5)
        folder = self.folder_id("Newsletters")
        parent = self.fake.folders[folder]["parentFolderId"]
        self.assertEqual(self.fake.folders[parent]["displayName"], "CleanYourMail")
        # Oldest first: the newest newsletter (index 0) stays.
        self.assertEqual(self.where(news[0]), "folder-inbox")
        for message_id in news[1:]:
            self.assertEqual(self.where(message_id), folder)
        for message_id in (self.bank, self.promo, self.bare):
            self.assertEqual(self.where(message_id), "folder-inbox")
        self.assertIn(("POST", "/me/mailFolders"), self.fake.requests)

        entries = self.journal_moves(result["run"])
        self.assertEqual(sorted(entries[0]["graph_ids"].values()), sorted(news[1:]))

        code, out, err = self.cli("undo", "--run", result["run"], "--yes")
        self.assertEqual(code, 0, out + err)
        for message_id in news:
            self.assertIn(message_id, self.fake.messages)  # same immutable IDs
            self.assertEqual(self.where(message_id), "folder-inbox")
        self.assertEqual(len(self.fake.messages), 9)

    def test_hidden_headers_are_built_from_properties(self):
        news = self.seed()
        hidden = [self.fake.add_message(headers=[
            ("From", "Letters <news@letters.example>"), ("To", "tester@outlook.com"),
            ("Subject", f"Old digest {i}"), ("Message-ID", f"<old-{i}@letters.example>"),
        ], received=iso(100 + i), headers_hidden=True) for i in range(2)]
        self.assertEqual(self.fake.messages[hidden[0]]["internetMessageHeaders"], [])
        plan = self.scan_and_plan()
        self.assertEqual(plan["stats"]["stays"].get("no_headers"), 1)  # only the bare item
        group = next(g for g in plan["groups"] if g["category"] == "newsletter")
        self.assertEqual(group["count"], 8)
        code, out, err = self.apply("--limit", "10")
        self.assertEqual(code, 0, err)
        result = json.loads(out)
        folder = self.folder_id("Newsletters")
        for message_id in hidden:
            self.assertEqual(self.where(message_id), folder)
        self.assertEqual(self.where(self.bare), "folder-inbox")
        code, out, err = self.cli("undo", "--run", result["run"], "--yes")
        self.assertEqual(code, 0, out + err)
        for message_id in hidden + news:
            self.assertEqual(self.where(message_id), "folder-inbox")

    def test_unsubscribe_after_moves_on_graph(self):
        self.config.write_text(config_text(str(self.state_dir)).replace(
            "mailto = false", "mailto = true"), encoding="utf-8")
        for index in range(3):
            self.fake.add_message(headers=[
                ("From", "Letters <news@letters.example>"), ("To", "tester@outlook.com"),
                ("Subject", f"Weekly digest {index}"),
                ("Message-ID", f"<mt-{index}@letters.example>"),
                ("List-Unsubscribe", "<mailto:unsub@letters.example?subject=stop>"),
            ], received=iso(10 + index))
        plan = self.scan_and_plan()
        self.assertTrue([a for a in plan["actions"] if a["type"] == "unsubscribe"])
        with patch("oauth_ms.granted_scopes", return_value={"mail.send", "mail.readwrite"}):
            code, out, err = self.cli("unsubscribe", str(self.temp / "plan.json"), "--yes",
                                      "--json")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(len(self.fake.sent), 1)
        message = self.fake.sent[0]["message"]
        self.assertEqual(message["toRecipients"],
                         [{"emailAddress": {"address": "unsub@letters.example"}}])
        self.assertEqual(message["body"]["contentType"], "Text")
        self.assertTrue(self.fake.sent[0]["saveToSentItems"])

    def test_unsubscribe_graph_unreachable_marks_mailto_failed(self):
        self.config.write_text(config_text(str(self.state_dir)).replace(
            "mailto = false", "mailto = true"), encoding="utf-8")
        for name in ("letters", "digest"):
            for index in range(2):
                self.fake.add_message(headers=[
                    ("From", f"News <news@{name}.example>"), ("To", "tester@outlook.com"),
                    ("Subject", f"Weekly {name} {index}"),
                    ("Message-ID", f"<{name}-{index}@{name}.example>"),
                    ("List-Unsubscribe", f"<mailto:unsub@{name}.example?subject=stop>"),
                ], received=iso(10 + index))
        self.scan_and_plan()
        self.fake.deny_all_status = 500
        code, out, err = self.cli("unsubscribe", str(self.temp / "plan.json"), "--yes", "--json")
        results = json.loads(out)["results"]
        self.assertEqual([item["status"] for item in results], ["failed", "failed"], err)
        for item in results:
            self.assertIn("Microsoft Graph", item["note"])
        self.assertEqual(self.fake.sent, [])
        self.assertEqual(code, 1)

    def test_undo_after_id_map_lost(self):
        news, _plan, code, out, err = self.moved_round()
        self.assertEqual(code, 0, err)
        run = json.loads(out)["run"]
        (self.state_path / "graph-ids.sqlite3").unlink()
        code, out, err = self.cli("undo", "--run", run, "--yes")
        self.assertEqual(code, 0, out + err)
        self.assertIn("5 messages restored", out)
        for message_id in news:
            self.assertEqual(self.where(message_id), "folder-inbox")

    def test_undo_after_id_map_lost_and_rescan(self):
        news, _plan, code, out, err = self.moved_round()
        self.assertEqual(code, 0, err)
        run = json.loads(out)["run"]
        old_uids = set(self.journal_moves(run)[0]["graph_ids"])
        (self.state_path / "graph-ids.sqlite3").unlink()
        # New mail first, so the rescan hands the small UIDs to other messages.
        for index in range(3):
            self.fake.add_message(headers=[
                ("From", f"friend{index}@example.org"), ("Subject", f"Hello {index}"),
                ("Message-ID", f"<hello-{index}@example.org>")], received=iso(1))
        code, out, err = self.cli("scan")
        self.assertEqual(code, 0, err)
        ids = IdMap(self.state_path / "graph-ids.sqlite3")
        try:
            reused = {str(uid) for uid in old_uids if ids.immutable_id(int(uid))}
        finally:
            ids.close()
        self.assertTrue(reused)  # the journaled UIDs now name other messages
        code, out, err = self.cli("undo", "--run", run, "--yes", "--json")
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads(out)["restored"], 5)
        for message_id in news:
            self.assertEqual(self.where(message_id), "folder-inbox")
        self.assertEqual(len(self.fake.messages), 12)  # 9 seeded + 3 new, no duplicates

    def add_sender(self, name: str, count: int, days: float) -> list[str]:
        return [self.fake.add_message(headers=[
            ("From", f"{name.title()} <news@{name}.example>"), ("To", "tester@outlook.com"),
            ("Subject", f"{name.title()} digest {index}"),
            ("Message-ID", f"<{name}-{index}@{name}.example>"),
            ("List-Unsubscribe", f"<https://{name}.example/u>"),
        ], received=iso(days + index)) for index in range(count)]

    def test_recreated_id_map_refuses_old_plan(self):
        alpha = self.add_sender("alpha", 3, 40)
        plan = self.scan_and_plan()
        self.assertTrue([g for g in plan["groups"] if g["domain"] == "alpha.example"])
        (self.state_path / "graph-ids.sqlite3").unlink()
        beta = self.add_sender("beta", 3, 35)
        code, out, err = self.cli("scan")
        self.assertEqual(code, 0, err)
        self.assertIn("UIDVALIDITY changed", err)
        code, out, err = self.apply()
        self.assertNotEqual(code, 0, out)
        self.assertIn("UIDVALIDITY changed", out + err)
        for message_id in alpha + beta:
            self.assertEqual(self.where(message_id), "folder-inbox")

    def test_recreated_id_map_resets_stale_cache(self):
        self.add_sender("alpha", 5, 200)
        code, out, err = self.cli("scan")
        self.assertEqual(code, 0, err)
        (self.state_path / "graph-ids.sqlite3").unlink()
        self.add_sender("beta", 2, 35)  # takes UIDs 1-2; alpha's rows 3-5 sit outside the window
        code, out, err = self.cli("scan", "--days", "60")
        self.assertEqual(code, 0, err)
        import store
        cache = store.Store(self.state_path / "cache.sqlite3")
        try:
            senders = {row[0] for row in cache.connection.execute(
                "SELECT from_addr FROM messages")}
        finally:
            cache.close()
        self.assertEqual(senders, {"news@beta.example"})

    def test_token_expiring_mid_scan_is_refreshed(self):
        self.seed()
        self.fake.expire_token("t", after=1)  # /me works, then the token expires
        with patch("oauth_ms.access_token", side_effect=["t", "t2"]) as access:
            code, out, err = self.cli("scan")
        self.assertEqual(code, 0, err)
        self.assertEqual(access.call_count, 2)
        for call in access.call_args_list:
            self.assertEqual(call.kwargs["transport"], "graph")
            self.assertEqual(call.kwargs["email"], "tester@outlook.com")
        self.assertNotIn("connect outlook", out + err)

    def test_undo_ignores_conflicting_id_map(self):
        news, _plan, code, out, err = self.moved_round()
        self.assertEqual(code, 0, err)
        run = json.loads(out)["run"]
        uid = next(iter(self.journal_moves(run)[0]["graph_ids"]))
        (self.state_path / "graph-ids.sqlite3").unlink()
        ids = IdMap(self.state_path / "graph-ids.sqlite3")
        try:
            ids.adopt(int(uid), "AAMk-another-message=")
        finally:
            ids.close()
        code, out, err = self.cli("undo", "--run", run, "--yes", "--json")
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads(out)["restored"], 5)
        for message_id in news:
            self.assertEqual(self.where(message_id), "folder-inbox")

    def test_undo_refuses_wrong_message_id(self):
        news, _plan, code, out, err = self.moved_round()
        self.assertEqual(code, 0, err)
        run = json.loads(out)["run"]
        self.fake.messages[news[3]]["internetMessageId"] = "<someone-else@other.example>"
        code, out, err = self.cli("undo", "--run", run, "--yes", "--json")
        self.assertEqual(code, 1, err)
        result = json.loads(out)
        self.assertEqual(result["restored"], 4)
        self.assertEqual(result["failed"], 1)
        self.assertEqual(self.where(news[3]), self.folder_id("Newsletters"))
        for message_id in (news[1], news[2], news[4], news[5]):
            self.assertEqual(self.where(message_id), "folder-inbox")

    def test_partial_move_journal_incomplete(self):
        news = self.seed()
        self.scan_and_plan()
        self.fake.fail_move_ids = {news[2]}
        code, out, err = self.apply("--limit", "5")
        self.assertEqual(code, 1, err)
        run = json.loads(out)["run"]
        entries = self.journal_moves(run)
        self.assertEqual(len(entries), 1)
        self.assertTrue(entries[0]["incomplete"])
        self.assertEqual(len(entries[0]["graph_ids"]), 5)
        self.assertEqual(sorted(entries[0]["graph_ids"].values()), sorted(news[1:]))
        self.assertEqual(self.where(news[2]), "folder-inbox")

        self.fake.fail_move_ids = set()
        code, out, err = self.cli("undo", "--run", run, "--yes", "--json")
        result = json.loads(out)
        self.assertEqual(result["restored"], 4, err)
        for message_id in news:
            self.assertEqual(self.where(message_id), "folder-inbox")
        self.assertEqual(len(self.fake.messages), 9)  # no duplicates

    def test_interrupt_between_move_batches_is_journaled(self):
        news = self.seed()
        self.scan_and_plan()
        real_batch = graph.GraphClient._batch
        moves = []

        def batch(client, requests):
            if requests[0][1].endswith("/move"):
                moves.append(len(requests))
                if len(moves) == 2:  # the first chunk of 4 has moved
                    raise KeyboardInterrupt
            return real_batch(client, requests)

        with patch.object(graph.GraphClient, "_batch", batch):
            code, out, err = self.apply("--limit", "5")
        self.assertEqual(code, 130, err)
        lines = (self.state_path / "journal.jsonl").read_text(encoding="utf-8").splitlines()
        entries = [json.loads(line) for line in lines if line.strip()]
        moved = [entry for entry in entries if entry["op"] == "move"]
        self.assertEqual(len(moved), 1)
        self.assertTrue(moved[0]["incomplete"])
        self.assertEqual(moved[0]["mapping"], {})
        self.assertEqual(sorted(moved[0]["graph_ids"].values()), sorted(news[1:]))
        folder = self.folder_id("Newsletters")
        self.assertEqual(sum(self.where(m) == folder for m in news), 4)

        code, out, err = self.cli("undo", "--run", moved[0]["run"], "--yes", "--json")
        self.assertEqual(json.loads(out)["restored"], 4, err)
        for message_id in news:
            self.assertEqual(self.where(message_id), "folder-inbox")
        self.assertEqual(len(self.fake.messages), 9)

    def test_graph_config_never_uses_imap(self):
        self.seed()
        self.scan_and_plan()
        code, out, err = self.apply()
        self.assertEqual(code, 0, err)
        for args in (("undo", "--run", json.loads(out)["run"], "--yes"), ("doctor",),
                     ("folders",)):
            code, _out, err = self.cli(*args)
            self.assertEqual(code, 0, err)
        self.assertEqual(imap.MailClient.__init__.call_count, 0)

    def test_spam_goes_to_well_known_junk(self):
        spam = self.fake.add_message(headers=[
            ("From", "winner@prize.example"), ("To", "tester@outlook.com"),
            ("Subject", "You are a winner of a lottery prize"),
            ("Message-ID", "<spam-1@prize.example>"),
            ("Authentication-Results", "mx.example; spf=fail; dkim=fail; dmarc=fail"),
        ], received=iso(40))
        self.scan_and_plan()
        code, out, err = self.apply()
        self.assertEqual(code, 0, err)
        self.assertEqual(self.where(spam), "folder-junkemail")
        self.assertEqual(self.fake.folders["folder-junkemail"]["displayName"],
                         "Correo no deseado")

    def test_archive_mode_uses_well_known_archive(self):
        news = self.seed()
        self.scan_and_plan("--mode", "archive")
        code, out, err = self.apply()
        self.assertEqual(code, 0, err)
        for message_id in news:
            self.assertEqual(self.where(message_id), "folder-archive")
        self.assertEqual(self.where(self.bank), "folder-inbox")

    def test_archive_missing_refuses(self):
        news = self.seed()
        del self.fake.folders["folder-archive"]
        self.fake.add_folder("Archive")  # a display name is never a match
        self.scan_and_plan("--mode", "archive")
        code, out, err = self.apply()
        self.assertEqual(code, 2)
        self.assertIn("no Archive folder", err)
        for message_id in news:
            self.assertEqual(self.where(message_id), "folder-inbox")

    def test_validate_graph_shows_transport_not_imap(self):
        code, out, err = self.cli("validate")
        self.assertEqual(code, 0, err)
        self.assertRegex(out, r"Transport \.+ graph")
        self.assertNotIn("IMAP", out)
        self.assertNotIn("imap.invalid", out)
        code, out, err = self.cli("validate", "--json")
        self.assertEqual(code, 0, err)
        payload = json.loads(out)
        self.assertEqual(payload["transport"], "graph")
        self.assertTrue(payload["ok"])
        self.assertIn("account", payload)

    def _connect_fails(self, error: str, *extra: str):
        device = oauth_ms.DeviceCode(
            "device-code", "ABCD-EFGH", "https://microsoft.com/devicelogin", 900, 5, "")
        with patch("oauth_ms.start_device_flow", return_value=device),                 patch("oauth_ms.poll_for_token", side_effect=oauth_ms.OAuthError(error)):
            return self.cli("connect", "outlook", *extra)

    def test_connect_declined_or_admin_approval_prints_the_it_hint(self):
        for error in ("Microsoft sign-in was declined.",
                      "Microsoft sign-in failed (invalid_grant, HTTP 400): AADSTS65001: The user "
                      "or administrator has not consented to use the application."):
            code, out, err = self._connect_fails(error)
            self.assertEqual(code, 2, err)
            self.assertIn(error, err)
            self.assertIn("Your organization has not approved CleanYourMail. Forward this to "
                          "your IT team: approve the app with ID `client-123`", err)
        code, out, err = self._connect_fails("The Microsoft sign-in code expired.")
        self.assertEqual(code, 2)
        self.assertNotIn("IT team", err)

    def test_doctor_shows_the_sign_in_hint_only_without_a_stored_sign_in(self):
        code, out, err = self.cli("doctor")
        self.assertIn("Outlook needs Microsoft sign-in", out + err)
        oauth_ms.save_token("client-123", oauth_ms.Token("a", "r", 3600, scope="openid"),
                            email="tester@outlook.com", transport="graph")
        code, out, err = self.cli("doctor")
        self.assertNotIn("Outlook needs Microsoft sign-in", out + err)

    def test_doctor_graph(self):
        oauth_ms.save_token("client-123", oauth_ms.Token(
            "a", "r", 3600, scope="openid offline_access https://graph.microsoft.com/Mail.ReadWrite"),
            email="tester@outlook.com", transport="graph")
        code, out, err = self.cli("doctor")
        self.assertEqual(code, 0, err)
        self.assertRegex(out, r"Transport \.+ graph")
        self.assertNotIn("Outlook needs Microsoft sign-in", out)  # a sign-in is stored
        self.assertIn("Inbox=INBOX", out)
        self.assertIn("Junk=Correo no deseado", out)
        self.assertIn("Archive=Archivo", out)
        self.assertIn("Your Microsoft sign-in works. Headers only: CleanYourMail cannot read "
                      "message bodies.", out)
        self.assertIn("mail.readwrite", out)
        self.assertIn("Mail.Send is not granted", out)

        code, out, err = self.cli("doctor", "--json")
        self.assertEqual(code, 0, err)
        payload = json.loads(out)
        self.assertEqual(payload["transport"], "graph")
        for key in ("ok", "config", "cache", "server"):
            self.assertIn(key, payload)
        for key in ("capabilities", "special", "inbox"):
            self.assertIn(key, payload["server"])
        self.assertTrue(payload["ok"])
        self.assertFalse(payload["mail_send"])

        self.fake.deny_all_status = 401
        code, out, err = self.cli("doctor")
        self.assertEqual(code, 2)
        self.assertIn("connect outlook", err)

        message = ("Your organization has not approved CleanYourMail. Forward this to your IT "
                   "team: approve the app with ID `client-123` and the delegated permissions "
                   "Mail.ReadWrite (and Mail.Send) — Entra admin center → Enterprise "
                   "applications.")
        self.fake.deny_all_status = 403
        code, out, err = self.cli("doctor")
        self.assertEqual(code, 2)
        self.assertIn(message, err)
        with patch.dict(fakegraph.ERROR_CODES, {403: "Authorization_RequestDenied"}):
            code, out, err = self.cli("doctor", "--json")
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(out)["error"], message)

    def test_folders_create(self):
        code, out, err = self.cli("folders", "--create", "--json")
        self.assertEqual(code, 0, err)
        payload = json.loads(out)
        self.assertIn("CleanYourMail/Newsletters", payload["created"])
        self.folder_id("Newsletters")

    def test_rules_sieve_refused_on_graph(self):
        self.seed()
        self.scan_and_plan()
        code, out, err = self.cli("rules", "--format", "sieve", "--plan",
                                  str(self.temp / "plan.json"))
        self.assertEqual(code, 2)
        self.assertIn("Outlook does not use Sieve. Use the Outlook rules guide", err)
        code, out, err = self.cli("rules", "--format", "gmail", "--plan",
                                  str(self.temp / "plan.json"))
        self.assertEqual(code, 0, err)

    def test_journal_records_sender_per_message(self):
        self.seed()
        self.scan_and_plan()
        code, out, err = self.apply()
        self.assertEqual(code, 0, err)
        moves = self.journal_moves(json.loads(out)["run"])
        self.assertTrue(moves)
        for entry in moves:
            self.assertTrue(entry["graph_ids"])
            self.assertEqual(entry["dest_kind"], "folder")
            self.assertEqual({item["from"] for item in entry["messages"]},
                             {"news@letters.example"})

    def test_rules_from_journal_graph_formats(self):
        self.seed()
        self.scan_and_plan()
        code, out, err = self.apply()
        self.assertEqual(code, 0, err)
        code, out, err = self.cli("rules", "--from-journal", "--format", "sieve")
        self.assertEqual(code, 2)
        self.assertIn("Outlook does not use Sieve. Use the Outlook rules guide", err)
        code, out, err = self.cli("rules", "--from-journal", "--format", "gmail")
        self.assertEqual(code, 0, err)
        self.assertIn("news@letters.example", out)

    def test_rules_from_journal_localized_junk_graph(self):
        self.seed()
        self.scan_and_plan()
        code, out, err = self.apply()
        self.assertEqual(code, 0, err)
        entry = {"run": "junkrun", "ts": "2026-01-01T00:00:00Z", "account": "tester@outlook.com",
                 "op": "move", "src": "INBOX", "dst": "Courrier indésirable",
                 "dest_kind": "junk", "uids": [1], "mapping": {},
                 "messages": [{"uid": 1, "message_id": "j", "from": "spam@bad.example"}]}
        with open(self.state_path / "journal.jsonl", "a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry) + "\n")
        code, out, err = self.cli("rules", "--from-journal", "--format", "gmail")
        self.assertEqual(code, 0, err)
        self.assertIn("news@letters.example", out)
        self.assertNotIn("bad.example", out)

    def test_scan_marks_not_gmail(self):
        self.seed()
        self.scan_and_plan()
        import store
        cache = store.Store(self.state_path / "cache.sqlite3")
        try:
            self.assertEqual(cache.get_meta("gmail"), "0")
        finally:
            cache.close()


if __name__ == "__main__":
    unittest.main()
