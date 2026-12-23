"""Which sides a printed sum settles, on invented statements.
Run: .venv/bin/python -I -m unittest discover tests"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
from fs_settle import key_of, settle_statement  # noqa: E402
from test_fs_sums import b02  # noqa: E402


def sides(values, read=()):
    """Every line agreed, save those named in read, which are as the reading has them."""
    return {c: (v, "read" if c in read else "true") for c, v in values.items()}


class SettleStatement(unittest.TestCase):
    def test_the_figure_that_makes_the_sum_hold_is_taken(self):
        v = b02(_02=170)                                  # misread; the other filing has 100
        got = settle_statement("2026", "B02", sides(v, {"02"}), {"02": 100})
        self.assertEqual(got, {"02": 100})

    def test_own_reading_kept_when_it_holds(self):
        got = settle_statement("2026", "B02", sides(b02(), {"02"}), {"02": 170})
        self.assertEqual(got, {"02": 100})

    def test_neither_figure_holds_settles_nothing(self):
        got = settle_statement("2026", "B02", sides(b02(_02=170), {"02"}), {"02": 180})
        self.assertEqual(got, {})

    def test_an_unread_side_takes_the_other_filings_figure(self):
        got = settle_statement("2026", "B02", sides(b02(_02=None), {"02"}), {"02": 100})
        self.assertEqual(got, {"02": 100})

    def test_no_figure_in_either_filing_settles_nothing(self):
        got = settle_statement("2026", "B02", sides(b02(_02=None), {"02"}), {"02": None})
        self.assertEqual(got, {})

    def test_a_line_settled_in_one_pass_settles_the_next(self):
        """02 unread, 10 read: 02 settles through 10 = 01 - 02, then 10 is settled to its reading."""
        v = b02(_02=None)
        got = settle_statement("2026", "B02", sides(v, {"02", "10"}), {"02": 100, "10": 830})
        self.assertEqual(got, {"02": 100, "10": 900})

    def test_two_misreads_that_still_add_up_are_taken(self):
        """The limit the audit is for: 02 and 10 misread so that 10 = 01 - 02 holds. 02 is
        settled to its misreading; 10 then holds one way with each figure, so stays open."""
        v = b02(_02=170, _10=830)
        got = settle_statement("2026", "B02", sides(v, {"02", "10"}), {"02": 100, "10": 900})
        self.assertEqual(got, {"02": 170})

    def test_an_agreed_line_is_never_settled(self):
        got = settle_statement("2026", "B02", sides(b02()), {"02": 170})
        self.assertEqual(got, {})


class KeyOf(unittest.TestCase):
    def test_side_with_no_column_or_code_has_no_key(self):
        c = {"statement": "B02", "code": "02", "base": {"sha256": "a", "column": 0},
             "later": {"sha256": "b", "column": None}}
        self.assertEqual(key_of(c, "base"), ("a", "B02", 0, "02"))
        self.assertIsNone(key_of(c, "later"))
        c["base"]["code"] = None                          # the older form has no such line
        self.assertIsNone(key_of(c, "base"))


if __name__ == "__main__":
    unittest.main()
