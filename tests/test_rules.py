from __future__ import annotations

import unittest
from pathlib import Path

import helpers  # noqa: F401  (sets sys.path)
from config import (Account, Config, DEFAULT_TAXONOMY, FolderOptions, Policy,
                    ScanOptions, UnsubscribeOptions)
from planning import build_plan
from rules import filter_candidates, gmail_filters, sieve
from store import StoredMessage
from util import to_iso, utcnow
import datetime as dt

OLD = to_iso(utcnow() - dt.timedelta(days=100))


def config():
    return Config(path=Path("cleanyourmail.toml"),
                  account=Account(email="me@example.com",
                                  imap_host="imap.example.com"),
                  scan=ScanOptions(), policy=Policy(),
                  unsubscribe=UnsubscribeOptions(), folders=FolderOptions(),
                  taxonomy=dict(DEFAULT_TAXONOMY))


def message(uid, category, sender, subject="Subject"):
    return StoredMessage(mailbox="INBOX", uid=uid, uidvalidity=1,
                         message_id=f"id-{uid}@test", from_addr=sender,
                         subject=subject, date=OLD, size=100, category=category,
                         confidence=80, bulk=True)


class RulesTest(unittest.TestCase):
    def setUp(self):
        self.config = config()
        self.plan = build_plan([
            message(1, "newsletter", "news@example.com"),
            message(2, "promotion", "a&b@shop.example"),
            message(3, "spam", "winner@spam.example"),
            message(4, "transactional", "alerts@bank.example"),
            message(5, "personal", "friend@example.com"),
        ], self.config)

    def test_gmail_filters(self):
        xml = gmail_filters(self.plan, self.config)
        self.assertIn("apps:property", xml)
        self.assertIn("news@example.com", xml)
        self.assertIn("CleanYourMail/Newsletters", xml)
        self.assertIn("a&amp;b@shop.example", xml)
        self.assertNotIn("alerts@bank.example", xml)
        self.assertNotIn("winner@spam.example", xml)
        self.assertNotIn("friend@example.com", xml)
        self.assertTrue(xml.startswith("<?xml"))

    def test_sieve(self):
        text = sieve(self.plan, self.config)
        self.assertIn('require ["fileinto"];', text)
        self.assertIn('address :is "from" "news@example.com"', text)
        self.assertIn('fileinto "CleanYourMail/Newsletters";', text)
        self.assertIn("stop;", text)
        self.assertNotIn("bank.example", text)
        self.assertNotIn("winner@spam.example", text)

    def test_filter_candidates(self):
        self.assertEqual(filter_candidates(self.plan, self.config), 2)


class ProtectedSenderRulesTest(unittest.TestCase):
    """A4-01: a sender with protected mail never gets a filter, even for its ads."""

    def setUp(self):
        self.config = config()
        order = message(1, "transactional", "noreply@shop.example", "Your order has shipped")
        order.protected = True
        order.protected_reason = "transactional"
        self.plan = build_plan([
            order,
            message(2, "promotion", "noreply@shop.example", "Black Friday sale"),
            message(3, "promotion", "Deals@Mixed.example", "Weekly deals"),
            message(4, "personal", "deals@mixed.example", "Re: lunch"),
            message(5, "newsletter", "news@example.com"),
        ], self.config)

    def test_gmail_skips_sender_with_protected_group(self):
        xml = gmail_filters(self.plan, self.config)
        self.assertNotIn("shop.example", xml)
        self.assertNotIn("mixed.example", xml.lower())
        self.assertIn("news@example.com", xml)

    def test_sieve_skips_sender_with_protected_group(self):
        text = sieve(self.plan, self.config)
        self.assertNotIn("shop.example", text)
        self.assertNotIn("mixed.example", text.lower())
        self.assertIn('address :is "from" "news@example.com"', text)

    def test_filter_candidates_skips_protected_sender(self):
        self.assertEqual(filter_candidates(self.plan, self.config), 1)

    def test_protected_sender_beyond_the_group_sender_cap(self):
        items = [message(10 + i, "transactional", f"s{i:02d}@list.example", "Receipt")
                 for i in range(14)]
        for item in items:
            item.protected = True
            item.list_id = "<receipts.list.example>"
        items.append(message(40, "promotion", "s13@list.example", "Sale"))
        plan = build_plan(items, self.config)
        self.assertNotIn("s13@list.example", gmail_filters(plan, self.config))
        self.assertNotIn("s13@list.example", sieve(plan, self.config))

    def test_category_filtered_plan_still_skips_protected_sender(self):
        order = message(1, "transactional", "noreply@shop.example", "Your order has shipped")
        order.protected = True
        important = message(2, "notification", "alerts@mixed.example", "Security alert")
        important.protected = True
        plan = build_plan([
            order,
            important,
            message(3, "promotion", "noreply@shop.example", "Black Friday sale"),
            message(4, "promotion", "alerts@mixed.example", "Upgrade sale"),
            message(5, "personal", "friend@pal.example", "Re: lunch"),
            message(6, "promotion", "friend@pal.example", "Sale"),
            message(7, "promotion", "deals@other.example", "Sale"),
        ], self.config, only_categories={"promotion"})
        xml = gmail_filters(plan, self.config)
        text = sieve(plan, self.config)
        for domain in ("shop.example", "mixed.example", "pal.example"):
            self.assertNotIn(domain, xml)
            self.assertNotIn(domain, text)
        self.assertIn("deals@other.example", xml)
        self.assertIn("deals@other.example", text)

    def test_free_mail_senders_never_get_a_filter(self):
        plan = build_plan([
            message(1, "newsletter", "friend@gmail.com", "Re: cena del sábado"),
            message(2, "newsletter", "Pal@Outlook.es", "Fotos del viaje"),
            message(3, "newsletter", "news@example.com"),
        ], self.config)
        xml = gmail_filters(plan, self.config)
        text = sieve(plan, self.config)
        for sender in ("friend@gmail.com", "outlook.es"):
            self.assertNotIn(sender, xml.lower())
            self.assertNotIn(sender, text.lower())
        self.assertIn("news@example.com", xml)
        self.assertEqual(filter_candidates(plan, self.config), 1)

    def test_senders_protected_in_the_config_at_export_time_get_no_filter(self):
        plan = build_plan([
            message(1, "newsletter", "news@bank.example"),
            message(2, "promotion", "Deals@Shop.example"),
            message(3, "newsletter", "news@example.com"),
        ], self.config)
        self.config.policy.protect_domains = ["bank.example"]
        self.config.policy.protect_addresses = ["deals@shop.example"]
        xml = gmail_filters(plan, self.config)
        text = sieve(plan, self.config)
        for domain in ("bank.example", "shop.example"):
            self.assertNotIn(domain, xml.lower())
            self.assertNotIn(domain, text.lower())
        self.assertIn("news@example.com", xml)
        self.assertEqual(filter_candidates(plan, self.config), 1)

    def test_round_trip_keeps_protected_senders(self):
        from planning import plan_from_dict
        loaded = plan_from_dict(self.plan.to_dict())
        self.assertNotIn("shop.example", gmail_filters(loaded, self.config))
        self.assertNotIn("shop.example", sieve(loaded, self.config))


if __name__ == "__main__":
    unittest.main()
