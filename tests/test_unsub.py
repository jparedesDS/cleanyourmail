from __future__ import annotations

import socket
import ssl
import unittest
import urllib.error
from unittest.mock import patch

import helpers  # noqa: F401  (sets sys.path)
from config import Account, UnsubscribeOptions
from unsub import (UnsafeURL, _NoRedirect, _mailto_allowed, http_unsubscribe,
                   mailto_unsubscribe, perform, polite_delay, validate_url)


PUBLIC_IP = "93.184.216.34"


class UnsubTest(unittest.TestCase):
    def test_validate_url_accepts_public_https(self):
        self.assertEqual(validate_url(f"https://{PUBLIC_IP}/u#frag"),
                         f"https://{PUBLIC_IP}/u")

    def test_validate_url_rejects_dangerous_targets(self):
        cases = [
            "http://example.com/u",
            "ftp://example.com/u",
            "https://user:pass@example.com/u",
            "https://example.com:8443/u",
            "https://127.0.0.1/u",
            "https://10.0.0.1/u",
            "https://169.254.169.254/latest/meta-data",
            "https://localhost/u",
            "https://printer.local/u",
            "https://metadata.google.internal/u",
            "https://example.com:bad/u",
            "https://" + "x" * 3000,
        ]
        for url in cases:
            with self.subTest(url=url):
                with self.assertRaises(UnsafeURL):
                    validate_url(url)

    def test_validate_url_allows_http_when_requested(self):
        self.assertTrue(validate_url(f"http://{PUBLIC_IP}/u", allow_http=True)
                        .startswith("http://"))

    def test_dns_rebinding_is_rejected(self):
        with patch("unsub.socket.getaddrinfo",
                   return_value=[(2, 1, 6, "", ("127.0.0.1", 443))]):
            with self.assertRaises(UnsafeURL):
                validate_url("https://example.com/u")

    def test_dns_public_is_accepted(self):
        with patch("unsub.socket.getaddrinfo",
                   return_value=[(2, 1, 6, "", (PUBLIC_IP, 443))]):
            self.assertEqual(validate_url("https://example.com/u"),
                             "https://example.com/u")

    def test_mailto_allowed(self):
        self.assertTrue(_mailto_allowed("u@example.com", "news@example.com"))
        self.assertTrue(_mailto_allowed("u@mail.example.com", "news@example.com"))
        self.assertTrue(_mailto_allowed("u@list-manage.com", "news@shop.example"))
        self.assertFalse(_mailto_allowed("u@evil.example", "news@shop.example"))
        self.assertFalse(_mailto_allowed("bad", "news@shop.example"))

    def test_perform_dry_run(self):
        options = UnsubscribeOptions()
        result = perform(Account(email="me@example.com"), "", {
            "mode": "one-click", "url": f"https://{PUBLIC_IP}/u",
        }, options, dry_run=True)
        self.assertEqual(result.status, "skipped")
        self.assertEqual(result.note, "dry run")

        result = perform(Account(email="me@example.com"), "", {
            "mode": "mailto", "address": "u@example.com", "sender": "news@example.com",
        }, options, dry_run=True)
        self.assertEqual(result.status, "skipped")

    def test_perform_manual(self):
        result = perform(Account(email="me@example.com"), "", {
            "mode": "manual", "url": "https://example.com/u", "reason": "confirm",
        }, UnsubscribeOptions())
        self.assertEqual(result.status, "manual")
        self.assertEqual(result.manual_url, "https://example.com/u")

    def test_perform_one_click(self):
        with patch("unsub.http_unsubscribe") as mocked:
            mocked.return_value.status = "sent"
            result = perform(Account(email="me@example.com"), "", {
                "mode": "one-click", "url": f"https://{PUBLIC_IP}/u",
            }, UnsubscribeOptions())
        self.assertEqual(result.status, "sent")
        mocked.assert_called_once()

    def test_one_click_connects_to_the_checked_address(self):
        public = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (PUBLIC_IP, 443))]
        private = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 443))]
        seen = []

        def fake_connect(address, *args, **kwargs):
            seen.append(address)
            raise OSError("stop here")

        account = Account(email="me@example.com")
        options = UnsubscribeOptions()
        with patch("unsub.socket.getaddrinfo", side_effect=[public, private]) as resolver, \
                patch("unsub.socket.create_connection", side_effect=fake_connect):
            result = perform(account, "", {"mode": "one-click", "url": "https://list.example/u"},
                             options)
        self.assertEqual(seen[0][0], PUBLIC_IP)
        self.assertEqual(resolver.call_count, 1)
        self.assertEqual(result.status, "failed")

    def test_ipv6_public_address_is_pinned_with_its_port(self):
        v6 = "2606:2800:220:1::1"
        answer = [(socket.AF_INET6, socket.SOCK_STREAM, 6, "", (v6, 443, 0, 0))]
        seen = []

        def fake_connect(address, *args, **kwargs):
            seen.append(address)
            raise OSError("stop here")

        with patch("unsub.socket.getaddrinfo", return_value=answer), \
                patch("unsub.socket.create_connection", side_effect=fake_connect):
            perform(Account(email="me@example.com"), "",
                    {"mode": "one-click", "url": "https://list.example/u"},
                    UnsubscribeOptions())
        self.assertEqual(seen, [(v6, 443)])

    def _plain_http_request(self, url, pinned_ip=PUBLIC_IP):
        """Run http_unsubscribe over a socketpair; return (connect address, bytes sent)."""
        client, server = socket.socketpair()
        self.addCleanup(server.close)
        server.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
        seen = []

        def fake_connect(address, *args, **kwargs):
            seen.append(address)
            return client

        with patch("unsub.socket.create_connection", side_effect=fake_connect):
            result = http_unsubscribe(url, one_click=True, pinned_ip=pinned_ip)
        self.assertEqual(result.status, "sent")
        server.settimeout(2)
        sent = server.recv(65536)
        return seen[0], sent

    def test_http_path_connects_to_the_pinned_ip_and_keeps_the_host_header(self):
        address, sent = self._plain_http_request("http://list.example/u")
        self.assertEqual(address, (PUBLIC_IP, 80))
        self.assertIn(b"\r\nHost: list.example\r\n", sent)

    def test_host_header_includes_a_non_default_port(self):
        address, sent = self._plain_http_request("http://list.example:8443/u")
        self.assertEqual(address, (PUBLIC_IP, 8443))
        self.assertIn(b"\r\nHost: list.example:8443\r\n", sent)

    def test_host_header_of_an_ipv6_literal_keeps_its_brackets(self):
        # A5-07
        v6 = "2606:2800:220:1::1"
        address, sent = self._plain_http_request(f"http://[{v6}]/u", pinned_ip=v6)
        self.assertEqual(address, (v6, 80))
        self.assertIn(f"\r\nHost: [{v6}]\r\n".encode(), sent)

    def test_https_verifies_the_certificate_and_sends_the_url_hostname_as_sni(self):
        client, server = socket.socketpair()
        self.addCleanup(server.close)
        captured = {}

        def fake_wrap(context, sock, *args, **kwargs):
            captured["context"] = context
            captured["kwargs"] = kwargs
            raise ssl.SSLError("stop here")

        with patch("unsub.socket.create_connection", return_value=client) as connect, \
                patch.object(ssl.SSLContext, "wrap_socket", autospec=True,
                             side_effect=fake_wrap):
            result = http_unsubscribe("https://list.example/u", pinned_ip=PUBLIC_IP)
        self.assertEqual(result.status, "failed")
        self.assertEqual(connect.call_args.args[0], (PUBLIC_IP, 443))
        self.assertTrue(captured["context"].check_hostname)
        self.assertEqual(captured["context"].verify_mode, ssl.CERT_REQUIRED)
        self.assertEqual(captured["kwargs"].get("server_hostname"), "list.example")
        self.assertEqual(client.fileno(), -1)  # the raw socket is closed on a failed handshake

    def test_http_unsubscribe_post(self):
        captured = {}

        class Response:
            status = 200

            def read(self, limit):
                return b"ok"

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

        class Opener:
            def open(self, request, timeout):
                captured["request"] = request
                captured["timeout"] = timeout
                return Response()

        with patch("unsub.urllib.request.build_opener", return_value=Opener()):
            result = http_unsubscribe(f"https://{PUBLIC_IP}/u", one_click=True,
                                      timeout=7)
        self.assertEqual(result.status, "sent")
        self.assertEqual(result.code, 200)
        self.assertEqual(captured["request"].data, b"List-Unsubscribe=One-Click")
        self.assertEqual(captured["request"].get_method(), "POST")
        self.assertEqual(captured["timeout"], 7)
        self.assertIsNone(captured["request"].get_header("Cookie"))

    def test_http_unsubscribe_get(self):
        captured = {}

        class Response:
            status = 204

            def read(self, limit):
                return b""

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

        class Opener:
            def open(self, request, timeout):
                captured["request"] = request
                return Response()

        with patch("unsub.urllib.request.build_opener", return_value=Opener()):
            result = http_unsubscribe(f"https://{PUBLIC_IP}/u", one_click=False)
        self.assertEqual(result.status, "sent")
        self.assertEqual(captured["request"].get_method(), "GET")

    def test_http_unsubscribe_errors(self):
        class Opener:
            def __init__(self, error):
                self.error = error

            def open(self, request, timeout):
                raise self.error

        cases = [
            (302, "manual"),
            (404, "failed"),
            (410, "failed"),
            (405, "manual"),
            (429, "failed"),
            (500, "failed"),
        ]
        for code, status in cases:
            with self.subTest(code=code):
                error = urllib.error.HTTPError(
                    f"https://{PUBLIC_IP}/u", code, "err",
                    {"Location": "https://example.com/next"}, None)
                with patch("unsub.urllib.request.build_opener",
                           return_value=Opener(error)):
                    try:
                        result = http_unsubscribe(f"https://{PUBLIC_IP}/u")
                    finally:
                        error.close()
                self.assertEqual(result.status, status)
                if code == 302:
                    self.assertEqual(result.manual_url, "https://example.com/next")
                if code in {404, 410}:
                    self.assertIn("open the sender's preference page", result.note)
                    self.assertEqual(result.manual_url, f"https://{PUBLIC_IP}/u")

    def test_no_redirect_handler(self):
        self.assertIsNone(_NoRedirect().redirect_request(
            None, None, 302, "Found", {}, "https://example.com"))

    def test_mailto_without_smtp(self):
        result = mailto_unsubscribe(Account(email="me@example.com"), "", "u@example.com",
                                    "unsubscribe", "unsubscribe")
        self.assertEqual(result.status, "manual")

    def test_mailto_with_smtp(self):
        sent = {}

        class FakeSMTP:
            def __init__(self, host, port, timeout):
                sent["host"] = host
                sent["port"] = port

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def starttls(self, context):
                sent["tls"] = True

            def login(self, email, secret):
                sent["login"] = (email, secret)

            def send_message(self, message):
                sent["message"] = message

        account = Account(email="me@example.com", smtp_host="smtp.example.com",
                          smtp_port=587, smtp_ssl=False, smtp_starttls=True)
        with patch("unsub.smtplib.SMTP", FakeSMTP):
            result = mailto_unsubscribe(account, "secret", "u@example.com",
                                        "unsubscribe", "please stop")
        self.assertEqual(result.status, "sent")
        self.assertEqual(sent["host"], "smtp.example.com")
        self.assertEqual(sent["login"], ("me@example.com", "secret"))
        self.assertEqual(sent["message"]["To"], "u@example.com")

    def test_mailto_with_smtp_xoauth2(self):
        sent = {}

        class FakeSMTP:
            def __init__(self, host, port, timeout):
                sent["host"] = host

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def starttls(self, context):
                sent["tls"] = True
                sent.setdefault("events", []).append("starttls")

            def auth(self, mechanism, authobject, **kwargs):
                sent["mechanism"] = mechanism
                sent["payload"] = authobject(None)
                sent.setdefault("events", []).append("auth")

            def send_message(self, message):
                sent["message"] = message
                sent.setdefault("events", []).append("send")

        account = Account(email="me@outlook.com", smtp_host="smtp.office365.com",
                          smtp_port=587, smtp_ssl=False, smtp_starttls=True,
                          auth="xoauth2")
        with patch("unsub.smtplib.SMTP", FakeSMTP):
            result = mailto_unsubscribe(account, "access-token", "u@example.com",
                                        "unsubscribe", "please stop")
        self.assertEqual(result.status, "sent")
        self.assertEqual(sent["mechanism"], "XOAUTH2")
        self.assertIsInstance(sent["payload"], str)
        self.assertIn("user=me@outlook.com", sent["payload"])
        self.assertIn("auth=Bearer access-token", sent["payload"])
        self.assertEqual(sent["events"], ["starttls", "auth", "send"])

    def test_polite_delay(self):
        slept = []
        polite_delay(0, sleeper=slept.append)
        polite_delay(2, sleeper=slept.append)
        self.assertEqual(slept, [2])


class _RecordingSMTP:
    sent: list = []

    def __init__(self, *args, **kwargs):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def starttls(self, context):
        pass

    def login(self, email, secret):
        pass

    def send_message(self, message):
        _RecordingSMTP.sent.append(message)


class MailtoRecipientsTest(unittest.TestCase):
    """A5-01: every mailto recipient must pass the sender-domain check."""

    def setUp(self):
        _RecordingSMTP.sent = []
        self.account = Account(email="me@example.com", smtp_host="smtp.example.com",
                               smtp_port=587, smtp_ssl=False, smtp_starttls=True)

    def perform(self, address):
        with patch("unsub.smtplib.SMTP", _RecordingSMTP):
            return perform(self.account, "secret", {
                "mode": "mailto", "address": address, "sender": "deals@shop.example",
            }, UnsubscribeOptions())

    def test_unrelated_first_recipient_is_manual(self):
        result = self.perform("someone@unrelated.example,unsub@shop.example")
        self.assertEqual(result.status, "manual")
        self.assertEqual(_RecordingSMTP.sent, [])

    def test_unrelated_last_recipient_is_manual(self):
        result = self.perform("unsub@shop.example, someone@unrelated.example")
        self.assertEqual(result.status, "manual")
        self.assertEqual(_RecordingSMTP.sent, [])

    def test_percent_encoded_comma_is_checked(self):
        result = self.perform("someone%40unrelated.example%2Cunsub@shop.example")
        self.assertEqual(result.status, "manual")
        self.assertEqual(_RecordingSMTP.sent, [])

    def test_malformed_recipient_is_manual(self):
        for address in ("unsub@shop.example,", "Bob <unsub@shop.example>",
                        "unsub@shop.example;x@unrelated.example", ""):
            with self.subTest(address=address):
                self.assertEqual(self.perform(address).status, "manual")
        self.assertEqual(_RecordingSMTP.sent, [])

    def test_all_allowed_recipients_are_mailed(self):
        result = self.perform("unsub@shop.example,bounce@mail.shop.example")
        self.assertEqual(result.status, "sent")
        self.assertEqual(len(_RecordingSMTP.sent), 1)
        to = [str(item.addr_spec) for item in _RecordingSMTP.sent[0]["To"].addresses]
        self.assertEqual(to, ["unsub@shop.example", "bounce@mail.shop.example"])

    def test_query_to_field_from_header_is_checked(self):
        from mailparse import choose_unsubscribe
        chosen = choose_unsubscribe(
            "<mailto:unsub@shop.example?to=someone@unrelated.example&subject=stop>", "",
            UnsubscribeOptions())
        self.assertEqual(chosen["mode"], "mailto")
        self.assertIn("someone@unrelated.example", chosen["address"])
        self.assertEqual(self.perform(chosen["address"]).status, "manual")
        self.assertEqual(_RecordingSMTP.sent, [])

    def test_duplicate_recipients_are_mailed_once(self):
        from unsub import mailto_recipients
        self.assertEqual(mailto_recipients("a@shop.example,b@shop.example,A@SHOP.example"),
                         ["a@shop.example", "b@shop.example"])
        result = self.perform("Unsub@shop.example,unsub@SHOP.example")
        self.assertEqual(result.status, "sent")
        to = [str(item.addr_spec) for item in _RecordingSMTP.sent[0]["To"].addresses]
        self.assertEqual(to, ["Unsub@shop.example"])

    def test_mailto_unsubscribe_refuses_malformed_address(self):
        with patch("unsub.smtplib.SMTP", _RecordingSMTP):
            result = mailto_unsubscribe(self.account, "secret", "a@shop.example,,b",
                                        "unsubscribe", "unsubscribe")
        self.assertEqual(result.status, "manual")
        self.assertEqual(_RecordingSMTP.sent, [])


if __name__ == "__main__":
    unittest.main()


class _FakeGraphSender:
    def __init__(self, error=None):
        self.sent = []
        self.error = error

    def send_mail(self, to, subject, body):
        if self.error:
            raise self.error
        self.sent.append((to, subject, body))


class GraphMailtoTest(unittest.TestCase):
    def setUp(self):
        self.account = Account(email="me@outlook.com", transport="graph", oauth="microsoft",
                               auth="xoauth2", smtp_host="smtp.example.com")

    def perform(self, address, graph, scopes=("mail.send", "mail.readwrite")):
        chosen = {"mode": "mailto", "address": address, "sender": "deals@shop.example"}
        with patch("unsub.oauth_ms.granted_scopes", return_value=set(scopes)),                 patch("unsub.smtplib.SMTP", side_effect=AssertionError("SMTP used")),                 patch("unsub.smtplib.SMTP_SSL", side_effect=AssertionError("SMTP used")):
            return perform(self.account, "token", chosen, UnsubscribeOptions(), graph=graph)

    def test_graph_mailto_sends_through_graph(self):
        graph = _FakeGraphSender()
        result = self.perform("unsub@shop.example,bounce@mail.shop.example", graph)
        self.assertEqual(result.status, "sent")
        self.assertEqual(graph.sent, [(["unsub@shop.example", "bounce@mail.shop.example"],
                                       "unsubscribe", "unsubscribe")])

    def test_graph_mailto_keeps_recipient_checks(self):
        graph = _FakeGraphSender()
        result = self.perform("someone@unrelated.example,unsub@shop.example", graph)
        self.assertEqual(result.status, "manual")
        self.assertEqual(graph.sent, [])

    def test_graph_mailto_without_send_scope_is_manual(self):
        graph = _FakeGraphSender()
        result = self.perform("unsub@shop.example", graph, scopes=("mail.readwrite",))
        self.assertEqual(result.status, "manual")
        self.assertIn("needs permission to send mail", result.note)
        self.assertEqual(graph.sent, [])

    def test_graph_never_opens_smtp(self):
        # No client at all: still manual, and the SMTP patches in perform() would raise.
        result = self.perform("unsub@shop.example", None)
        self.assertEqual(result.status, "manual")

    def test_graph_send_error_is_failed_without_secrets(self):
        from imap import MailError
        result = self.perform("unsub@shop.example",
                              _FakeGraphSender(MailError("Microsoft Graph POST failed: HTTP 500")))
        self.assertEqual(result.status, "failed")
        self.assertNotIn("token", result.note.lower())
