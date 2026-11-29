from __future__ import annotations

import datetime as dt
import unittest

from helpers import raw_message

from config import UnsubscribeOptions
from mailparse import (FETCH_HEADER_SPEC, auth_failed, choose_unsubscribe,
                       clean_subject, parse_headers, reply_subject,
                       split_unsubscribe, unsubscribe_targets)

WHEN = dt.datetime(2025, 1, 1, 12, 0, tzinfo=dt.timezone.utc)


class DateTest(unittest.TestCase):
    def test_dates_are_stored_in_utc(self):
        # A4-15: dates are compared as text, so they must share one offset.
        parsed = parse_headers(b"From: a@x.example\r\nDate: Wed, 01 Jan 2025 10:00:00 +0200\r\n")
        self.assertEqual(parsed.date, "2025-01-01T08:00:00+00:00")


class ControlCharacterTest(unittest.TestCase):
    def test_list_unsubscribe_drops_control_characters(self):
        # A3-07: an escape sequence in a header must not reach the terminal.
        parsed = parse_headers(b"From: a@x.example\r\nSubject: hi\r\n"
                               b"List-Unsubscribe: <https://x.example/u?\x1b]0;owned\x07>\r\n")
        self.assertNotIn("\x1b", parsed.list_unsub)
        self.assertNotIn("\x07", parsed.list_unsub)
        self.assertIn("https://x.example/u?]0;owned", parsed.list_unsub)


class MailParseTest(unittest.TestCase):
    def test_parse_headers(self):
        raw = raw_message("News <news@example.com>", "Weekly digest", WHEN, {
            "List-Unsubscribe": "<https://example.com/u/1>, <mailto:u@example.com>",
            "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
            "List-Id": "<news.example.com>",
            "Reply-To": "reply@example.com",
            "Authentication-Results": "mx; dmarc=fail",
            "Content-Type": "text/plain; charset=utf-8",
        }, message_id="abc@test")
        parsed = parse_headers(raw)
        self.assertEqual(parsed.from_name, "News")
        self.assertEqual(parsed.from_addr, "news@example.com")
        self.assertEqual(parsed.from_domain, "example.com")
        self.assertEqual(parsed.reply_to, "reply@example.com")
        self.assertEqual(parsed.to_addrs, ["me@example.com"])
        self.assertEqual(parsed.subject, "Weekly digest")
        self.assertEqual(parsed.message_id, "abc@test")
        self.assertTrue(parsed.list_unsub.startswith("<https:"))
        self.assertEqual(parsed.list_unsub_post, "List-Unsubscribe=One-Click")
        self.assertEqual(parsed.list_id, "<news.example.com>")
        self.assertTrue(parsed.is_bulk)
        self.assertTrue(parsed.date)

    def test_latin1_subject_bytes_are_decoded_and_protected(self):
        from safety import classify
        base = (b"From: Banco <avisos@banco.example>\r\nTo: me@example.com\r\n"
                b"List-Unsubscribe: <https://banco.example/u>\r\n")
        for subject in ("Tu contraseña ha cambiado", "Nuevo inicio de sesión"):
            with self.subTest(subject=subject):
                parsed = parse_headers(base + b"Subject: " + subject.encode("latin-1") + b"\r\n")
                self.assertEqual(parsed.subject, subject)
                self.assertTrue(classify(parsed).protected)

    def test_utf8_subject_bytes_are_unchanged(self):
        subject = "Tu contraseña – nueva"
        raw = b"From: a@b.example\r\nSubject: " + subject.encode("utf-8") + b"\r\n"
        self.assertEqual(parse_headers(raw).subject, subject)

    def test_parse_headers_without_bulk_signals(self):
        parsed = parse_headers(raw_message("friend@example.com", "Re: lunch", WHEN))
        self.assertFalse(parsed.is_bulk)
        self.assertEqual(parsed.from_addr, "friend@example.com")

    def test_clean_and_reply_subject(self):
        self.assertEqual(clean_subject("Re: Fwd:  Hello   world"), "Hello world")
        self.assertEqual(reply_subject("Hello"), "Re: Hello")
        self.assertEqual(reply_subject("Re: Hello"), "Re: Hello")
        self.assertEqual(reply_subject(""), "Re:")

    def test_auth_failed(self):
        self.assertFalse(auth_failed(""))
        self.assertTrue(auth_failed("mx; dmarc=fail"))
        self.assertTrue(auth_failed("mx; spf=fail; dkim=fail"))
        self.assertFalse(auth_failed("mx; spf=fail"))
        self.assertFalse(auth_failed("mx; dkim=pass"))

    def test_split_unsubscribe(self):
        self.assertEqual(split_unsubscribe("<https://a>, <mailto:b@c>"),
                         ["https://a", "mailto:b@c"])
        self.assertEqual(split_unsubscribe("https://a, mailto:b@c"),
                         ["https://a", "mailto:b@c"])
        self.assertEqual(split_unsubscribe(""), [])

    def test_unsubscribe_targets(self):
        targets = unsubscribe_targets(
            "<mailto:u@example.com?subject=Bye&body=Please%20stop>, "
            "<https://example.com/u/1>")
        self.assertEqual(targets[0]["scheme"], "mailto")
        self.assertEqual(targets[0]["address"], "u@example.com")
        self.assertEqual(targets[0]["subject"], "Bye")
        self.assertEqual(targets[0]["body"], "Please stop")
        self.assertEqual(targets[1]["scheme"], "https")
        self.assertEqual(targets[1]["url"], "https://example.com/u/1")

    def test_unsubscribe_targets_merge_query_to_fields(self):
        targets = unsubscribe_targets(
            "<mailto:u@example.com?to=a@example.com,b@example.com&TO=c%40example.com>")
        # Kept percent-encoded; unsub.mailto_recipients decodes once and checks each.
        self.assertEqual(targets[0]["address"],
                         "u@example.com,a@example.com,b@example.com,c%40example.com")
        only_query = unsubscribe_targets("<mailto:?to=u@example.com>")
        self.assertEqual(only_query[0]["address"], "u@example.com")

    def test_choose_unsubscribe(self):
        options = UnsubscribeOptions(one_click=True, mailto=True, http_get=False)
        chosen = choose_unsubscribe(
            "<https://example.com/u/1>, <mailto:u@example.com>",
            "List-Unsubscribe=One-Click", options)
        self.assertEqual(chosen["mode"], "one-click")
        self.assertTrue(chosen["automatic"])

        chosen = choose_unsubscribe("<mailto:u@example.com>", "", options)
        self.assertEqual(chosen["mode"], "mailto")
        self.assertTrue(chosen["automatic"])

        chosen = choose_unsubscribe("<https://example.com/u/1>", "", options)
        self.assertEqual(chosen["mode"], "manual")
        self.assertFalse(chosen["automatic"])

        chosen = choose_unsubscribe("<http://example.com/u/1>", "", options)
        self.assertIsNone(chosen)

        chosen = choose_unsubscribe("<http://example.com/u/1>", "", options,
                                    allow_mailto=False)
        self.assertIsNone(chosen)

        options.allow_http = True
        chosen = choose_unsubscribe("<http://example.com/u/1>", "", options)
        self.assertEqual(chosen["mode"], "manual")
        self.assertEqual(chosen["scheme"], "http")

    def test_choose_unsubscribe_http_get(self):
        options = UnsubscribeOptions(one_click=False, mailto=False, http_get=True)
        chosen = choose_unsubscribe("<https://example.com/u/1>", "", options)
        self.assertEqual(chosen["mode"], "http")
        self.assertTrue(chosen["automatic"])

    def test_fetch_spec(self):
        self.assertIn("BODY.PEEK[HEADER.FIELDS", FETCH_HEADER_SPEC)
        self.assertIn("LIST-UNSUBSCRIBE", FETCH_HEADER_SPEC)


if __name__ == "__main__":
    unittest.main()
