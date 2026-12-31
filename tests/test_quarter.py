"""A quarter's number not read in a merged heading: read again on its crop (read_pdf.quarter_read,
quarter_look), or worked out from the rest of the filing (fs_rows.quarter_clues, filing_quarter,
fill_masked), on invented lines and stub readers. Run: .venv/bin/python -I -m unittest discover tests"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
from fs_rows import fill_masked, filing_quarter, quarter_clues, statements_of  # noqa: E402
from read_pdf import quarter_look, quarter_read  # noqa: E402


class SecondRead(unittest.TestCase):
    def test_both_reads_give_the_quarter(self):
        for line, reads, want in (
                ("Quý [?]", ("Quý 1", "QUY 1"), "Quý 1"),
                ("QUÝ[?]", ("Quý III", "Quy III"), "QUÝ III"),
                ("Quý [?]", ("Quý 02", "Quý 02"), "Quý 02"),
                ("Quý [?]", ("Quý 2/2001", "Quý 2 / 2001"), "Quý 2/2001"),
                ("Quý [?]", ("Quý I.2001", "Quý I.2001"), "Quý I.2001"),
                ("QUÝ [?] NĂM [?]", ("Quý 4 Năm 2001", "QUY 4 NAM 2001"), "QUÝ 4 NĂM 2001"),
                ("Quý [?]/[?]", ("Quý 4/2001", "Quý 4/2001"), "Quý 4/2001"),
                ("Quý [?] năm 2001", ("Quý 4 năm 2001", "Quý 4 năm 2001"), "Quý 4 năm 2001")):
            with self.subTest(line=line, reads=reads):
                self.assertEqual(quarter_read(line, reads), want)

    def test_anything_else_leaves_it_unread(self):
        for line, reads in (
                ("Quý [?]", ("Quý 1", "Quý 2")),
                ("Quý [?]", ("Quý 1", "Quý I")),                        # not the same form
                ("Quý [?]", ("Quý 1", "Quý")),
                ("Quý [?]", ("Quý 5", "Quý 5")),
                ("Quý [?]", ("Quý 11", "Quý 11")),
                ("Quý [?]", ("Quý 1V", "Quý 1V")),
                ("Quý [?]", ("Quý 1 Ví Dụ", "Quý 1 Ví Dụ")),
                ("Quý [?]", ("Quý 1 2001", "Quý 1 2001")),
                ("Quý [?]", ("Quý 1 năm 2001", "Quý 1 năm 2001")),      # a year the line does not show
                ("Quý [?] năm [?]", ("Quý 1", "Quý 1")),                # the year is printed
                ("Quý [?] năm [?]", ("Quý 1/2001", "Quý 1/2001")),
                ("Quý [?]/[?]", ("Quý 1/2001", "Quý 1/2000")),
                ("Quý [?] năm 2001", ("Quý 1 năm 2000", "Quý 1 năm 2000")),
                ("Tháng [?]", ("Quý 1", "Quý 1"))):
            with self.subTest(line=line, reads=reads):
                self.assertIsNone(quarter_read(line, reads))


class Stub:
    def __init__(self, *reads):
        self.reads, self.seen = reads, []

    def heading(self, png, box):
        self.seen.append(box)
        return self.reads


COLS = (1700, 2100, 2500, 2900)


def ln(text, x0, x1, y, sure=True):
    return {"text": text, "box": [x0, y - 25, x1, y + 25], "sure": sure}


def income(n, merged="Quý [?]", titles=("Quý 2 năm 2001", "Cho kỳ kế toán kết thúc ngày 30 tháng 6 năm 2001"),
           sure=False, beside="Lũy kế", codes=("01", "02", "10", "11", "20")):
    lines = [ln("BÁO CÁO KẾT QUẢ HOẠT ĐỘNG KINH DOANH", 700, 1800, 200)]
    lines += [ln(t, 700, 1800, 280 + 60 * i) for i, t in enumerate(titles)]
    lines += [ln(merged, 1700, 1900, 560, sure), ln(beside, 2500, 2700, 560)]
    lines += [ln(t, x - 200, x, 640) for t, x in zip(("Năm nay", "Năm trước") * 2, COLS)]
    for i, c in enumerate(codes):
        y = 800 + 80 * i
        lines += [ln(c, 370, 420, y), ln("Doanh thu", 450, 700, y)]
        lines += [ln("1.234.567", x - 250, x, y) for x in COLS]
    return {"page": n, "kind": "read", "key": f"k{n}", "lines": lines}


def found(*pages):
    (s,) = statements_of({"pages": list(pages)})
    return [(c["merged_headings"][:2], c["merged_how"][:2]) for c in s["columns"]]


FILLED = (["Quý 2", "Quý 2"], ["filing", "filing"])
UNREAD = (["Quý [?]", "Quý [?]"], ["unread", "unread"])


class Mistyped(unittest.TestCase):
    def test_1v_is_the_fourth_quarter(self):
        for printed, want in (("Quý 1V", "Quý IV"), ("QUÝ 1V", "QUÝ IV"), ("Quý 1v", "Quý iv"),
                              ("Quý 1", "Quý 1"), ("Quý 1 VND", "Quý 1 VND"), ("Quý 11", "Quý 11")):
            with self.subTest(printed):
                self.assertEqual(found(income(1, merged=printed, sure=True, titles=())),
                                 [([want] * 2, ["read"] * 2)])

    def test_a_slash_for_the_first_quarter(self):
        for line, want in (("Quý /", "Quý I"), ("QUÝ /", "QUÝ I"), ("Quý / năm 2001", "Quý I năm 2001"),
                           ("Quý /- Năm nay", "Quý I- Năm nay"), ("Quý / - Năm nay", "Quý I - Năm nay"),
                           ("Quý /2001", "Quý /2001"), ("Quý / 2001", "Quý / 2001"),
                           ("Quý 2/2001", "Quý 2/2001"), ("Quý 2 / năm 2001", "Quý 2 / năm 2001"),
                           ("Số cuối quý/ Quarter-end", "Số cuối quý/ Quarter-end"),
                           ("Số cuối quý/", "Số cuối quý/"), ("Quý / Quarter", "Quý / Quarter"),
                           ("Lũy kế đến cuối Quý / - Năm nay", "Lũy kế đến cuối Quý I - Năm nay"),
                           # here the slash is an "or"
                           ("Số cuối quý /", "Số cuối quý /"), ("Số cuối quý / năm", "Số cuối quý / năm"),
                           ("Lũy kế đến cuối quý / năm nay", "Lũy kế đến cuối quý / năm nay"),
                           ("Quý / Năm", "Quý / Năm")):
            with self.subTest(line):
                ((merged, how),) = found(income(1, merged=line, sure=True, titles=()))
                # the earlier column may not get a line with a year
                self.assertEqual((merged[0], how[0]), (want, "read"))

    def test_a_slash_in_a_columns_own_heading(self):
        page = income(1, merged="Quý 1", sure=True, titles=())
        for x in page["lines"]:
            if x["text"] == "Năm nay":
                x["text"] = "Quý / năm 2001"
        (s,) = statements_of({"pages": [page]})
        self.assertEqual(s["columns"][0]["headings"][0], "Quý I năm 2001")


class FromTheFiling(unittest.TestCase):
    def test_named_in_the_title_and_its_last_day_given(self):
        self.assertEqual(found(income(1)), [FILLED])

    def test_one_clue_is_not_enough(self):
        for titles in (("Quý 2 năm 2001",), ("Cho kỳ kế toán kết thúc ngày 30/06/2001",), (),
                       ("Quý 2 năm 2001", "Quý 2/2001")):
            with self.subTest(titles):
                self.assertEqual(found(income(1, titles=titles)), [UNREAD])

    def test_what_a_line_says(self):
        for line, named, ends in (
                ("Quý 2", set(), set()),                                # a column's heading
                ("Báo cáo tài chính quý II", {2}, set()),
                ("QUÝ IV/2001", {4}, set()),
                ("Quỹ 2 năm 2001", set(), set()),                       # a fund
                ("Quý 2 năm 2001 so với quý 1 năm 2001", set(), set()),
                ("Tại ngày 31 tháng 3 năm 2001", set(), {1}),
                ("Từ ngày 01/07/2001 đến ngày 30/09/2001", set(), {3}),
                ("Cho kỳ kết thúc ngày 31/12/2001", set(), {4}),
                ("Tại ngày 31/05/2001", set(), set()),                  # no quarter's end
                ("Tại ngày đầu năm 01/01/2001 đến 30/06/2001", set(), set()),
                ("Ngày 30/06/2001", set(), set())):
            with self.subTest(line):
                clue = quarter_clues([(line, True)])
                self.assertEqual((clue["named"], clue["ends"]), (named, ends))

    def test_a_year_not_read_is_not_worked_out(self):
        # nor is the heading put over the year before: it is dated
        self.assertEqual(found(income(1, merged="Quý [?] năm [?]")),
                         [(["Quý [?] năm [?]", ""], ["unread", ""])])

    def test_clues_that_differ(self):
        end = "Cho kỳ kế toán kết thúc ngày 30/06/2001"
        for titles in (("Quý 1 năm 2001", end),
                       ("Quý 2 năm 2001", end, "Quý 1/2001"),
                       ("Quý 2 năm 2001", end, "Tại ngày 31/03/2001")):
            with self.subTest(titles):
                self.assertEqual(found(income(1, titles=titles)), [UNREAD])

    def test_an_unsure_line_is_no_clue(self):
        page = income(1)
        page["lines"][1]["sure"] = False
        self.assertEqual(found(page), [UNREAD])

    def test_a_financial_year_of_its_own(self):
        end = "Cho kỳ kế toán kết thúc ngày 30/06/2001"
        for year in ("Niên độ tài chính 2001 - 2002", "Năm tài chính từ ngày 01/04/2001",
                     "Cho năm tài chính kết thúc ngày 30/09/2001"):
            with self.subTest(year):
                self.assertTrue(quarter_clues([("Quý 2 năm 2001", True), (end, True), (year, False)])["fiscal"])
                self.assertEqual(found(income(1, titles=("Quý 2 năm 2001", end, year))), [UNREAD])

    def test_a_year_beside_the_columns_that_the_titles_do_not_give(self):
        page = income(1)
        for line in page["lines"]:
            if line["text"] == "Năm nay":
                line["text"] = "Năm 2005"
        self.assertEqual(found(page), [UNREAD])

    def test_another_quarter_over_the_columns(self):
        self.assertEqual(found(income(1, beside="Quý 1")), [UNREAD])
        self.assertEqual(found(income(1, beside="Quý trước")), [UNREAD])

    def test_the_title_on_the_statement_s_first_page(self):
        later = income(2, titles=(), codes=("21", "22", "30", "31", "40"))
        self.assertEqual(found(income(1, sure=True, merged="Quý này"), later)[1], FILLED)

    def test_the_title_on_another_statement_of_the_report(self):
        flow = income(2, titles=(), codes=("21", "22", "30", "31", "40"))
        flow["lines"][0]["text"] = "BÁO CÁO LƯU CHUYỂN TIỀN TỆ"
        first, second = statements_of({"pages": [income(1, sure=True, merged="Quý này"), flow]})
        self.assertNotEqual(first["statement"], second["statement"])
        self.assertEqual(second["columns"][0]["merged_headings"][:2], ["Quý 2", "Quý 2"])

    def test_another_report_bound_with_it_is_no_part_of_the_clues(self):
        other = income(3, titles=("Quý 1 năm 2001", "Tại ngày 31/03/2001"), merged="Quý này", sure=True)
        out = statements_of({"pages": [income(1), other]})
        self.assertEqual([s["columns"][0]["merged_headings"][0] for s in out], ["Quý 2", "Quý này"])


def columns(*pages):
    out = [{"x": COLS[:len(m)], "headings": list(o), "merged_headings": list(m),
            "sure": [True] * len(m), "merged_sure": ["[?]" not in h for h in m]} for m, o in pages]
    fill_masked(out, clues)
    return [(c["merged_headings"], c["merged_how"]) for c in out]


clues = None
OWN = ["Năm nay", "Năm trước"]


class FromAnotherPage(unittest.TestCase):
    def setUp(self):
        global clues
        clues = None

    def test_taken_and_marked(self):
        self.assertEqual(columns((["Quý [?]"] * 2, OWN), (["Quý 2"] * 2, OWN)),
                         [FILLED, (["Quý 2"] * 2, ["read"] * 2)])

    def test_pages_that_differ(self):
        self.assertEqual(columns((["Quý [?]"] * 2, OWN), (["Quý 2"] * 2, OWN), (["Quý 3"] * 2, OWN))[0], UNREAD)

    def test_titles_that_name_another_quarter(self):
        global clues
        for found_ in ({"named": {1}, "ends": set()}, {"named": set(), "ends": {1}}):
            with self.subTest(found_):
                clues = {**found_, "years": set(), "fiscal": False}
                self.assertEqual(columns((["Quý [?]"] * 2, OWN), (["Quý 2"] * 2, OWN))[0], UNREAD)

    def test_no_merged_heading_has_no_mark(self):
        self.assertEqual(columns((["", ""], OWN)), [(["", ""], ["", ""])])

    def test_more_than_one_heading_left_unread_on_a_page(self):
        clue = {"named": {2}, "ends": {2}, "years": {2001}, "fiscal": False}
        page = {"headings": ["Năm 2001", "Năm 2000"] * 2, "merged_headings": ["Quý [?]"] * 4}
        self.assertIsNone(filing_quarter(clue, [page]))


class Look(unittest.TestCase):
    def pages(self, **kw):
        return [income(1, **kw)]

    def run_look(self, pages, reads):
        stub = Stub(*reads)
        with tempfile.TemporaryDirectory() as tmp:
            return quarter_look(pages, tmp, stub), stub.seen

    def merged(self, pages):
        return [ln_ for ln_ in pages[0]["lines"] if ln_["text"].startswith("Quý")
                and ln_["box"][1] == 535]

    def test_read_again_and_stands(self):
        pages = self.pages()
        self.assertEqual(self.run_look(pages, ("Quý 2", "Quý 2")), (1, [[1700, 535, 1900, 585]]))
        (line,) = self.merged(pages)
        self.assertEqual((line["text"], line["sure"], line["look"]), ("Quý 2", True, "quarter"))
        self.assertEqual(found(*pages), [(["Quý 2", "Quý 2"], ["read", "read"])])

    def test_reads_that_differ_leave_the_line(self):
        pages = self.pages()
        self.assertEqual(self.run_look(pages, ("Quý 2", "Quý 3"))[0], 0)
        self.assertEqual(self.merged(pages)[0]["text"], "Quý [?]")

    def test_only_a_merged_heading_is_read(self):
        pages = self.pages(merged="Quý 2", sure=True)
        for line in pages[0]["lines"]:
            if line["text"] == "Năm nay":                               # a column's own heading
                line.update(text="Quý [?]", sure=False)
        self.assertEqual(self.run_look(pages, ("Quý 2", "Quý 2")), (0, []))


if __name__ == "__main__":
    unittest.main()
