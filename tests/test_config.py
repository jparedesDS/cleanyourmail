from __future__ import annotations

import os
import sys
import unittest
from unittest.mock import patch

from helpers import TempDir

from config import (ConfigError, default_state_dir, find_config, init_template,
                    load_config, provider_note, resolve_secret)


def write_config(temp, body: str):
    path = temp / "cleanyourmail.toml"
    path.write_text(body, encoding="utf-8")
    return path


MINIMAL = """
[account]
email = "me@example.com"
imap_host = "imap.example.com"
password_env = "CYM_PASSWORD"
"""


class ConfigTest(unittest.TestCase):
    def setUp(self):
        self._state_temp = TempDir()
        self.state_dir = self._state_temp.__enter__()
        self._old_state = os.environ.get("CYM_STATE_DIR")
        os.environ["CYM_STATE_DIR"] = str(self.state_dir)

    def tearDown(self):
        if self._old_state is None:
            os.environ.pop("CYM_STATE_DIR", None)
        else:
            os.environ["CYM_STATE_DIR"] = self._old_state
        self._state_temp.__exit__(None, None, None)

    def test_load_minimal(self):
        with TempDir() as temp:
            path = write_config(temp, MINIMAL)
            config = load_config(str(path))
            self.assertEqual(config.account.email, "me@example.com")
            self.assertEqual(config.account.imap_port, 993)
            self.assertEqual(config.folders.root, "CleanYourMail")
            self.assertEqual(config.taxonomy["newsletter"], "Newsletters")
            self.assertEqual(config.folder_for("newsletter"),
                             "CleanYourMail/Newsletters")
            self.assertEqual(config.folder_for("spam"), "Spam")
            self.assertIsNone(config.folder_for("personal"))
            self.assertIn("me@example.com", config.safe_summary()["account"]["email"])

    def test_plaintext_login_to_a_remote_host_warns(self):
        # A2-01: plaintext is meant for a local server (Proton Bridge) only.
        with TempDir() as temp:
            remote = MINIMAL + "imap_ssl = false\n"
            config = load_config(str(write_config(temp, remote)))
            self.assertTrue(any("plain text" in item for item in config.warnings),
                            config.warnings)
            smtp = MINIMAL + 'smtp_host = "smtp.example.com"\nsmtp_starttls = false\n'
            config = load_config(str(write_config(temp, smtp)))
            self.assertTrue(any("SMTP" in item and "plain text" in item
                                for item in config.warnings), config.warnings)
            local = MINIMAL.replace("imap.example.com", "127.0.0.1") + "imap_ssl = false\n"
            config = load_config(str(write_config(temp, local)))
            self.assertFalse([item for item in config.warnings if "plain text" in item])

    def test_secret_status_of_a_string_command(self):
        # A2-02: a string command is shown by words, not characters.
        with TempDir() as temp:
            text = MINIMAL.replace('password_env = "CYM_PASSWORD"',
                                   'password_command = "pass show mail/cym"')
            config = load_config(str(write_config(temp, text)))
            self.assertEqual(config.account.secret_status(), "command:pass show ...")

    def test_safe_summary_lists_every_age_and_spam_setting(self):
        # A2-03
        with TempDir() as temp:
            config = load_config(str(write_config(
                temp, MINIMAL + "\n[policy]\nmin_age_days_bulk = 5\nspam_min_confidence = 70\n")))
            policy = config.safe_summary()["policy"]
            self.assertEqual(policy["min_age_days_bulk"], 5)
            self.assertEqual(policy["spam_min_confidence"], 70)

    def test_spam_min_confidence_is_validated(self):
        # A4-08
        with TempDir() as temp:
            for value in ("101", '"x"', "true", "-1"):
                with self.subTest(value=value):
                    path = write_config(temp, MINIMAL + f"\n[policy]\nspam_min_confidence = {value}\n")
                    with self.assertRaises(ConfigError):
                        load_config(str(path))
            for value in (0, 100):
                path = write_config(temp, MINIMAL + f"\n[policy]\nspam_min_confidence = {value}\n")
                self.assertEqual(load_config(str(path)).policy.spam_min_confidence, value)

    def test_template_round_trips_the_spam_confidence(self):
        # A4-08: the default template loads and keeps the default threshold.
        with TempDir() as temp:
            text = init_template("me@example.com", host="imap.example.com")
            self.assertIn("spam_min_confidence = 55", text)
            config = load_config(str(write_config(temp, text.replace(
                "spam_min_confidence = 55", "spam_min_confidence = 70"))))
            self.assertEqual(config.policy.spam_min_confidence, 70)
            path = write_config(temp, text)
            config = load_config(str(path))
            self.assertEqual(config.policy.spam_min_confidence, 55)

    def test_spanish_template_folders(self):
        text = init_template("me@example.com", lang="es")
        self.assertIn('newsletter = "Boletines"', text)
        self.assertNotIn("transactional =", text)
        self.assertNotIn('spam = "Spam"', text)

    def test_template_port_and_starttls(self):
        text = init_template("me@example.com", host="mail.example.com", port=143,
                             security="starttls")
        self.assertIn("imap_port = 143", text)
        self.assertIn("imap_ssl = false", text)
        self.assertIn("imap_starttls = true", text)

    def test_template_tls_mode_picks_port(self):
        text = init_template("me@gmail.com", security="starttls")
        self.assertIn("imap_port = 143", text)
        self.assertIn("imap_starttls = true", text)
        text = init_template("me@gmail.com", security="ssl")
        self.assertIn("imap_port = 993", text)
        self.assertIn("imap_ssl = true", text)
        text = init_template("me@proton.me", security="starttls")
        self.assertIn("imap_port = 1143", text)
        self.assertIn("imap_starttls = true", text)
        text = init_template("me@gmail.com", security="starttls", port=1999)
        self.assertIn("imap_port = 1999", text)

    def test_provider_defaults(self):
        with TempDir() as temp:
            path = write_config(temp, '[account]\nemail = "me@gmail.com"\n')
            config = load_config(str(path))
            self.assertEqual(config.account.imap_host, "imap.gmail.com")
            self.assertEqual(config.account.imap_port, 993)
            self.assertEqual(config.account.smtp_host, "smtp.gmail.com")
            self.assertIn("App Password", provider_note("me@gmail.com"))

    def test_proton_defaults(self):
        with TempDir() as temp:
            path = write_config(temp, '[account]\nemail = "me@proton.me"\n')
            config = load_config(str(path))
            self.assertEqual(config.account.imap_host, "127.0.0.1")
            self.assertEqual(config.account.imap_port, 1143)
            self.assertFalse(config.account.imap_ssl)
            self.assertTrue(config.account.imap_starttls)
            self.assertEqual(config.account.smtp_host, "127.0.0.1")
            self.assertEqual(config.account.smtp_port, 1025)

    def test_unknown_key(self):
        with TempDir() as temp:
            path = write_config(temp, MINIMAL.replace(
                'password_env = "CYM_PASSWORD"',
                'password_env = "CYM_PASSWORD"\nunknown = 1'))
            with self.assertRaises(ConfigError) as caught:
                load_config(str(path))
            self.assertIn("Unknown key", str(caught.exception))

    def test_wrong_type(self):
        with TempDir() as temp:
            path = write_config(temp, MINIMAL.replace(
                'imap_host = "imap.example.com"', "imap_host = 42"))
            with self.assertRaises(ConfigError) as caught:
                load_config(str(path))
            self.assertIn("wrong type", str(caught.exception))

    def test_invalid_values(self):
        cases = [
            MINIMAL.replace("me@example.com", "bad"),
            MINIMAL.replace("imap.example.com", ""),
            MINIMAL + "\n[scan]\ndays = -1\n",
            MINIMAL + "\n[scan]\nbatch_size = 1\n",
            MINIMAL + "\n[policy]\nmax_messages_per_run = 0\n",
            MINIMAL + "\n[policy]\nmax_messages_per_group = 0\n",
            MINIMAL + "\n[policy]\nprotect_domains = [\"not a domain\"]\n",
            MINIMAL + "\n[folders]\nroot = \"..\"\n",
            MINIMAL + "\n[unsubscribe]\ntimeout_seconds = 0\n",
        ]
        for body in cases:
            with self.subTest(body=body):
                with TempDir() as temp:
                    path = write_config(temp, body)
                    with self.assertRaises(ConfigError):
                        load_config(str(path))

    def test_taxonomy(self):
        with TempDir() as temp:
            path = write_config(temp, MINIMAL + "\n[taxonomy]\nnewsletter = \"Noticias\"\n")
            config = load_config(str(path))
            self.assertEqual(config.folder_for("newsletter"),
                             "CleanYourMail/Noticias")
            self.assertEqual(config.folder_for("promotion"),
                             "CleanYourMail/Promotions")

    def test_resolve_secret_sources(self):
        with TempDir() as temp:
            path = write_config(temp, MINIMAL)
            config = load_config(str(path))
            self.assertEqual(resolve_secret(config.account, {"CYM_PASSWORD": "env"}),
                             "env")
            with self.assertRaises(ConfigError):
                resolve_secret(config.account, {})
            config.account.password_env = None
            config.account.password = "inline"
            self.assertEqual(resolve_secret(config.account), "inline")
            config.account.password = None
            with self.assertRaises(ConfigError):
                resolve_secret(config.account)

    def test_resolve_secret_file(self):
        with TempDir() as temp:
            path = write_config(temp, MINIMAL)
            secret = temp / "secret.txt"
            secret.write_text("from-file\n", encoding="utf-8")
            config = load_config(str(path))
            config.account.password_env = None
            config.account.password_file = str(secret)
            self.assertEqual(resolve_secret(config.account), "from-file")

    def test_resolve_secret_command(self):
        with TempDir() as temp:
            script = temp / "secret.py"
            script.write_text("print('from-command')\n", encoding="utf-8")
            path = write_config(temp, MINIMAL)
            config = load_config(str(path))
            config.account.password_env = None
            config.account.password_command = [sys.executable, script.as_posix()]
            self.assertEqual(resolve_secret(config.account), "from-command")
            config.account.password_command = [sys.executable, "-c", "raise SystemExit(3)"]
            with self.assertRaises(ConfigError):
                resolve_secret(config.account)

    def test_bulk_minimum_cannot_exceed_minimum(self):
        body = MINIMAL + "\n[policy]\nmin_age_days = 10\nmin_age_days_bulk = 20\n"
        with TempDir() as temp:
            with self.assertRaises(ConfigError):
                load_config(str(write_config(temp, body)))

    def test_1x_config_with_a_short_minimum_loads(self):
        for days, bulk in ((0, 0), (1, 1), (2, 2), (5, 3)):
            with self.subTest(days=days), TempDir() as temp:
                config = load_config(str(write_config(
                    temp, MINIMAL + f"\n[policy]\nmin_age_days = {days}\n")))
                self.assertEqual(config.policy.min_age_days_bulk, bulk)

    def test_template_scans_whole_inbox(self):
        content = init_template(email="me@example.com", name="x")
        self.assertIn("days = 0", content)
        with TempDir() as temp:
            config = load_config(str(write_config(temp, content)))
            self.assertEqual(config.scan.days, 0)
            self.assertEqual(config.policy.min_age_days_bulk, 3)

    def test_scan_days_default_is_whole_inbox(self):
        with TempDir() as temp:
            self.assertEqual(load_config(str(write_config(temp, MINIMAL))).scan.days, 0)

    def test_init_template_is_valid(self):
        with TempDir() as temp:
            content = init_template(email="Me@Example.com", name='My "Mail"')
            path = write_config(temp, content)
            config = load_config(str(path))
            self.assertEqual(config.account.name, 'My "Mail"')
            self.assertEqual(config.account.password_env, "CYM_PASSWORD")

    def test_transport_defaults_to_imap(self):
        with TempDir() as temp:
            config = load_config(str(write_config(temp, MINIMAL)))
            self.assertEqual(config.account.transport, "imap")

    def test_transport_graph_requires_microsoft_oauth(self):
        with TempDir() as temp:
            graph = MINIMAL + 'transport = "graph"\noauth = ""\n'
            with self.assertRaises(ConfigError) as raised:
                load_config(str(write_config(temp, graph)))
            self.assertIn('oauth = "microsoft"', str(raised.exception))
            with self.assertRaises(ConfigError):
                load_config(str(write_config(temp, MINIMAL + 'transport = "pop"\n')))

    def test_init_writes_graph_for_consumer_microsoft(self):
        for address in ("a@hotmail.es", "a@outlook.com", "a@live.com"):
            content = init_template(address)
            self.assertIn('transport = "graph"', content, address)
            self.assertIn('oauth = "microsoft"', content, address)
            self.assertIn('auth = "xoauth2"', content, address)

    def test_graph_mailto_defaults_off_unless_set(self):
        graph = MINIMAL.replace('password_env = "CYM_PASSWORD"\n',
                                'auth = "xoauth2"\noauth = "microsoft"\ntransport = "graph"\n')
        with TempDir() as temp:
            self.assertFalse(load_config(str(write_config(temp, graph))).unsubscribe.mailto)
            self.assertTrue(load_config(str(write_config(temp, MINIMAL))).unsubscribe.mailto)
            opted = graph + "\n[unsubscribe]\nmailto = true\n"
            self.assertTrue(load_config(str(write_config(temp, opted))).unsubscribe.mailto)
            other = graph + "\n[unsubscribe]\none_click = true\n"
            self.assertFalse(load_config(str(write_config(temp, other))).unsubscribe.mailto)

    def test_init_template_mailto_opt_in_for_graph(self):
        graph = init_template("a@outlook.com")
        self.assertIn("\nmailto = false\n", graph)
        section = graph.split("[unsubscribe]", 1)[1].split("[folders]", 1)[0]
        self.assertIn("mailto = true", section)  # the opt-in comment
        self.assertIn("connect outlook", section)
        self.assertIn("\nmailto = true\n", init_template("a@gmail.com"))

    def test_init_keeps_imap_for_work_and_others(self):
        work = init_template("a@contoso.com", host="outlook.office365.com")
        self.assertIn('transport = "imap"', work)
        self.assertIn('transport = "imap"', init_template("a@gmail.com"))

    def test_graph_config_loads_without_imap_host(self):
        with TempDir() as temp:
            text = init_template("a@outlook.com").replace(
                'imap_host = "outlook.office365.com"', 'imap_host = ""')
            config = load_config(str(write_config(temp, text)))
            self.assertEqual(config.account.transport, "graph")

    def test_init_template_graph_rejects_non_microsoft(self):
        for address in ("a@gmail.com", "a@googlemail.com", "a@yahoo.com", "a@yahoo.es",
                        "a@icloud.com", "a@me.com", "a@mac.com", "a@fastmail.com",
                        "a@proton.me", "a@protonmail.com", "a@gmx.net", "a@aol.com",
                        "a@zoho.com"):
            with self.assertRaises(ConfigError, msg=address):
                init_template(address, transport="graph")

    def test_init_template_graph_for_custom_domain(self):
        content = init_template("me@contoso.example", transport="graph")
        self.assertIn('transport = "graph"', content)
        self.assertIn('imap_host = "outlook.office365.com"', content)
        self.assertIn('auth = "xoauth2"', content)
        self.assertIn('oauth = "microsoft"', content)
        self.assertNotIn('\npassword_env = "CYM_PASSWORD"', content)
        with TempDir() as temp:
            config = load_config(str(write_config(temp, content)))
        self.assertEqual(config.account.transport, "graph")

    def test_init_template_xoauth2(self):
        content = init_template(email="me@outlook.com", auth="xoauth2")
        self.assertIn('auth = "xoauth2"', content)
        self.assertIn("outlook.office365.com", content)

    def test_init_template_outlook_enables_microsoft_oauth(self):
        content = init_template(email="me@outlook.com")
        self.assertIn('auth = "xoauth2"', content)
        self.assertIn('oauth = "microsoft"', content)
        self.assertIn("connect outlook", content)
        self.assertNotIn('password_env = "CYM_PASSWORD"', content)

    def test_init_template_custom_microsoft_domain(self):
        content = init_template(email="me@corp.example", host="outlook.office365.com",
                                auth="xoauth2")
        self.assertIn('auth = "xoauth2"', content)
        self.assertIn('oauth = "microsoft"', content)
        self.assertIn("connect outlook", content)
        self.assertNotIn('\npassword_env = "CYM_PASSWORD"', content)

    def test_init_template_outlook_es(self):
        content = init_template(email="me@outlook.es")
        self.assertIn('imap_host = "outlook.office365.com"', content)
        self.assertIn('auth = "xoauth2"', content)
        self.assertIn('oauth = "microsoft"', content)
        self.assertNotIn('\npassword_env = "CYM_PASSWORD"', content)

    def test_outlook_es_provider_defaults(self):
        with TempDir() as temp:
            config = load_config(str(write_config(
                temp, '[account]\nemail = "me@outlook.es"\n')))
        self.assertEqual(config.account.imap_host, "outlook.office365.com")
        self.assertEqual(config.account.smtp_host, "smtp.office365.com")

    def test_init_template_custom_m365_without_auth(self):
        content = init_template(email="me@corp.example", host="outlook.office365.com")
        self.assertIn('auth = "xoauth2"', content)
        self.assertIn('oauth = "microsoft"', content)
        self.assertIn("connect outlook", content)

    def test_init_template_hotmail_uk(self):
        content = init_template(email="me@hotmail.co.uk")
        self.assertIn('imap_host = "outlook.office365.com"', content)
        self.assertIn('oauth = "microsoft"', content)

    def test_custom_m365_fills_smtp(self):
        body = """
[account]
email = "me@corp.example"
imap_host = "outlook.office365.com"
auth = "xoauth2"
oauth = "microsoft"
"""
        with TempDir() as temp:
            config = load_config(str(write_config(temp, body)))
        self.assertEqual(config.account.smtp_host, "smtp.office365.com")

    def test_xoauth2_requires_tls(self):
        body = """
[account]
email = "me@example.com"
imap_host = "imap.example.com"
imap_ssl = false
imap_starttls = false
auth = "xoauth2"
"""
        with TempDir() as temp:
            with self.assertRaises(ConfigError) as caught:
                load_config(str(write_config(temp, body)))
        self.assertIn("TLS", str(caught.exception))

    def test_microsoft_oauth_requires_microsoft_host(self):
        body = """
[account]
email = "me@outlook.com"
imap_host = "imap.fastmail.com"
auth = "xoauth2"
oauth = "microsoft"
"""
        with TempDir() as temp:
            with self.assertRaises(ConfigError) as caught:
                load_config(str(write_config(temp, body)))
        self.assertIn("outlook.office365.com", str(caught.exception))

    def test_init_template_secret_file(self):
        content = init_template(email="me@gmail.com", secret_file="~/.secrets/cym.txt")
        self.assertIn('password_file = "~/.secrets/cym.txt"', content)
        self.assertNotIn('\npassword_env = "CYM_PASSWORD"', content)

    def test_oauth_requires_xoauth2(self):
        body = """
[account]
email = "me@outlook.com"
oauth = "microsoft"
"""
        with TempDir() as temp:
            path = write_config(temp, body)
            with self.assertRaises(ConfigError):
                load_config(str(path))

    def test_oauth_config_and_status(self):
        body = """
[account]
email = "me@outlook.com"
auth = "xoauth2"
oauth = "microsoft"
oauth_client_id = "client-id"
"""
        with TempDir() as temp:
            config = load_config(str(write_config(temp, body)))
        self.assertEqual(config.account.oauth, "microsoft")
        self.assertEqual(config.account.oauth_client_id, "client-id")
        self.assertIn("oauth:microsoft", config.account.secret_status())

    def test_unknown_oauth_provider_is_rejected(self):
        body = """
[account]
email = "me@outlook.com"
auth = "xoauth2"
oauth = "google"
"""
        with TempDir() as temp:
            path = write_config(temp, body)
            with self.assertRaises(ConfigError):
                load_config(str(path))

    def test_resolve_secret_uses_microsoft_oauth(self):
        from config import Account

        account = Account(email="me@outlook.com", auth="xoauth2", oauth="microsoft")
        with patch("oauth_ms.access_token", return_value="fresh-token") as access:
            self.assertEqual(resolve_secret(account), "fresh-token")
        access.assert_called_once()

    def test_resolve_secret_wraps_oauth_errors(self):
        import oauth_ms
        from config import Account

        account = Account(email="me@outlook.com", auth="xoauth2", oauth="microsoft")
        with patch("oauth_ms.access_token", side_effect=oauth_ms.OAuthError("sign in again")):
            with self.assertRaises(ConfigError) as caught:
                resolve_secret(account)
        self.assertIn("sign in again", str(caught.exception))

    def test_find_config(self):
        with TempDir() as temp:
            path = write_config(temp, MINIMAL)
            self.assertEqual(find_config(str(path)), path)
            with self.assertRaises(ConfigError):
                find_config(str(temp / "missing.toml"))

    def test_default_state_dir_override(self):
        old = os.environ.get("CYM_STATE_DIR")
        with TempDir() as temp:
            os.environ["CYM_STATE_DIR"] = str(temp)
            try:
                self.assertEqual(default_state_dir(), temp)
            finally:
                if old is None:
                    os.environ.pop("CYM_STATE_DIR", None)
                else:
                    os.environ["CYM_STATE_DIR"] = old


if __name__ == "__main__":
    unittest.main()
