"""`status`, `init --user-config` and the stable error codes. Offline: fake IMAP only."""
from __future__ import annotations

import datetime as dt
import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch

from helpers import ROOT, TempDir, imap_date, raw_message, run_cli
from fakeimap import FakeIMAPServer, FakeIMAPState
import errors
import graph
import imap
import oauth_ms
import status
from test_cli import config_text
from test_graph_cli import config_text as graph_config_text

NOW = dt.datetime.now(dt.timezone.utc)
OLD = NOW - dt.timedelta(days=100)
TROUBLESHOOTING = ROOT / "skills" / "cleanyourmail" / "references" / "troubleshooting.md"


def _refuse(*args, **kwargs):
    raise AssertionError("status tried to connect")


class StatusImapTest(unittest.TestCase):
    def setUp(self):
        self.state = FakeIMAPState()
        self.server = FakeIMAPServer(self.state).start()
        for index in range(3):
            self.state.add_message("INBOX", raw_message(
                f"news{index}@letters.example", f"Weekly {index}", OLD, {
                    "List-Unsubscribe": "<https://letters.example/u>",
                    "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
                }, message_id=f"news-{index}"), imap_date(OLD))
        self._temp = TempDir()
        self.temp = self._temp.__enter__()
        self.config = self.temp / "cleanyourmail.toml"
        self.config.write_text(config_text(self.server.port, str(self.temp / "state")),
                               encoding="utf-8")
        self._env = patch.dict(os.environ, {
            "CYM_PASSWORD": "secret",
            "CYM_OAUTH_STORE": str(self.temp / "oauth.json"),
            "CYM_STATE_DIR": str(self.temp / "default-state"),
        })
        self._env.start()
        os.environ.pop("CYM_CONFIG", None)

    def tearDown(self):
        self._env.stop()
        self.server.stop()
        self._temp.__exit__(None, None, None)

    def cli(self, *args):
        return run_cli(*args, "--config", str(self.config))

    def status(self) -> dict:
        code, out, err = self.cli("status", "--json")
        self.assertEqual(code, 0, err)
        return json.loads(out)

    def scan_and_plan(self):
        code, _out, err = self.cli("scan")
        self.assertEqual(code, 0, err)
        code, _out, err = self.cli("plan")
        self.assertEqual(code, 0, err)

    def test_status_without_config_says_init(self):
        here = os.getcwd()
        empty = self.temp / "empty"
        empty.mkdir()
        os.chdir(empty)
        try:
            with patch("config.user_config_path", return_value=self.temp / "none.toml"):
                code, out, err = run_cli("status", "--json")
        finally:
            os.chdir(here)
        self.assertEqual(code, 0, err)
        payload = json.loads(out)
        self.assertIsNone(payload["config"])
        self.assertEqual(payload["next_step"], "init")
        self.assertTrue(payload["next_hint"])
        for key in ("config", "transport", "account", "secret", "last_scan", "messages_cached",
                    "plan", "last_run", "undo_available", "next_step", "next_hint"):
            self.assertIn(key, payload)

    def test_status_after_init_says_save_secret(self):
        path = self.temp / "new.toml"
        code, _out, err = run_cli("init", "--path", str(path), "--email", "me@example.com",
                                  "--host", "imap.example.com")
        self.assertEqual(code, 0, err)
        os.environ.pop("CYM_PASSWORD")
        code, out, err = run_cli("status", "--json", "--config", str(path))
        self.assertEqual(code, 0, err)
        payload = json.loads(out)
        self.assertEqual(payload["config"], str(path))
        self.assertEqual(payload["transport"], "imap")
        self.assertEqual(payload["account"], "me@example.com")
        self.assertEqual(payload["secret"], "missing")
        self.assertEqual(payload["next_step"], "save_secret")
        os.environ["CYM_PASSWORD"] = "secret"
        code, out, err = run_cli("status", "--json", "--config", str(path))
        self.assertEqual(json.loads(out)["secret"], "ok")
        self.assertEqual(json.loads(out)["next_step"], "doctor")

    def test_status_after_doctor_says_scan(self):
        code, _out, err = self.cli("doctor")
        self.assertEqual(code, 0, err)
        self.assertEqual(self.status()["next_step"], "scan")

    def test_status_after_scan_says_plan(self):
        code, _out, err = self.cli("scan")
        self.assertEqual(code, 0, err)
        payload = self.status()
        self.assertEqual(payload["messages_cached"], 3)
        self.assertTrue(payload["last_scan"])
        self.assertIsNone(payload["plan"])
        self.assertEqual(payload["next_step"], "plan")

    def test_status_plan_not_applied_says_review_plan(self):
        self.scan_and_plan()
        payload = self.status()
        plan = payload["plan"]
        self.assertTrue(plan["path"].endswith("plan.json"))
        self.assertTrue(plan["created"])
        self.assertEqual(plan["moves"], 3)
        self.assertEqual(plan["unsubscribes"], 1)
        self.assertEqual(plan["actions"], 4)  # one move per sender and one unsubscribe
        self.assertIsNone(payload["last_run"])
        self.assertFalse(payload["undo_available"])
        self.assertEqual(payload["next_step"], "review_plan")

    def test_status_after_small_apply_says_verify_folder(self):
        self.scan_and_plan()
        code, _out, err = self.cli("apply", "--yes", "--action", "move", "--limit", "1")
        self.assertEqual(code, 0, err)
        payload = self.status()
        self.assertEqual(payload["last_run"]["moved"], 1)  # cut between senders
        self.assertFalse(payload["last_run"]["undone"])
        self.assertTrue(payload["undo_available"])
        self.assertEqual(payload["next_step"], "verify_folder")

    def test_status_after_undo_reports_undone(self):
        self.scan_and_plan()
        code, _out, err = self.cli("apply", "--yes", "--action", "move")
        self.assertEqual(code, 0, err)
        run = self.status()["last_run"]["run"]
        code, _out, err = self.cli("undo", "--yes")
        self.assertEqual(code, 0, err)
        payload = self.status()
        self.assertEqual(payload["last_run"]["run"], run)
        self.assertTrue(payload["last_run"]["undone"])
        self.assertFalse(payload["undo_available"])
        self.assertEqual(payload["next_step"], "scan")

    def test_status_never_connects(self):
        self.scan_and_plan()
        code, _out, err = self.cli("apply", "--yes", "--action", "move")
        self.assertEqual(code, 0, err)
        with patch.object(imap.MailClient, "__init__", side_effect=_refuse), \
                patch.object(graph.GraphClient, "__init__", side_effect=_refuse), \
                patch("mail.resolve_secret", side_effect=_refuse), \
                patch("oauth_ms.access_token", side_effect=_refuse):
            code, out, err = self.cli("status")
            self.assertEqual(code, 0, err)
            self.assertIn("Next", out)
            self.assertEqual(self.status()["next_step"], "verify_folder")

    def apply_all_and_rescan(self):
        self.scan_and_plan()
        code, _out, err = self.cli("apply", "--yes", "--action", "move")
        self.assertEqual(code, 0, err)
        # Timestamps are to the second: make the verifying scan clearly later than the run.
        later = dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=5)
        with patch("store.utcnow", return_value=later):
            code, _out, err = self.cli("scan")
        self.assertEqual(code, 0, err)

    def test_unsubscribe_skip_moves_status_on(self):
        self.apply_all_and_rescan()
        self.assertEqual(self.status()["next_step"], "unsubscribe")
        code, out, err = self.cli("unsubscribe", "--skip", "--json")
        self.assertEqual(code, 0, err)
        self.assertTrue(json.loads(out)["skipped"])
        self.assertEqual(self.status()["next_step"], "rules")
        code, _out, err = self.cli("rules", "--out", str(self.temp))
        self.assertEqual(code, 0, err)
        self.assertEqual(self.status()["next_step"], "close_out")

    def _daily_sender_first(self):
        """An unsubscribe-only sender (5 recent mails) that outranks the movable one."""
        recent = NOW - dt.timedelta(days=1)
        for index in range(5):
            self.state.add_message("INBOX", raw_message(
                "daily@daily.example", f"Today {index}", recent, {
                    "List-Unsubscribe": "<https://daily.example/u>",
                    "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
                }, message_id=f"daily-{index}"), imap_date(recent))
        self.assertEqual(self.cli("scan")[0], 0)

    def _plan_one(self) -> dict:
        code, out, err = self.cli("plan", "--senders", "1", "--json")
        self.assertEqual(code, 0, err)
        return json.loads(out)["plan"]

    def test_unsent_unsubscribe_is_not_offered_again(self):
        # Re-review ruling: a target the send refused (skipped), that failed, or that was
        # given to the person as a manual link is not re-offered either, so `unsubscribe --yes` that sends nothing cannot loop.
        from store import Store
        from unsub import UnsubResult

        for outcome in ("refused", "failed", "manual"):
            with self.subTest(outcome=outcome):
                self.tearDown()
                self.setUp()
                self._daily_sender_first()
                first = self._plan_one()
                self.assertEqual([(a["type"], a["domain"]) for a in first["actions"]],
                                 [("unsubscribe", "daily.example")])
                result = UnsubResult("failed" if outcome == "failed" else "manual", "one-click",
                                     "https://daily.example/u", code=500)
                if outcome == "refused":
                    cache = Store(Path(__import__("config").load_config(str(self.config))
                                       .state_path()) / "cache.sqlite3")
                    try:  # a scan once saw this exact sender's header in spam
                        cache.remember_unsubscribe_source(
                            "daily@daily.example", "<https://daily.example/u>", "spam", False)
                        cache.connection.commit()
                    finally:
                        cache.close()
                with patch("mail.perform", return_value=result) as perform:
                    code, out, err = self.cli("unsubscribe", "--yes")
                self.assertEqual(code == 0, outcome != "failed", err + out)
                self.assertEqual(perform.called, outcome != "refused")
                self.assertEqual(self.status()["next_step"], "next_batch")
                second = self._plan_one()
                self.assertNotIn("daily.example", [a.get("domain") for a in second["actions"]])
                self.assertTrue(any(a["type"] == "move" for a in second["actions"]))
                self.assertEqual(self.status()["next_step"], "review_plan")

    def test_group_resends_a_config_refusal_before_the_next_plan_only(self):
        # The sentence in references/unsubscribe.md: after a settings change, `unsubscribe
        # --yes --group <key>` sends a refused sender from the same plan, with every
        # send-time check; a new plan no longer holds it, so nothing is sent from that one.
        from store import Store
        from unsub import UnsubResult

        self._daily_sender_first()
        first = self._plan_one()
        key = first["actions"][0]["group"]
        text = self.config.read_text(encoding="utf-8")
        self.config.write_text(text.replace("one_click = true", "one_click = false"),
                               encoding="utf-8")
        sent = UnsubResult("sent", "one-click", "https://daily.example/u", code=200)
        with patch("mail.perform", return_value=sent) as perform:
            code, out, err = self.cli("unsubscribe", "--yes")
        self.assertEqual(code, 0, err + out)
        self.assertFalse(perform.called)
        self.assertIn("one-click unsubscribe is disabled by config", out)
        self.config.write_text(text, encoding="utf-8")
        cache = Store(Path(__import__("config").load_config(str(self.config)).state_path())
                      / "cache.sqlite3")
        try:  # send-time checks still run under --group: a taint refuses it
            cache.remember_unsubscribe_source(
                "daily@daily.example", "<https://daily.example/u>", "spam", False)
            cache.connection.commit()
            with patch("mail.perform", return_value=sent) as perform:
                code, out, err = self.cli("unsubscribe", "--yes", "--group", key)
            self.assertFalse(perform.called)
            cache.connection.execute("DELETE FROM unsub_sources WHERE category = 'spam'")
            cache.connection.commit()
        finally:
            cache.close()
        with patch("mail.perform", return_value=sent) as perform:
            code, out, err = self.cli("unsubscribe", "--yes", "--group", key)
        self.assertEqual(code, 0, err + out)
        self.assertEqual(perform.call_count, 1)
        second = self._plan_one()
        self.assertNotIn(key, [a.get("group") for a in second["actions"]])

    def test_declined_unsubscribe_is_not_offered_again(self):
        # Controller ruling on the I1 loop: a declined sender's unsubscribe is not re-offered,
        # so the next batch moves on instead of repeating the same unsubscribe-only plan.
        self._daily_sender_first()
        plan = self._plan_one
        first = plan()
        self.assertEqual([(a["type"], a["domain"]) for a in first["actions"]],
                         [("unsubscribe", "daily.example")])
        self.assertEqual(self.status()["next_step"], "unsubscribe")
        code, out, err = self.cli("unsubscribe", "--skip")
        self.assertEqual(code, 0, err)
        self.assertEqual(self.status()["next_step"], "next_batch")
        second = plan()
        self.assertNotIn("daily.example", [a.get("domain") for a in second["actions"]])
        self.assertTrue(any(a["type"] == "move" for a in second["actions"]))
        self.assertEqual(self.status()["next_step"], "review_plan")
        code, out, err = self.cli("unsubs", "--json", "--check")
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads(out)["attempts"], [])  # declines do not crowd out requests
        code, out, err = self.cli("unsubs", "--json", "--check", "--all")
        self.assertEqual(code, 0, err)
        rows = json.loads(out)["attempts"]
        self.assertEqual([(r["domain"], r["status"]) for r in rows],
                         [("daily.example", "declined")])
        self.assertNotIn("verdict", rows[0])  # a decline is not a sent request

    def test_unsubscribe_skip_with_yes_is_a_usage_error(self):
        self.scan_and_plan()
        with self.assertRaises(SystemExit) as raised:
            self.cli("unsubscribe", "--skip", "--yes")
        self.assertEqual(raised.exception.code, 2)

    def test_unsubscribe_yes_marks_the_plan_decided(self):
        from store import Store
        from unsub import UnsubResult

        self.apply_all_and_rescan()
        sent = UnsubResult("sent", "one-click", "https://letters.example/u", code=200)
        with patch("mail.perform", return_value=sent):
            code, _out, err = self.cli("unsubscribe", "--yes")
        self.assertEqual(code, 0, err)
        payload = self.status()
        cache = Store(Path(__import__("config").load_config(str(self.config)).state_path())
                      / "cache.sqlite3")
        try:
            marks = json.loads(cache.get_meta(status.MILESTONES_KEY))
        finally:
            cache.close()
        self.assertEqual(marks["unsubscribe"], payload["plan"]["created"])
        self.assertEqual(payload["next_step"], "rules")

    def test_status_text_output(self):
        code, out, err = self.cli("status")
        self.assertEqual(code, 0, err)
        self.assertIn("me@example.com", out)
        self.assertIn("doctor", out)

    def test_init_user_config_is_found_from_another_cwd(self):
        home = self.temp / "home"
        elsewhere = self.temp / "elsewhere"
        elsewhere.mkdir()
        env = {"APPDATA": str(home / "AppData" / "Roaming"),
               "XDG_CONFIG_HOME": str(home / ".config"), "HOME": str(home),
               "USERPROFILE": str(home)}
        here = os.getcwd()
        with patch.dict(os.environ, env):
            expected = __import__("config").user_config_path()
            self.assertTrue(str(expected).startswith(str(home)))
            code, out, err = run_cli("init", "--user-config", "--email", "me@example.com",
                                     "--host", "imap.example.com", "--json")
            self.assertEqual(code, 0, err)
            self.assertEqual(Path(json.loads(out)["path"]), expected)
            self.assertTrue(expected.exists())
            os.chdir(elsewhere)
            try:
                code, out, err = run_cli("validate", "--json")
                self.assertEqual(code, 0, err)
                self.assertEqual(Path(json.loads(out)["config"]), expected)
                code, out, err = run_cli("status", "--json")
                self.assertEqual(Path(json.loads(out)["config"]), expected)
            finally:
                os.chdir(here)
            code, out, err = run_cli("init", "--user-config", "--path",
                                     str(self.temp / "x.toml"))
            self.assertEqual(code, 2)

    def test_error_json_has_code(self):
        os.environ["CYM_PASSWORD"] = "wrong"
        code, out, err = self.cli("scan", "--json")
        self.assertEqual(code, 2)
        payload = json.loads(out)
        self.assertEqual(payload["code"], "auth_failed")
        self.assertIn("authentication failed", payload["error"])
        code, out, err = self.cli("scan")
        self.assertEqual(code, 2)
        self.assertIn("Error [auth_failed]: IMAP authentication failed", err)

        os.environ["CYM_PASSWORD"] = "secret"
        self.scan_and_plan()
        self.state.box("INBOX").uidvalidity += 7
        code, out, err = self.cli("apply", "--yes", "--action", "move", "--json")
        self.assertEqual(code, 2)
        payload = json.loads(out)
        self.assertEqual(payload["code"], "uidvalidity_changed")
        self.assertIn("UIDVALIDITY changed", payload["error"])
        self.assertIn("Error [uidvalidity_changed]", err)

    def test_error_codes_for_config_and_plan(self):
        code, out, err = run_cli("validate", "--json", "--config", str(self.temp / "nope.toml"))
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(out)["code"], "config_missing")
        self.config.write_text("[account]\nemail = \"bad\"\n", encoding="utf-8")
        code, out, err = self.cli("validate", "--json")
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(out)["code"], "config_invalid")
        self.assertIn("Error [config_invalid]: ", err)

    def test_error_code_for_missing_secret_and_plan(self):
        os.environ.pop("CYM_PASSWORD")
        code, out, err = self.cli("scan", "--json")
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(out)["code"], "secret_missing")
        os.environ["CYM_PASSWORD"] = "secret"
        bad = self.temp / "bad-plan.json"
        bad.write_text("{}", encoding="utf-8")
        code, out, err = self.cli("apply", str(bad), "--yes", "--json")
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(out)["code"], "plan_invalid")

    def test_every_code_is_documented(self):
        text = TROUBLESHOOTING.read_text(encoding="utf-8")
        for code in errors.CODES:
            with self.subTest(code=code):
                self.assertIn(f"## `{code}`", text)


class StatusGraphTest(unittest.TestCase):
    def setUp(self):
        self._temp = TempDir()
        self.temp = self._temp.__enter__()
        self.config = self.temp / "cleanyourmail.toml"
        self.config.write_text(graph_config_text(str(self.temp / "state")), encoding="utf-8")
        self._patches = [
            patch.dict(os.environ, {"CYM_OAUTH_STORE": str(self.temp / "oauth.json")}),
            patch.object(imap.MailClient, "__init__", side_effect=_refuse),
            patch.object(graph.GraphClient, "__init__", side_effect=_refuse),
            patch("oauth_ms.access_token", side_effect=_refuse),
        ]
        for item in self._patches:
            item.start()

    def tearDown(self):
        for item in reversed(self._patches):
            item.stop()
        self._temp.__exit__(None, None, None)

    def status(self) -> dict:
        code, out, err = run_cli("status", "--json", "--config", str(self.config))
        self.assertEqual(code, 0, err)
        return json.loads(out)

    def test_status_graph_without_token_says_connect(self):
        payload = self.status()
        self.assertEqual(payload["transport"], "graph")
        self.assertEqual(payload["account"], "tester@outlook.com")
        self.assertEqual(payload["secret"], "missing")
        self.assertEqual(payload["next_step"], "connect")
        self.assertIn("connect outlook", payload["next_hint"])

    def test_status_pending_device_code(self):
        device = oauth_ms.DeviceCode(
            "device-code", "ABCD-EFGH", "https://microsoft.com/devicelogin", 900, 5, "")
        oauth_ms.save_device(device, "client-123", email="tester@outlook.com",
                             transport="graph")
        payload = self.status()
        self.assertEqual(payload["secret"], "device_pending")
        self.assertEqual(payload["next_step"], "connect")
        self.assertIn("--wait", payload["next_hint"])
        # A pending sign-in for the IMAP transport is not this config's.
        oauth_ms.save_device(device, "client-123", email="tester@outlook.com")
        self.assertEqual(self.status()["secret"], "missing")

    def test_connect_json_is_json_lines_on_consent_block(self):
        device = oauth_ms.DeviceCode(
            "device-code", "ABCD-EFGH", "https://microsoft.com/devicelogin", 900, 5, "")
        refused = oauth_ms.OAuthError("Microsoft sign-in failed (invalid_grant): AADSTS65001 "
                                      "admin approval required")
        with patch("oauth_ms.start_device_flow", return_value=device), \
                patch("oauth_ms.poll_for_token", side_effect=refused):
            code, out, err = run_cli("connect", "outlook", "--json", "--config",
                                     str(self.config))
        self.assertEqual(code, 2)
        lines = out.splitlines()
        self.assertEqual(len(lines), 2, out)
        objects = [json.loads(line) for line in lines]
        self.assertEqual(objects[0]["user_code"], "ABCD-EFGH")
        self.assertEqual(objects[1]["code"], "consent_blocked")
        self.assertIn("Error [consent_blocked]", err)

    def test_status_bad_device_expiry_is_missing(self):
        oauth_ms.save_store({"version": 1, "device_code": "d", "client_id": "client-123",
                             "transport": "graph", "expires_at": "soon"},
                            oauth_ms.device_path())
        self.assertEqual(self.status()["secret"], "missing")

    def test_status_token_for_another_client_is_missing(self):
        oauth_ms.save_token("other-client", oauth_ms.Token("a", "r", 3600),
                            email="tester@outlook.com", transport="graph")
        self.assertEqual(self.status()["secret"], "missing")

    def test_status_graph_with_token_says_doctor(self):
        oauth_ms.save_token("client-123", oauth_ms.Token("a", "r", 3600),
                            email="tester@outlook.com", transport="graph")
        payload = self.status()
        self.assertEqual(payload["secret"], "ok")
        self.assertEqual(payload["next_step"], "doctor")
        # A token for another account does not count.
        oauth_ms.save_token("client-123", oauth_ms.Token("a", "r", 3600),
                            email="other@outlook.com", transport="graph")
        self.assertEqual(self.status()["secret"], "missing")


def _state(**overrides) -> dict:
    base = {
        "config": "c.toml", "transport": "imap", "account": "me@example.com",
        "secret": "ok", "oauth": False, "last_scan": "2026-11-01T10:00:00+00:00",
        "messages_cached": 10, "plan": None, "last_run": None, "undo_available": False,
        "doctor_ok": None, "rules_exported": None, "unsubscribe_decided": None,
        "undone_at": None,
        "progress": {"remaining_moves": 0, "deferred": 0, "unsubs_sent": False},
    }
    base.update(overrides)
    return base


PLAN = {"path": "p.json", "created": "2026-11-01T11:00:00+00:00", "actions": 3,
        "moves": 20, "unsubscribes": 1}
RUN = {"run": "r1", "when": "2026-11-01T12:00:00+00:00", "moved": 5, "undone": False}


class NextStepTest(unittest.TestCase):
    def step(self, **overrides) -> str:
        name, hint = status.next_step(_state(**overrides))
        self.assertIn(name, status.STEPS)
        self.assertTrue(hint)
        return name

    def test_setup_steps(self):
        self.assertEqual(self.step(config=None), "init")
        self.assertEqual(self.step(secret="missing"), "save_secret")
        self.assertEqual(self.step(secret="missing", oauth=True), "connect")
        self.assertEqual(self.step(secret="device_pending", oauth=True), "connect")
        self.assertEqual(self.step(last_scan=None), "doctor")
        self.assertEqual(self.step(last_scan=None, doctor_ok="2026-11-01T09:00:00+00:00"),
                         "scan")
        self.assertEqual(self.step(), "plan")

    def test_plan_and_batches(self):
        moving = {"remaining_moves": 20, "deferred": 0, "unsubs_sent": False}
        self.assertEqual(self.step(plan=PLAN, progress=moving), "review_plan")
        self.assertEqual(self.step(plan=PLAN, progress=moving, last_run=RUN), "verify_folder")
        rescanned = "2026-11-01T13:00:00+00:00"
        left = {"remaining_moves": 15, "deferred": 0, "unsubs_sent": False}
        self.assertEqual(self.step(plan=PLAN, progress=left, last_run=RUN,
                                   last_scan=rescanned), "unsubscribe")
        # The batch's unsubscribes come before the next batch; once decided, move on.
        self.assertEqual(self.step(plan=PLAN, progress=left, last_run=RUN, last_scan=rescanned,
                                   unsubscribe_decided=PLAN["created"]), "next_batch")
        self.assertEqual(self.step(plan=PLAN, progress=dict(left, unsubs_sent=True),
                                   last_run=RUN, last_scan=rescanned), "next_batch")
        # A decision for another plan does not count.
        self.assertEqual(self.step(plan=PLAN, progress=left, last_run=RUN, last_scan=rescanned,
                                   unsubscribe_decided="2026-10-01T11:00:00+00:00"),
                         "unsubscribe")
        deferred = {"remaining_moves": 0, "deferred": 4, "unsubs_sent": True}
        self.assertEqual(self.step(plan=PLAN, progress=deferred, last_run=RUN,
                                   last_scan=rescanned), "next_batch")
        # A run older than the plan belongs to an earlier plan.
        old_run = dict(RUN, when="2026-11-01T10:30:00+00:00")
        self.assertEqual(self.step(plan=PLAN, progress=moving, last_run=old_run),
                         "review_plan")

    def test_deferred_senders_come_before_rules(self):
        # Final review I1: a plan of unsubscribe-only groups moves nothing; once its unsubscribe
        # step is decided, the senders still waiting are the next batch, not rules.
        rescanned = "2026-11-01T13:00:00+00:00"
        unsub_only = dict(PLAN, moves=0, unsubscribes=1)
        waiting = {"remaining_moves": 0, "deferred": 3, "unsubs_sent": False}
        earlier_run = dict(RUN, when="2026-11-01T10:30:00+00:00")
        decided = {"plan": unsub_only, "progress": waiting, "last_run": earlier_run,
                   "last_scan": rescanned, "unsubscribe_decided": PLAN["created"]}
        self.assertEqual(self.step(**decided), "next_batch")
        self.assertEqual(self.step(**dict(decided, transport="graph")), "next_batch")
        # The plan's own unsubscribe step still comes first.
        self.assertEqual(self.step(**dict(decided, unsubscribe_decided=None)), "unsubscribe")
        # Nothing waiting: on to rules.
        self.assertEqual(self.step(**dict(decided, progress=dict(waiting, deferred=0))),
                         "rules")

    def test_after_moves(self):
        rescanned = "2026-11-01T13:00:00+00:00"
        done_moves = {"remaining_moves": 0, "deferred": 0, "unsubs_sent": False}
        self.assertEqual(self.step(plan=PLAN, progress=done_moves, last_run=RUN,
                                   last_scan=rescanned), "unsubscribe")
        sent = dict(done_moves, unsubs_sent=True)
        self.assertEqual(self.step(plan=PLAN, progress=sent, last_run=RUN,
                                   last_scan=rescanned), "rules")
        self.assertEqual(self.step(plan=PLAN, progress=done_moves, last_run=RUN,
                                   last_scan=rescanned, unsubscribe_decided=PLAN["created"]),
                         "rules")
        self.assertEqual(self.step(plan=PLAN, progress=sent, last_run=RUN,
                                   last_scan=rescanned,
                                   rules_exported="2026-11-01T14:00:00+00:00"), "close_out")
        self.assertEqual(self.step(plan=PLAN, progress=sent, last_run=RUN, transport="graph",
                                   last_scan=rescanned), "close_out")
        empty = dict(PLAN, actions=0, moves=0, unsubscribes=0)
        self.assertEqual(self.step(plan=empty, progress=done_moves), "done")

    def test_undone_run(self):
        undone = dict(RUN, undone=True)
        moving = {"remaining_moves": 20, "deferred": 0, "unsubs_sent": False}
        self.assertEqual(self.step(plan=PLAN, progress=moving, last_run=undone,
                                   undone_at="2026-11-01T12:30:00+00:00"), "scan")
        self.assertEqual(self.step(plan=PLAN, progress=moving, last_run=undone,
                                   undone_at="2026-11-01T12:30:00+00:00",
                                   last_scan="2026-11-01T12:40:00+00:00"), "plan")

    def test_hints_match_the_skill(self):
        self.assertEqual(status.HINTS["review_plan"],
                         "Review the plan, then move it: "
                         "python tools/mail.py apply --yes --action move")
        self.assertIn("python tools/mail.py rules --from-journal --format gmail|sieve "
                      "--out <file>", status.HINTS["rules"])
        for name, hint in status.HINTS.items():
            self.assertNotIn("--limit", hint, name)

    def test_steps_cover_the_skill_keys(self):
        self.assertEqual(status.STEPS, (
            "install_python", "init", "save_secret", "connect", "doctor", "scan", "plan",
            "review_plan", "apply_small", "verify_folder", "next_batch", "unsubscribe", "rules",
            "close_out", "done"))


class ErrorsTest(unittest.TestCase):
    def test_code_of(self):
        from config import ConfigError
        from util import LockedError

        self.assertEqual(errors.code_of(ValueError("x")), "unknown")
        self.assertEqual(errors.code_of(errors.coded(ConfigError("x"), "plan_invalid")),
                         "plan_invalid")
        self.assertEqual(errors.code_of(LockedError("x")), "locked")
        self.assertEqual(errors.code_of(graph.ThrottledError("x")), "throttled")
        self.assertEqual(errors.code_of(graph.GraphError("x", 401, "InvalidAuthenticationToken")),
                         "signin_needed")
        self.assertEqual(errors.code_of(graph.GraphError("x", 500, "Boom")), "unknown")
        self.assertEqual(errors.code_of(SystemExit(2)), "unknown")
        for code in ("config_missing", "config_invalid", "secret_missing", "auth_failed",
                     "imap_disabled", "signin_needed", "consent_blocked", "throttled",
                     "folder_missing", "uidvalidity_changed", "plan_other_account",
                     "plan_invalid", "locked", "unsafe_target", "unknown"):
            self.assertIn(code, errors.CODES)
        with self.assertRaises(ValueError):
            errors.coded(ValueError("x"), "not_a_code")


if __name__ == "__main__":
    unittest.main()
