"""Run beside the inspected local tally.py using CPython defaults."""

from decimal import getcontext
import sys
import unittest

initial_limit = sys.get_int_max_str_digits()
initial_precision = getcontext().prec

from tally import show


class Counts(unittest.TestCase):
    def verify_count(self, count, expected):
        for kwargs in ({}, {"enabled": True}, {"enabled": False}):
            with self.subTest(mode=kwargs, digits=len(expected)):
                seen = []
                text = show(count, seen.append, **kwargs)
                self.assertEqual(text, expected)
                self.assertEqual(seen, [expected] if kwargs.get("enabled", True) else [])

    def test_nine(self):
        self.verify_count(999_999_999, "999999999")

    def test_at_limit(self):
        self.verify_count(10**4300 - 1, "9" * 4300)

    def test_first_extended(self):
        self.verify_count(10**4300, "1" + "0" * 4300)

    def test_mixed(self):
        self.verify_count(7 * 10**4300 + 219, "7" + "0" * 4297 + "219")

    def test_last_extended(self):
        self.verify_count(10**4301 - 1, "9" * 4301)

    def tearDown(self):
        self.assertEqual(sys.get_int_max_str_digits(), initial_limit)
        self.assertEqual(getcontext().prec, initial_precision)


if __name__ == "__main__":
    unittest.main()
