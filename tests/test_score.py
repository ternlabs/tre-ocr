"""score: precision with an excused number, and wrong sure numbers on lines the truth
lacks. Invented pages. Run: .venv/bin/python -I -m unittest discover tests"""
import os
import sys
import unittest
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
from records import numbers  # noqa: E402
from score import report, score_page, score_sure  # noqa: E402

TRUTH = "Công ty ghi nhận doanh thu 1.234.567 đồng\nmã số 4821 năm nay"


def page(text, excused=()):
    nums = numbers(text)
    for n in excused:
        nums.remove(n)
    return {"stamp": "no", "text": text, "numbers": nums, "excused": list(excused)}


class Precision(unittest.TestCase):
    def test_excused_copy_does_not_lift_precision_past_one(self):
        # The number is printed twice; one copy was excused (in a seal). The run reads it once.
        t = page("Mã hồ sơ 4821 đã nhận\nDấu: 4821", excused=["4821"])
        c, _ = score_page(t, "Mã hồ sơ 4821 đã nhận", "b")
        r = report(c, "b")
        self.assertLessEqual(r["numbers"]["precision"], 1.0)
        self.assertEqual(c["numbers_read_right"], 1)

    def test_excused_extra_read_is_neither_right_nor_wrong(self):
        t = page("Mã hồ sơ 4821 đã nhận\nDấu: 9157", excused=["9157"])
        c, _ = score_page(t, "Mã hồ sơ 4821 đã nhận\nDấu: 9157", "b")
        self.assertEqual((c["numbers_read"], c["numbers_read_right"]), (1, 1))


class SureOutside(unittest.TestCase):
    def test_wrong_on_a_found_line_is_in_lines(self):
        t = page(TRUTH)
        c = score_sure(t, "Công ty ghi nhận doanh thu 1.234.587 đồng\nmã số 4821 năm nay", [])
        self.assertEqual((c["sure_not_in_truth"], c["sure_not_in_truth_outside"]), (1, 0))

    def test_line_the_truth_lacks_is_outside(self):
        t = page(TRUTH)
        c = score_sure(t, TRUTH + "\nVăn bản được xác thực với mã tài liệu 7305", [])
        self.assertEqual((c["sure_not_in_truth"], c["sure_not_in_truth_outside"]), (1, 1))
        r = report(c + Counter(pages=1, numbers=2), "b")
        self.assertEqual(r["sure"]["wrong_when_sure_in_lines"], 0.0)
        self.assertGreater(r["sure"]["wrong_when_sure"], 0)

    def test_unsure_line_is_not_counted(self):
        t = page(TRUTH)
        c = score_sure(t, TRUTH + "\nghi chú 7305", [2])
        self.assertEqual(c["sure_not_in_truth"], 0)


if __name__ == "__main__":
    unittest.main()
