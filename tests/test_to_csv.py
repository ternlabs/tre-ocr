"""to_csv: a statement output as CSV, on invented data.
Run: .venv/bin/python -I -m unittest discover tests"""
import contextlib
import csv
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
from to_csv import main, table  # noqa: E402


def read(value):
    return {"value": value, "how": "read"}


def empty(how="unsure"):
    return {"value": None, "how": how}


def row(code, values, label="Tiền", page=1, **more):
    return {"code": code, "code_sure": True, "label": label, "note": "", "page": page, "values": values, **more}


def statement(rows, columns, kind="B01"):
    return {"statement": kind, "title": "t", "form_printed": None, "unit": "VND",
            "pages": [c["page"] for c in columns], "columns": columns, "rows": rows}


def doc(*statements, **more):
    return {"schema": "urn:schema:fs-read:1", "tool": "0", "profile": "statements", "measured": True,
            "statements": list(statements), **more}


ONE = [{"page": 1, "headings": ["Số cuối kỳ", "Số đầu năm"]}]


class Table(unittest.TestCase):
    def test_null_is_empty_and_zero_is_0(self):
        head, line = table(doc(statement([row("110", [empty("no figure found"), read(0)])], ONE)))
        self.assertEqual(line[head.index("value_1")], "")
        self.assertEqual(line[head.index("how_1")], "no figure found")
        self.assertEqual(line[head.index("value_2")], 0)
        self.assertEqual(line[head.index("how_2")], "read")

    def test_negatives_are_not_touched(self):
        head, line = table(doc(statement([row("223", [read(-1234)])], ONE)))
        self.assertEqual(line[head.index("value_1")], -1234)

    def test_uneven_columns(self):
        head, a, b = table(doc(statement([row("110", [read(1)]), row("111", [read(2), read(3)])], ONE)))
        self.assertEqual(head[-3:], ["heading_2", "value_2", "how_2"])
        self.assertEqual(a[-3:], ["", "", ""])
        self.assertEqual(b[-3:], ["Số đầu năm", 3, "read"])

    def test_headings_are_the_pages_own(self):
        columns = [{"page": 1, "headings": ["A"]}, {"page": 2, "headings": ["B"]}, {"page": 3, "headings": []}]
        rows = [row("01", [read(1)], page=p) for p in (1, 2, 3)]
        head, *lines = table(doc(statement(rows, columns)))
        self.assertEqual([x[head.index("heading_1")] for x in lines], ["A", "B", ""])

    def test_rows_keep_their_order_and_none_is_merged(self):
        a = statement([row("10", [read(1)]), row("10", [read(1)])], ONE, "B02")
        b = statement([row("01", [read(2)])], ONE, "B03")
        lines = table(doc(a, b))[1:]
        self.assertEqual([(x[0], x[2]) for x in lines], [("B02", "10"), ("B02", "10"), ("B03", "01")])

    def test_apostrophe_rule(self):
        for first in ("=", "+", "-", "@", "\t", "\r"):
            label = first + " Nguyên giá"
            head, line = table(doc(statement([row("222", [read(-5)], label=label)],
                                             [{"page": 1, "headings": [first + "h"]}])))
            self.assertEqual(line[head.index("label")], "'" + label)
            self.assertEqual(line[head.index("heading_1")], "'" + first + "h")
            self.assertEqual(line[head.index("value_1")], -5)

    def test_apostrophe_on_code_note_and_printed(self):
        r = row("-1", [read(1)], printed="=2")
        r["note"] = "+V.1"
        head, line = table(doc(statement([r], ONE)))
        self.assertEqual([line[head.index(k)] for k in ("code", "note", "printed")], ["'-1", "'+V.1", "'=2"])

    def test_printed_only_when_a_row_has_it(self):
        self.assertNotIn("printed", table(doc(statement([row("02", [read(1)])], ONE)))[0])
        head, a, b = table(doc(statement([row("02", [read(1)], printed="03"), row("10", [read(1)])], ONE)))
        self.assertEqual(head[2:4], ["code", "printed"])
        self.assertEqual((a[3], b[3]), ("03", ""))

    def test_no_code_no_note(self):
        r = row(None, [read(1)], label=None)
        r["code_sure"], r["note"] = False, None
        head, line = table(doc(statement([r], ONE)))
        self.assertEqual([line[head.index(k)] for k in ("code", "code_sure", "label", "note")],
                         ["", "false", "", ""])


class Files(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name

    def put(self, name, content):
        path = os.path.join(self.tmp, name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(content if isinstance(content, str) else json.dumps(content, ensure_ascii=False))
        return path

    def run_main(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(list(argv))
        return code, err.getvalue()

    def test_bom_quotes_and_commas(self):
        label = 'Phải thu "khác", ngắn hạn\ndòng hai'
        path = self.put("a.json", doc(statement([row("136", [read(7)], label=label)], ONE)))
        self.assertEqual(self.run_main(path)[0], 0)
        with open(os.path.join(self.tmp, "a.csv"), "rb") as fh:
            self.assertTrue(fh.read().startswith(b"\xef\xbb\xbfstatement,page,code,"))
        with open(os.path.join(self.tmp, "a.csv"), encoding="utf-8-sig", newline="") as fh:
            head, line = list(csv.reader(fh))
        self.assertEqual(line[head.index("label")], label)

    def test_out_folder(self):
        path = self.put("a.json", doc(statement([row("110", [read(7)])], ONE)))
        out = os.path.join(self.tmp, "csv")
        self.assertEqual(self.run_main(path, "--out", out)[0], 0)
        self.assertEqual(os.listdir(out), ["a.csv"])

    def test_refusals(self):
        cases = {
            "disclosure": {"schema": "urn:schema:pdf-read:1", "profile": "disclosures", "measured": True},
            "refused": {"schema": "urn:schema:fs-read:1", "profile": "statements", "measured": False,
                        "reason": "symbol not in the listing"},
            "none": doc(),
            "other": {"a": 1},
            "list": [1],
            "broken": doc({"statement": "B01"}),
            "text": "not json",
        }
        for name, content in cases.items():
            with self.subTest(name):
                code, err = self.run_main(self.put(name + ".json", content))
                self.assertEqual(code, 1)
                self.assertIn(name + ".json: ", err)
                self.assertFalse(os.path.exists(os.path.join(self.tmp, name + ".csv")))
        self.assertIn("symbol not in the listing", self.run_main(self.put("refused.json", cases["refused"]))[1])

    def test_one_bad_file_does_not_stop_the_others(self):
        good = self.put("good.json", doc(statement([row("110", [read(7)])], ONE)))
        code, _ = self.run_main(self.put("bad.json", "x"), good)
        self.assertEqual(code, 1)
        self.assertTrue(os.path.exists(os.path.join(self.tmp, "good.csv")))

    def test_unmeasured_with_statements_is_converted_and_says_why(self):
        d = doc(statement([row("110", [read(7)])], ONE), measured=False, reason="read on request")
        code, err = self.run_main(self.put("u.json", d))
        self.assertEqual(code, 0)
        self.assertIn("read on request", err)
        self.assertTrue(os.path.exists(os.path.join(self.tmp, "u.csv")))


if __name__ == "__main__":
    unittest.main()
