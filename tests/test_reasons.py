import unittest

import helpers  # noqa: F401  (sets sys.path)
from reasons import KEPT_CODES, explain


class ReasonsTest(unittest.TestCase):
    def test_every_code_has_text(self):
        for code in KEPT_CODES:
            self.assertTrue(explain(code, 2).startswith("2 "))

    def test_example_text(self):
        self.assertEqual(explain("too_recent", 12),
                         "12 kept because they are newer than your minimum age")

    def test_deferred_and_protected_sender_text(self):
        self.assertEqual(explain("deferred", 3), "3 kept for a later batch: only the largest "
                         "senders were chosen this time")
        self.assertEqual(explain("protected_sender", 1),
                         "1 kept because you protected this sender")

    def test_no_headers_text(self):
        self.assertIn("no_headers", KEPT_CODES)
        self.assertIn("has no sender headers, so CleanYourMail cannot tell what it is",
                      explain("no_headers", 1))

    def test_unknown_code_raises(self):
        with self.assertRaises(KeyError):
            explain("nope", 1)
