"""tools/read.py's statements profile: refusals, figures, and the output against its schema."""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import jsonschema  # noqa: E402
import read  # noqa: E402

STATEMENT = "Báo cáo tài chính quý 3 năm 2025"
SYMBOLS = {"AAA": {"organName": "Công ty Cổ phần Nhựa Mẫu"},
           "BBB": {"organName": "Ngân hàng Thương mại Cổ phần Mẫu"},
           "CCC": {"organName": "Công ty Cổ phần Chứng khoán Mẫu"}}


def schema():
    with open(os.path.join(ROOT, "schemas", "fs-read.schema.json"), encoding="utf-8") as fh:
        return json.load(fh)


def cell(text, value):
    return {"text": text, "value": value, "sure": value is not None, "box": [0, 0, 1, 1]}


def row(code, values, page=1, **kw):
    return {"code": code, "code_sure": True, "y": 10.0, "code_box": [0, 0, 1, 1], "label": "Mục " + code,
            "note": None, "values": values, "page": page, **kw}


def found():
    return [{"statement": "B01", "form": "Mẫu số B 01 - DN", "form_2026": False,
             "title": "BẢNG CÂN ĐỐI KẾ TOÁN", "unit": "VND", "pages": [2],
             "columns": [{"page": 2, "x": [400.0, 500.0], "tilt": 0.0, "headings": ["Số cuối kỳ", "Số đầu năm"],
                          "merged_headings": ["", ""], "merged_how": ["", ""]}],
             "rows": [row("110", [cell("1.200", 1200), cell("(30)", -30)], page=2),
                      row("120", [cell("4?0", None), None], page=2, blank=[1]),
                      row("270", [cell("900", 900), cell("800", 800)], page=2, printed="280")]},
            {"statement": "B02", "form": None, "form_2026": None, "title": "KẾT QUẢ HOẠT ĐỘNG KINH DOANH",
             "unit": None, "pages": [3],
             "columns": [{"page": 3, "x": [400.0], "tilt": 0.0, "headings": ["Quý này"], "merged_headings": [""], "merged_how": [""]}],
             "rows": [row("01", [{**cell("50", None), "sure": False}], page=3)], "sums_fail": [0]}]


class Profile(unittest.TestCase):
    def test_a_statement_title(self):
        self.assertEqual(read.profile_of({"title": STATEMENT}), "statements")

    def test_other_titles(self):
        self.assertEqual(read.profile_of({"title": "Nghị quyết HĐQT"}), "disclosures")
        self.assertEqual(read.profile_of({}), "disclosures")


class Refusal(unittest.TestCase):
    def test_a_listed_company_is_read(self):
        self.assertIsNone(read.refusal({"title": STATEMENT, "symbol": "aaa"}, SYMBOLS))

    def test_a_bank_and_a_securities_firm_are_refused(self):
        for s in ("BBB", "CCC"):
            self.assertIn("forms differ", read.refusal({"title": STATEMENT, "symbol": s}, SYMBOLS))

    def test_a_firm_the_name_rule_does_not_find_is_refused(self):
        for s in ("BVH", "PVI", "bmi", "DCV"):
            listed = {s.upper(): {"organName": "Công ty Cổ phần Mẫu"}}
            self.assertIn("forms differ", read.refusal({"title": STATEMENT, "symbol": s}, listed))

    def test_a_company_with_finance_in_its_name_is_read(self):
        listed = {"XYZ": {"organName": "Công ty Cổ phần Đầu tư Tài chính Mẫu",
                          "enOrganName": "Sample Capital Joint Stock Company"}}
        self.assertIsNone(read.refusal({"title": STATEMENT, "symbol": "XYZ"}, listed))

    def test_without_a_symbol_or_listing(self):
        self.assertIn("symbol", read.refusal({"title": STATEMENT}, SYMBOLS))
        self.assertIn("listing", read.refusal({"title": STATEMENT, "symbol": "AAA"}, None))
        self.assertIn("not in the listing", read.refusal({"title": STATEMENT, "symbol": "ZZZ"}, SYMBOLS))

    def test_a_capital_adequacy_report(self):
        self.assertIn("capital-adequacy",
                      read.refusal({"title": "Báo cáo tỷ lệ an toàn tài chính", "symbol": "AAA"}, SYMBOLS))

    def test_disclosures_keep_their_rule(self):
        self.assertIsNone(read.refusal({"title": "Nghị quyết HĐQT"}))
        self.assertIn("no title", read.refusal({"title": " "}))

    def test_a_refusal_loads_no_model(self):
        with tempfile.NamedTemporaryFile(suffix=".pdf") as fh:
            with self.assertRaises(read.Refused):
                read.read_one(fh.name, {"title": STATEMENT, "symbol": "BBB"}, None, SYMBOLS, False)


class Output(unittest.TestCase):
    def setUp(self):
        self.out = read.statements_out(found(), [{"page": 4, "title": "B02", "codes": "B01"}])

    def test_figures(self):
        b01, b02 = self.out["statements"]
        self.assertEqual(b01["rows"][0]["values"], [{"value": 1200, "how": "read"}, {"value": -30, "how": "read"}])
        self.assertEqual(b01["rows"][1]["values"], [{"value": None, "how": "unsure"},
                                                    {"value": None, "how": "looked at, no ink"}])
        self.assertEqual(b01["rows"][2]["printed"], "280")
        self.assertNotIn("printed", b01["rows"][0])
        self.assertEqual(b02["rows"][0]["values"], [{"value": None, "how": "its column's printed sums mostly fail"}])

    def test_a_missing_cell(self):
        r = row("130", [None])
        self.assertEqual(read.figure(None, 0, r, set()), {"value": None, "how": "no figure found"})

    def test_no_boxes_and_its_columns(self):
        b01 = self.out["statements"][0]
        self.assertEqual(b01["columns"], [{"page": 2, "merged_headings": ["", ""], "headings": ["Số cuối kỳ", "Số đầu năm"],
                                           "merged_how": ["", ""]}])
        self.assertNotIn("box", json.dumps(self.out))
        self.assertEqual(self.out["left_out"][0]["page"], 4)

    def test_valid(self):
        r = {**read.head_of({"title": STATEMENT}), "sha256": "0" * 64, "measured": True,
             "notes": read.FS_NOTES, **self.out}
        jsonschema.validate(r, schema())

    def test_a_refusal_and_a_failure_are_valid(self):
        for r in ({**read.head_of({"title": STATEMENT}), "sha256": "0" * 64, "measured": False, "reason": "x"},
                  {**read.head_of({"title": STATEMENT}), "measured": False, "reason": "failed: x"}):
            jsonschema.validate(r, schema())

    def test_a_read_figure_has_a_value(self):
        r = {**read.head_of({"title": STATEMENT}), "sha256": "0" * 64, "measured": True,
             "notes": [], **self.out}
        r["statements"][0]["rows"][0]["values"][0] = {"value": None, "how": "read"}
        with self.assertRaises(jsonschema.ValidationError):
            jsonschema.validate(r, schema())

    def test_measured_needs_its_statements(self):
        with self.assertRaises(jsonschema.ValidationError):
            jsonschema.validate({**read.head_of({"title": STATEMENT}), "measured": True}, schema())


if __name__ == "__main__":
    unittest.main()
