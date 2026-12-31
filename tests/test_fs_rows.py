"""Figures placed in rows, on invented page lines. Run: .venv/bin/python -I -m unittest discover tests"""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
from fs_rows import (dated, fill_masked, headings_of, latest, sums_fail, older_numbering, owners, printed_twice,  # noqa: E402
                     rows_of, spaced_amounts, split_amounts, split_codes, statements_of, title_of)

H = 50                       # a line's height at 300 dpi
COLS = [1700.0, 2100.0]      # the value columns' right edges


def ln(text, x0, x1, y):
    return {"text": text, "box": [x0, y - H // 2, x1, y + H // 2], "sure": True}


def code(c, y):
    return ln(c, 370, 420, y)


def label(t, y):
    return ln(t, 450, 450 + 20 * len(t), y)


def figs(y, a="1.234.567", b="7.654.321"):
    return [ln(a, 1450, 1700, y), ln(b, 1850, 2100, y)]


def placed(lines, codes):
    return {(k, c["text"]) for k, _, c in owners(lines, COLS, codes)}


class Orphans(unittest.TestCase):
    def test_label_wrapped_onto_an_abbreviation(self):
        # 60's label runs onto a second line in capitals; its figures sit beside that line
        codes = [code("52", 1000), code("60", 1100), code("61", 1300)]
        lines = codes + [label("Chi phí thuế hoãn lại", 1000), *figs(1000),
                         label("Lợi nhuận sau thuế", 1100), label("TNDN", 1160), *figs(1160),
                         label("Lợi nhuận của cổ đông", 1300), *figs(1300)]
        self.assertEqual(placed(lines, codes),
                         {(0, "52"), (1, "52"), (0, "60"), (1, "60"), (0, "61"), (1, "61")})

    def test_tall_cell_with_its_code_at_the_bottom(self):
        codes = [code("02", 1000), code("10", 1200), code("11", 1260)]
        lines = codes + [label("Các khoản giảm trừ", 1000), *figs(1000),
                         label("Doanh thu thuần (10", 1120), label("= 01 - 02)", 1160),
                         *figs(1120), label("Giá vốn hàng bán", 1260), *figs(1260)]
        self.assertIn((0, "10"), placed(lines, codes))
        self.assertIn((1, "10"), placed(lines, codes))

    def test_unread_code_does_not_hand_its_figures_to_a_neighbour(self):
        # 10's code was not read and 02's dashes were not either: 02 looks free, but the
        # figures sit beside a label starting a new item, so they go nowhere
        codes = [code("01", 1000), code("02", 1090), code("11", 1270)]
        lines = codes + [label("1. Doanh thu bán hàng", 1000), *figs(1000),
                         label("2. Các khoản giảm trừ", 1090),
                         label("3. Doanh thu thuần", 1170), *figs(1170),
                         label("4. Giá vốn hàng bán", 1270), *figs(1270)]
        self.assertFalse({c for _, c in placed(lines, codes)} & {"02"})

    def test_two_free_codes_get_nothing(self):
        # rows with figures of their own first, so the columns' skew is measured as none
        codes = [code("19", 800), code("20", 900), code("21", 1000), code("22", 1200)]
        lines = codes + [label("Tiền thu khác", 800), *figs(800), label("Tiền chi khác", 900),
                         *figs(900), label("Tiền chi mua sắm", 1000), label("TSCĐ", 1100),
                         *figs(1100), label("Tiền thu thanh lý", 1200)]
        self.assertEqual({c for _, c in placed(lines, codes)}, {"19", "20"})


    def test_continuation_in_capitals_under_the_label_text(self):
        # the page's last code: its label's second line starts in capitals, under the
        # label's text past the item's number, and the figures sit beside that line
        codes = [code("161", 1000), code("162", 1100), code("163", 1200)]
        lines = codes + [label("1. Chi phí trả trước", 1000), *figs(1000),
                         label("2. Thuế được khấu trừ", 1100), *figs(1100),
                         ln("3.", 450, 490, 1200), ln("Thuế và các khoản phải thu", 520, 1000, 1200),
                         ln("Nhà nước", 522, 700, 1250), *figs(1250)]
        self.assertEqual({k for k, c in placed(lines, codes) if c == "163"}, {0, 1})

    def test_code_on_the_label_last_line_figures_on_its_first(self):
        # the item's number and the code stand by the label's last line ("hạn"), the
        # figures by its first
        codes = [code("253", 1000), code("254", 1160), code("255", 1260)]
        lines = codes + [label("3. Đầu tư khác", 1000), *figs(1000),
                         label("Dự phòng đầu tư tài chính dài", 1100), *figs(1100),
                         ln("4.", 450, 490, 1160), ln("hạn", 520, 600, 1160),
                         label("5. Đầu tư nắm giữ", 1260), *figs(1260)]
        self.assertEqual({k for k, c in placed(lines, codes) if c == "254"}, {0, 1})

    def test_two_such_rows_one_under_the_other(self):
        # the second's figures stand between two free codes until the first has its own
        codes = [code("253", 1000), code("254", 1160), code("255", 1320), code("256", 1420)]
        lines = codes + [label("3. Đầu tư khác", 1000), *figs(1000),
                         label("Dự phòng đầu tư tài chính dài", 1100), *figs(1100),
                         ln("4.", 450, 490, 1160), ln("hạn", 520, 600, 1160),
                         label("Dự phòng đầu tư khác dài", 1260), *figs(1260),
                         ln("5.", 450, 490, 1320), ln("hạn", 520, 600, 1320),
                         label("6. Đầu tư nắm giữ", 1420), *figs(1420)]
        got = placed(lines, codes)
        self.assertEqual({k for k, c in got if c == "254"}, {0, 1})
        self.assertEqual({k for k, c in got if c == "255"}, {0, 1})
        by = {(k, c["text"]): f["box"][1] for k, f, c in owners(lines, COLS, codes)}
        self.assertEqual((by[0, "254"], by[0, "255"]), (1100 - H // 2, 1260 - H // 2))

    def test_total_in_capitals_below_a_continuation_gets_nothing(self):
        # figures beside a sub-row's lower-case line do not belong to the total below,
        # whose own figures were not read
        codes = [code("420", 900), code("421", 1000), code("440", 1160)]
        lines = codes + [label("Quỹ khác", 900), *figs(900),
                         label("- Lợi nhuận chưa phân phối", 1000), *figs(1000),
                         label("lũy kế đến cuối kỳ trước", 1090), *figs(1090),
                         label("TỔNG NGUỒN VỐN", 1160)]
        self.assertFalse({c for _, c in placed(lines, codes)} & {"440"})

    def test_short_figure_on_a_column_short_note_beside_the_code(self):
        # earnings per share print in 2-3 digits: on a value column they are figures;
        # the note number between the code and the values is not
        codes = [code("50", 900), code("60", 1000), code("70", 1100)]
        lines = codes + [label("Lợi nhuận trước thuế", 900), *figs(900),
                         label("Lợi nhuận sau thuế", 1000), *figs(1000),
                         label("Lãi cơ bản trên cổ phiếu", 1100), ln("34", 1100, 1140, 1100),
                         ln("275", 1640, 1700, 1100), ln("(48)", 2020, 2100, 1100)]
        self.assertEqual({k for k, c in placed(lines, codes) if c == "70"}, {0, 1})

class Codes(unittest.TestCase):
    def test_a_stop_after_a_code_is_trimmed(self):
        out = split_codes([code("11.", 500)])
        self.assertEqual([(o["text"], o.get("trimmed")) for o in out], [("11", True)])

    def test_a_figure_with_a_stop_is_not_a_code(self):
        out = split_codes([ln("1.234", 1450, 1700, 500)])
        self.assertEqual([o["text"] for o in out], ["1.234"])

    def test_a_code_with_its_label_is_split(self):
        out = split_codes([ln("110 I. Tiền", 370, 600, 500)])
        self.assertEqual([o["text"] for o in out], ["110", "I. Tiền"])


def pair(text, x0, x1, y=500):
    return [o["text"] for o in split_amounts([ln(text, x0, x1, y)], COLS)]


class TwoAmounts(unittest.TestCase):
    """Two amounts read as one line, split when each part ends on a neighbouring column."""
    def test_split_on_two_columns(self):
        # 19 chars over 760 px: 40 px each; the first part (9 chars) ends at 1710
        out = split_amounts([ln("1.234.567 7.654.321", 1350, 2110, 500)], COLS)
        self.assertEqual([o["text"] for o in out], ["1.234.567", "7.654.321"])
        self.assertTrue(all(o["split"] for o in out))
        self.assertEqual(out[0]["box"][2], 1710)
        self.assertEqual(out[1]["box"][2], 2110)

    def test_brackets_kept(self):
        self.assertEqual(pair("(1.234.567) (7.654.321)", 1260, 2110), ["(1.234.567)", "(7.654.321)"])

    def test_left_when_the_first_part_is_off_its_column(self):
        # first part ends at 1550: 150 px short of the column
        self.assertEqual(pair("1.234.567 7.654.321", 1190, 2100), ["1.234.567 7.654.321"])

    def test_left_when_the_second_part_is_off_its_column(self):
        # 60 px a char: the first part ends at 1700, the second 200 px past its column
        self.assertEqual(pair("1.234.567 7.654.321", 1160, 2300), ["1.234.567 7.654.321"])

    def test_left_when_the_first_ends_on_the_last_column(self):
        self.assertEqual(pair("1.234.567 7.654.321", 1740, 2480), ["1.234.567 7.654.321"])

    def test_a_dash_beside_an_amount_is_left(self):
        # "- 7.654.321" may be a minus sign
        self.assertEqual(pair("- 7.654.321", 1680, 2100), ["- 7.654.321"])

    def test_short_numbers_are_left(self):
        self.assertEqual(pair("12 345", 1580, 2100), ["12 345"])

    def test_three_parts_are_left(self):
        self.assertEqual(pair("1.234 5.678 9.012", 1400, 2100), ["1.234 5.678 9.012"])

    def test_one_column_is_left(self):
        for cols in ([1700.0], []):
            out = split_amounts([ln("1.234.567 7.654.321", 1350, 2110, 500)], cols)
            self.assertEqual(len(out), 1)

    def test_a_split_pair_fills_its_row(self):
        lines = [code("01", 400), label("Doanh thu", 400), *figs(400),
                 code("10", 500), label("Doanh thu thuần", 500),
                 ln("1.234.567 7.654.321", 1350, 2110, 500),
                 code("11", 600), label("Giá vốn", 600), *figs(600)]
        rows = rows_of(split_amounts(lines, COLS), COLS)
        self.assertEqual([v and v["text"] for v in rows[1]["values"]], ["1.234.567", "7.654.321"])

    def test_statements_split_the_pair(self):
        p = page(3, ["01", "02", "10", "11", "20"], "BÁO CÁO KẾT QUẢ HOẠT ĐỘNG KINH DOANH")
        p["lines"] = [x for x in p["lines"] if not (x["box"][1] < 960 < x["box"][3] and x["box"][0] > 1400)]
        p["lines"].append(ln("2.345.678 8.765.432", 1350, 2110, 960))
        rows = statements_of({"pages": [p]})[0]["rows"]
        self.assertEqual(rows[2]["code"], "10")
        self.assertEqual([v and v["text"] for v in rows[2]["values"]], ["2.345.678", "8.765.432"])


def right_code(c, y):
    return ln(c, 1300, 1350, y)


class CodesRightOfLabels(unittest.TestCase):
    """Codes printed right of their labels; one label read on one line with its code."""
    def lines(self, last):
        out = []
        for i, c in enumerate(["01", "02", "11", "20"]):
            y = 300 + 80 * i
            out += figs(y)
            out += [right_code(c, y), label("Doanh thu", y)] if c != "11" else [last(y)]
        return out

    def test_the_code_is_split_off(self):
        rows = rows_of(self.lines(lambda y: ln("Giá vốn hàng bán 11", 450, 1350, y)), COLS)
        self.assertEqual([r["code"] for r in rows], ["01", "02", "11", "20"])
        self.assertEqual(rows[2]["label"], "Giá vốn hàng bán")
        self.assertIsNotNone(rows[2]["values"][0])

    def test_a_line_ending_short_of_the_codes_keeps_its_number(self):
        rows = rows_of(self.lines(lambda y: ln("Giá vốn hàng bán 11", 450, 1000, y)), COLS)
        self.assertEqual([r["code"] for r in rows], ["01", "02", "20"])


def page(n, codes, title=None):
    """A page of rows, each a code, a label and two figures, under an optional title."""
    lines = [ln(title, 700, 1800, 300)] if title else []
    for i, c in enumerate(codes):
        y = 800 + 80 * i
        lines += [code(c, y), label("Tiền thuần", y)] + figs(y)
    return {"page": n, "lines": lines}


B03 = "BÁO CÁO LƯU CHUYỂN TIỀN TỆ"


class LastTotalsOverleaf(unittest.TestCase):
    """A statement's last totals on a page of their own, with no title."""
    def found(self, overleaf, n=2):
        draft = {"pages": [page(1, ["01", "02", "20", "30", "40"], B03), page(n, overleaf)]}
        return [(s["statement"], s["pages"]) for s in statements_of(draft)]

    def test_codes_carrying_on_join_the_statement(self):
        self.assertEqual(self.found(["50", "60", "70"]), [("B03", [1, 2])])

    def test_codes_starting_over_do_not(self):
        self.assertEqual(self.found(["21", "22", "23"]), [("B03", [1])])

    def test_codes_out_of_order_do_not(self):
        self.assertEqual(self.found(["60", "50", "70"]), [("B03", [1])])

    def test_one_code_does_not(self):
        self.assertEqual(self.found(["50"]), [("B03", [1])])

    def test_a_page_further_on_does_not(self):
        self.assertEqual(self.found(["50", "60", "70"], n=3), [("B03", [1])])

    def test_a_coarse_page_keeps_its_rows_with_no_figure(self):
        # read_pdf.coarse_pages marked page 2: its figures, sure as read, are left empty
        coarse = dict(page(2, ["50", "60", "70"]), coarse="its image is about 70 pixels an inch")
        s, = statements_of({"pages": [page(1, ["01", "02", "20", "30", "40"], B03), coarse]})
        self.assertEqual(s["pages"], [1, 2])
        on = {r["page"]: [v["value"] for v in r["values"]] for r in s["rows"]}
        self.assertEqual(on[1], [1234567, 7654321])
        self.assertEqual(on[2], [None, None])
        self.assertFalse(any(v["sure"] for r in s["rows"] if r["page"] == 2 for v in r["values"]))

    def test_one_stray_number_does_not_stop_them(self):
        # a note's number, read as a code, among the last totals
        self.assertEqual(self.found(["50", "60", "28", "70"]), [("B03", [1, 2])])

    def test_two_stray_numbers_do(self):
        self.assertEqual(self.found(["50", "28", "60", "29"]), [("B03", [1])])

    @mock.patch("fs_rows.sums_fail")            # its figures are the same on every line
    def test_too_few_figures_a_column_take_the_columns_before(self, _):
        # two amounts a column and a line of small figures: under MIN_COL of its own
        overleaf = [x for i, c in enumerate(["50", "60"]) for x in [code(c, 800 + 80 * i), label("Lợi nhuận", 800 + 80 * i)]
                    + figs(800 + 80 * i)] + [code("70", 960), label("Lãi cơ bản trên cổ phiếu", 960),
                                             ln("125", 1640, 1700, 960), ln("98", 2055, 2100, 960)]
        draft = {"pages": [page(1, ["01", "02", "20", "30", "40"], B03), {"page": 2, "lines": overleaf}]}
        s = statements_of(draft)[0]
        self.assertEqual(s["pages"], [1, 2])
        self.assertEqual([(r["code"], [v and v["value"] for v in r["values"]]) for r in s["rows"] if r["page"] == 2],
                         [("50", [1234567, 7654321]), ("60", [1234567, 7654321]), ("70", [125, 98])])

    def overleaf_sized(self, size):
        overleaf = [x for i, c in enumerate(["50", "60"]) for x in [code(c, 800 + 80 * i), label("Lợi nhuận", 800 + 80 * i)]
                    + figs(800 + 80 * i)] + [code("70", 960), label("Lãi cơ bản trên cổ phiếu", 960),
                                             ln("125", 1640, 1700, 960), ln("98", 2055, 2100, 960)]
        draft = {"pages": [{**page(1, ["01", "02", "20", "30", "40"], B03), "size": [2481, 3508]},
                           {"page": 2, "lines": overleaf, "size": size}]}
        s = statements_of(draft)[0]
        return [(r["code"], [v and v["value"] for v in r["values"]]) for r in s["rows"] if r["page"] == 2]

    @mock.patch("fs_rows.sums_fail")
    def test_a_page_scanned_a_few_pixels_shorter_goes_on(self, _):
        # scans of one paper differ by a few pixels: the code column and columns carry over
        self.assertEqual(self.overleaf_sized([2479, 3502]),
                         [("50", [1234567, 7654321]), ("60", [1234567, 7654321]), ("70", [125, 98])])

    def test_a_page_of_another_size_does_not_take_the_code_column(self):
        from fs_rows import same_size
        self.assertTrue(same_size(3508, 3502))
        self.assertFalse(same_size(3508, 3300))         # A4 beside Letter
        self.assertFalse(same_size(3508, 2481))         # a turned page
        self.assertFalse(same_size(None, 3508))

    def test_columns_of_its_own_elsewhere_are_kept(self):
        from fs_rows import carried_columns
        codes = lambda cs: [code(str(c), 800 + 80 * i) for i, c in enumerate(cs)]
        last = [50, 60, 70]
        self.assertEqual(carried_columns([], [1700, 2100], "B03", codes(last)), [1700, 2100])
        self.assertEqual(carried_columns([2110], [1700, 2100], "B03", codes(last)), [1700, 2100])
        self.assertEqual(carried_columns([2500], [1700, 2100], "B03", codes(last)), [2500])            # another place
        self.assertEqual(carried_columns([1300, 1700, 2100], [1700, 2100], "B03", codes(last)), [1300, 1700, 2100])
        self.assertEqual(carried_columns([], [1700, 2100], "B01", codes([430, 431, 440])), [1700, 2100])

    def test_an_annex_of_numbered_branches_keeps_its_own(self):
        from fs_rows import carried_columns
        codes = lambda cs: [code(str(c), 800 + 80 * i) for i, c in enumerate(cs)]
        self.assertEqual(carried_columns([], [1700, 2100], "B03", codes([100, 100, 100, 87, 30])), [])
        self.assertEqual(carried_columns([], [1700, 2100], "B01", codes([262, 135, 52, 247, 18, 26])), [])
        self.assertEqual(carried_columns([], [1700, 2100], "B03", codes([])), [])

    def test_codes_not_after_the_last_read_keep_their_own(self):
        from fs_rows import carried_columns
        codes = lambda cs: [code(str(c), 800 + 80 * i) for i, c in enumerate(cs)]
        self.assertEqual(carried_columns([], [1700, 2100], "B03", codes([50, 60, 70]), 40), [1700, 2100])
        self.assertEqual(carried_columns([], [1700, 2100], "B03", codes([11, 12, 13, 14]), 70), [])
        self.assertEqual(carried_columns([], [1700, 2100], "B02", codes([1, 2, 3, 4]), 60), [])
        self.assertEqual(carried_columns([], [1700, 2100], "B01", codes([430, 431, 440]), 421), [1700, 2100])
        self.assertEqual(carried_columns([], [1700, 2100], "B01", codes([110, 120, 130]), 440), [])

    def test_one_stray_number_among_the_last_codes(self):
        # a note's number beside a code, or the page's number at the foot
        from fs_rows import carried_columns
        codes = lambda cs: [code(str(c), 800 + 80 * i) for i, c in enumerate(cs)]
        self.assertEqual(carried_columns([], [1700, 2100], "B02", codes([60, 70, 28, 71]), 52), [1700, 2100])
        self.assertEqual(carried_columns([], [1700, 2100], "B03", codes([60, 70, 10]), 50), [1700, 2100])
        self.assertEqual(carried_columns([], [1700, 2100], "B03", codes([70, 10]), 50), [])
        self.assertEqual(carried_columns([], [1700, 2100], "B03", codes([60, 70, 10, 12]), 50), [])

    def test_an_annex_numbered_in_b03s_codes_is_not_carried(self):
        # an untitled annex after B03, its items numbered 11 to 16 (B03's codes), two with a
        # figure in B03's second column: too few for a column of its own (MIN_COL)
        lines = [x for i, c in enumerate(["11", "12", "13", "14", "15", "16"])
                 for x in (code(c, 800 + 80 * i), label("Chi nhánh", 800 + 80 * i))]
        lines += [ln("1.234.567", 1850, 2100, 800), ln("7.654.321", 1850, 2100, 880)]
        draft = {"pages": [page(1, ["01", "02", "20", "30", "40", "50", "60", "70"], B03),
                           {"page": 2, "lines": lines}]}
        s = statements_of(draft)[0]
        self.assertEqual([(r["code"], [v and v["value"] for v in r["values"]]) for r in s["rows"] if r["page"] == 2],
                         [])

    def test_small_figures_in_the_columns_are_not_codes(self):
        from fs_rows import carried_columns
        lines = [code("60", 800), code("70", 880), ln("152", 1640, 1700, 880), ln("294", 2040, 2100, 880)]
        self.assertEqual(carried_columns([], [1700, 2100], "B02", lines), [1700, 2100])


def spaced_page(rows, title=None):
    """A page whose figures are grouped by spaces: rows of (code, first figure, second)."""
    lines = [ln(title, 700, 1800, 300)] if title else []
    for i, (c, a, b) in enumerate(rows):
        y = 800 + 80 * i
        lines += [code(c, y), label("Tiền thuần", y),
                  ln(a, 1700 - 28 * len(a), 1700, y), ln(b, 2100 - 28 * len(b), 2100, y)]
    return lines


SPACED = [("110", "1 234 567", "7 654 321"), ("120", "(2 345 678)", "8 765 432"),
          ("130", "3 456 789", "- 9 876 543"), ("140", "45 678", "123 456 789")]


class SpacedAmounts(unittest.TestCase):
    """Figures grouped by spaces, told from codes and from two figures read as one."""
    def texts(self, lines):
        return [x["text"] for x in spaced_amounts(lines) if x.get("spaced")]

    def test_figures_in_columns_right_of_the_codes(self):
        self.assertEqual(self.texts(spaced_page(SPACED)),
                         ["1.234.567", "7.654.321", "(2.345.678)", "8.765.432",
                          "3.456.789", "- 9.876.543", "45.678", "123.456.789"])

    def test_a_statement_of_them_is_read(self):
        draft = {"pages": [{"page": 1, "lines": spaced_page(SPACED, "BẢNG CÂN ĐỐI KẾ TOÁN")}]}
        (s,) = statements_of(draft)
        self.assertEqual([[v and v["value"] for v in r["values"]] for r in s["rows"]],
                         [[1234567, 7654321], [-2345678, 8765432], [3456789, -9876543],
                          [45678, 123456789]])

    def test_codes_read_as_one_line_are_no_figure(self):
        lines = spaced_page(SPACED) + [ln("150 160 170", 300, 420, 1200)]
        self.assertNotIn("150.160.170", self.texts(lines))

    def test_two_figures_read_as_one_are_no_figure(self):
        lines = spaced_page(SPACED) + [code("150", 1200), ln("1 234 567 890", 1450, 2100, 1200)]
        self.assertNotIn("1.234.567.890", self.texts(lines))

    def test_a_figure_off_the_columns_is_left(self):
        lines = spaced_page(SPACED) + [code("150", 1200), ln("1 234 567", 1000, 1250, 1200)]
        self.assertEqual(len(self.texts(lines)), 8)

    def test_a_page_with_no_codes_is_left_as_read(self):
        lines = [x for x in spaced_page(SPACED) if x["text"] not in {"110", "120", "130", "140"}]
        self.assertEqual(self.texts(lines), [])


class Titles(unittest.TestCase):
    def test_a_note_on_items_off_the_balance_sheet_is_not_one(self):
        # in the 2026 form the notes name them "outside the statement of financial position"
        lines = [ln("21. CÁC KHOẢN MỤC NGOÀI BÁO CÁO TÌNH HÌNH TÀI CHÍNH", 300, 2000, 500)]
        self.assertIsNone(title_of(lines, 3508))

    def test_the_balance_sheet_in_the_2026_form(self):
        lines = [ln("BÁO CÁO TÌNH HÌNH TÀI CHÍNH", 700, 1800, 300)]
        self.assertEqual(title_of(lines, 3508)[0], "B01")

    def test_income_statement_of_production_and_business(self):
        for t in ("BÁO CÁO KẾT QUẢ SẢN XUẤT KINH DOANH", "KẾT QUẢ HOẠT ĐỘNG SẢN XUẤT KINH DOANH"):
            self.assertEqual(title_of([ln(t, 600, 1900, 300)], 3508)[0], "B02", t)

    def test_a_title_read_a_letter_off(self):
        for t, k in (("DN - BẢNG CÂN ĐỐI KIẾ TOÁN", "B01"), ("BÁO CÁO LƯU CHUYỂN TIỀN TIỆ", "B03"),
                     ("BÁO CÁO KIẾT QUẢ HOẠT ĐỘNG KINIH DOANH", "B02")):
            self.assertEqual(title_of([ln(t, 600, 1900, 300)], 3508)[0], k, t)

    def test_too_far_off_is_no_title(self):
        for t in ("BẢNG CÂN ĐỐI KẾ TOOÁNN",         # two letters off in one word
                  "BẢNG CẦM ĐỐI KIẾ TOÁN",          # two words off in five
                  "Lưu chuyển tiền tiệ"):          # sentence case is not tried
            self.assertIsNone(title_of([ln(t, 600, 1900, 300)], 3508), t)

    def test_a_note_read_a_letter_off_is_no_title(self):
        lines = [ln("THUYẾT MINH BÁO CÁO LƯU CHUYỂN TIỀN TIỆ", 300, 2000, 300)]
        self.assertIsNone(title_of(lines, 3508))

    def test_a_page_is_its_images_size(self):
        import tempfile
        from PIL import Image
        from fs_rows import size_of
        images = tempfile.mkdtemp()
        Image.new("L", (2481, 3510), 255).save(os.path.join(images, "x-p1.png"))
        junk = [ln("Doanh thu", 300, 900, 900), ln("|", 2470, 2481, 1500)]     # a scan's edge
        self.assertEqual(size_of({"key": "x-p1"}, junk), (3508, 2480))            # the guess: landscape
        self.assertEqual(size_of({"key": "x-p1"}, junk, images), (2481, 3510))
        self.assertEqual(size_of({"key": "x-p2"}, junk, images), (3508, 2480))    # no image: the guess
        self.assertEqual(size_of({"key": "x-p1", "size": [3510, 2481]}, junk, images), (3510, 2481))

    def test_production_costs_in_a_note_are_no_title(self):
        lines = [ln("8. CHI PHÍ SẢN XUẤT KINH DOANH DỞ DANG DÀI HẠN", 300, 2000, 300)]
        self.assertIsNone(title_of(lines, 3508))

    def test_a_title_over_two_lines(self):
        lines = [ln("Báo cáo kết quả hoạt động", 900, 1600, 400),
                 ln("kinh doanh riêng giữa niên độ", 850, 1650, 455)]
        self.assertEqual(title_of(lines, 3508)[0], "B02")

    def test_a_centred_title_beats_a_running_header(self):
        lines = [ln("BÁO CÁO TÌNH HÌNH TÀI CHÍNH", 1700, 2300, 150),     # top right, copied
                 ln("BÁO CÁO LƯU CHUYỂN TIỀN TỆ", 900, 1580, 400)]
        self.assertEqual(title_of(lines, 3508)[0], "B03")

    def test_a_title_to_a_side_stands_alone(self):
        self.assertEqual(title_of([ln("BÁO CÁO TÌNH HÌNH TÀI CHÍNH", 1700, 2300, 150)], 3508)[0], "B01")

    def test_two_lines_far_apart_are_not_joined(self):
        lines = [ln("Báo cáo kết quả hoạt động", 900, 1600, 300),
                 ln("kinh doanh riêng giữa niên độ", 850, 1650, 600)]
        self.assertIsNone(title_of(lines, 3508))

    def test_a_centred_title_on_a_landscape_page_read_as_it_lies(self):
        # no size in the draft; its lines run past a portrait page's width
        title = "Báo cáo kết quả hoạt động kinh doanh"
        draft = {"pages": [{"page": 1, "lines": [ln(title, 1200, 2300, 300)] +
                            [x for i, c in enumerate(["01", "02", "10", "11", "20"])
                             for x in (code(c, 800 + 80 * i), label("Doanh thu", 800 + 80 * i),
                                       ln("1.234.567", 2700, 2950, 800 + 80 * i),
                                       ln("7.654.321", 3100, 3350, 800 + 80 * i))]}]}
        self.assertEqual([s["statement"] for s in statements_of(draft)], ["B02"])

    def test_a_landscape_title_under_a_tall_header(self):
        # a fifth of a landscape page's height (496 px) ends above it; a fifth of its width does not
        lines = [ln("CÔNG TY CỔ PHẦN ABC", 300, 1400, 120), ln("Mẫu số B 03a - DN", 2600, 3200, 300),
                 ln("BÁO CÁO LƯU CHUYỂN TIỀN TỆ", 1450, 2330, 560)]
        self.assertEqual(title_of(lines, 2480, 3508)[0], "B03")

    def test_a_title_under_a_tall_header_above_the_table(self):
        # the band ends at 702 px; the title is under it, the table's codes under the title
        lines = [ln("CÔNG TY CỔ PHẦN ABC", 300, 1400, 380), ln("Mẫu số B 01a - DN", 1700, 2200, 390),
                 ln("BẢNG CÂN ĐỐI KẾ TOÁN GIỮA NIÊN ĐỘ", 700, 1800, 730),
                 code("100", 1300), code("110", 1350)]
        self.assertEqual(title_of(lines, 3508)[0], "B01")

    def test_a_title_under_the_table_start_is_not_one(self):
        lines = [code("01", 500), code("02", 560), ln("BÁO CÁO LƯU CHUYỂN TIỀN TỆ", 800, 1700, 900),
                 code("20", 1300)]
        self.assertIsNone(title_of(lines, 3508))

    def test_cash_flow_title_without_its_last_word(self):
        for y in (300, 760):
            lines = [ln("BÁO CÁO LƯU CHUYỂN TIỀN GIỮA NIÊN ĐỘ", 700, 1800, y),
                     code("01", 1100), code("02", 1160)]
            self.assertEqual(title_of(lines, 3508)[0], "B03", y)

    def test_a_section_heading_over_the_table_is_no_title(self):
        lines = [ln("LƯU CHUYỂN TIỀN TỪ HOẠT ĐỘNG KINH DOANH", 300, 1500, 760),
                 code("01", 830), code("02", 890)]
        self.assertIsNone(title_of(lines, 3508))

    def test_a_note_that_names_a_statement_is_no_title(self):
        t = "THÔNG TIN BỔ SUNG CHO CÁC KHOẢN MỤC TRÌNH BÀY TRONG BÁO CÁO LƯU CHUYỂN TIỀN TỆ"
        for y in (300, 1800):
            lines = [ln(t, 300, 2200, y), code("06", 2000), code("07", 2060)]
            self.assertIsNone(title_of(lines, 3508), y)

    def test_a_sentence_in_a_note_under_the_band_is_no_title(self):
        t = "Báo cáo kết quả kinh doanh bộ phận theo lĩnh vực kinh doanh trong kỳ như sau:"
        lines = [ln(t, 300, 2200, 1500), ln("Chỉ tiêu", 300, 600, 1650), code("01", 1700)]
        self.assertIsNone(title_of(lines, 3508))

    def test_the_second_line_of_a_note_heading_is_no_title(self):
        lines = [ln("THÔNG TIN BỔ SUNG CHO CÁC KHOẢN MỤC TRÌNH BÀY TRONG BÁO CÁO", 400, 2200, 1200),
                 ln("KẾT QUẢ HOẠT ĐỘNG KINH DOANH", 400, 1300, 1255),
                 ln("Doanh thu bán hàng", 400, 1000, 1400), code("01", 1500), code("02", 1560)]
        self.assertIsNone(title_of(lines, 3508))

    def test_a_note_table_named_after_a_statement_is_no_title(self):
        lines = [ln("BẢN THUYẾT MINH BÁO CÁO TÀI CHÍNH RIÊNG GIỮA NIÊN ĐỘ", 500, 2000, 300),
                 ln("BÁO CÁO TÌNH HÌNH TÀI CHÍNH RIÊNG GIỮA NIÊN ĐỘ", 300, 1600, 1100),
                 code("110", 1200), code("120", 1260)]
        self.assertIsNone(title_of(lines, 3508))

    def test_a_title_far_down_a_portrait_page_is_not_one(self):
        lines = [ln("BÁO CÁO LƯU CHUYỂN TIỀN TỆ", 800, 1700, 760)]
        self.assertIsNone(title_of(lines, 3508))


def b02(*lines):
    return [{"code": c, "label": t} for c, t in lines]


class OlderNumbering(unittest.TestCase):
    """An income statement numbered as before the 2014 form."""
    def codes(self, rows):
        older_numbering(rows)
        return [(r["code"], r.get("printed")) for r in rows]

    def test_selling_and_administrative_expenses(self):
        rows = b02(("23", "Trong đó: Chi phí lãi vay"), ("24", "8. Chi phí bán hàng"),
                   ("25", "9. Chi phí quản lý doanh nghiệp"), ("30", "10. Lợi nhuận thuần"))
        self.assertEqual(self.codes(rows), [("23", None), ("25", "24"), ("26", "25"), ("30", None)])

    def test_deductions(self):
        rows = b02(("01", "1. Doanh thu"), ("03", "2. Các khoản giảm trừ"), ("10", "3. Doanh thu thuần"))
        self.assertEqual(self.codes(rows), [("01", None), ("02", "03"), ("10", None)])

    def test_the_2014_form_is_left(self):
        rows = b02(("24", "8. Phần lãi hoặc lỗ trong công ty liên kết"), ("25", "9. Chi phí bán hàng"),
                   ("26", "10. Chi phí quản lý doanh nghiệp"))
        self.assertEqual(self.codes(rows), [("24", None), ("25", None), ("26", None)])

    def test_one_of_the_two_alone_is_left(self):
        # an unreadable label on 25: moving 24 alone would put two lines on 25
        rows = b02(("24", "8. Chi phí bán hàng"), ("25", "[?]"))
        self.assertEqual(self.codes(rows), [("24", None), ("25", None)])



def joined(levels):
    """Each column's merged and own heading as one text."""
    return [" ".join(filter(None, (merged, own))) for own, merged in zip(levels[0], levels[1])]


def headings(*lines):
    rows = [{"values": figs(1000)}]
    return joined(headings_of(list(lines), COLS, 1000, rows))


class Headings(unittest.TestCase):
    def test_centred_over_the_figures(self):
        # ends 110 px short of the column's right edge
        self.assertEqual(headings(ln("Năm nay", 1490, 1590, 900), ln("Năm trước", 1890, 1990, 900)),
                         ["Năm nay", "Năm trước"])

    def test_a_wide_line_that_stops_short_is_not_a_column_s(self):
        self.assertEqual(headings(ln("Tập đoàn Ví Dụ Một Hai", 1300, 1630, 900)), ["", ""])

    def test_circular_title_period_and_form_are_left_out(self):
        for text in ["Ban hành theo Thông tư số 1/2000/TT-", "ngày 2 tháng 3 năm 2001 cua B Tài chính",
                     "(Theo Thông tur só 1)", "BẢNG CÂN ĐỐI KẾ TOÁN (tiếp theo)",
                     "Cho năm tài chính kết thúc ngày 31 tháng 12 năm 2001", "Mẫu số B 01 - DN"]:
            with self.subTest(text):
                self.assertEqual(headings(ln(text, 1100, 1700, 800), ln("Số cuối năm", 1500, 1700, 900))[0],
                                 "Số cuối năm")

    def test_heading_printed_once_over_both_columns_stays(self):
        for text in ["Tại ngày 31 tháng 12 năm", "Cho năm tài chính kết thúc ngày"]:
            with self.subTest(text):
                self.assertEqual(headings(ln(text, 1500, 2100, 850), ln("2001", 1600, 1700, 900))[0],
                                 f"{text} 2001")

    def test_misread_unsure_line_empties_its_column(self):
        bad = {**ln("Năm rìBy", 1500, 1700, 900), "sure": False}
        fine = {**ln("Số đầu năm", 1900, 2100, 900), "sure": False}
        self.assertEqual(headings(ln("Quý 1", 1500, 1700, 800), bad, fine), ["", "Số đầu năm"])

    def test_misread_unit_line_is_left_out_alone(self):
        for text in ["Đơn vị fính: Đổng", "VNLD"]:
            with self.subTest(text):
                unit = {**ln(text, 1500, 1700, 850), "sure": False}
                self.assertEqual(headings(unit, ln("31/12/2001", 1500, 1700, 900))[0], "31/12/2001")

    def test_without_drawn_lines_what_is_over_the_unit_line_is_left_out(self):
        unit = ln("Đơn vị tính: VND", 1750, 2100, 850)
        got = headings(ln("Ví Dụ", 1500, 1700, 800), unit, ln("Năm nay", 1500, 1700, 900),
                       ln("Năm trước", 1900, 2100, 900))
        self.assertEqual(got, ["Năm nay", "Năm trước"])

    def test_letterhead_is_left_out(self):
        for text in ["Công ty Cổ phần Ví Dụ", "Đơn vị: CÔNG TY CÓ PHẦN VÍ DỤ", "Địa chi: số 1 phố Ví Dụ"]:
            with self.subTest(text):
                name = {**ln(text, 1400, 1700, 800), "sure": False}
                self.assertEqual(headings(name, ln("Năm 2001", 1500, 1700, 900))[0], "Năm 2001")

    def test_company_alone_can_head_a_column(self):
        self.assertEqual(headings(ln("Công ty mẹ", 1500, 1700, 900))[0], "Công ty mẹ")

    def test_figure_of_the_first_row_is_no_heading(self):
        for text in ["1.234.567.890", "(12,345)"]:
            with self.subTest(text):
                self.assertEqual(headings(ln("Năm 2001", 1500, 1700, 850), ln(text, 1500, 1700, 960))[0],
                                 "Năm 2001")

    def test_column_number_is_no_heading(self):
        for text in ["4", "(4)"]:
            with self.subTest(text):
                self.assertEqual(headings(ln("Số cuối quý", 1500, 1700, 900), ln(text, 1590, 1610, 960))[0],
                                 "Số cuối quý")

    def test_report_period_and_alternate_spelling_are_heading_words(self):
        for text in ["Kỳ báo cáo", "Số cuối kì", "đến hết quý"]:
            with self.subTest(text):
                self.assertEqual(headings({**ln(text, 1500, 1700, 900), "sure": False})[0], text)

    def test_unread_figure_is_no_heading(self):
        figure = {**ln("[?]", 1450, 1700, 900), "sure": False}
        self.assertEqual(headings(ln("Năm 2001", 1500, 1700, 850), figure)[0], "Năm 2001")


def column_page(*heads, sure=True):
    return {"x": COLS, "headings": list(heads), "sure": [sure] * len(heads),
            "merged_headings": [""] * len(heads), "merged_sure": [True] * len(heads)}


class TwoColumnHeading(unittest.TestCase):
    OWN = ln("Năm nay", 1500, 1600, 920), ln("Năm trước", 1900, 2000, 920)
    # columns of one period, where a dated line taken for theirs would show on both
    PAIR = ln("Quý II", 1500, 1600, 920), ln("Lũy kế", 1900, 2000, 920)

    def both(self, *above, own=None):
        return headings(*above, *(own or self.OWN))

    def test_goes_to_both_columns_before_their_own(self):
        self.assertEqual(self.both(ln("Quý 2", 1720, 1780, 860)), ["Quý 2 Năm nay", "Quý 2 Năm trước"])

    def test_wrapped_with_a_short_second_line(self):
        got = self.both(ln("Lũy kế từ đầu năm đến cuối quý", 1550, 1950, 815), ln("này", 1725, 1775, 865))
        group = "Lũy kế từ đầu năm đến cuối quý này"
        self.assertEqual(got, [f"{group} Năm nay", f"{group} Năm trước"])

    def test_a_year_over_a_quarter_and_the_year_to_date(self):
        own = ln("Quý II", 1500, 1600, 920), ln("Lũy kế", 1900, 2000, 920)
        self.assertEqual(self.both(ln("Năm 2001", 1700, 1800, 860), own=own), ["Năm 2001 Quý II", "Năm 2001 Lũy kế"])

    def test_centred_over_the_figures_or_over_the_own_headings(self):
        own = ln("Năm nay", 1400, 1500, 920), ln("Năm trước", 1800, 1900, 920)
        for x0 in (1620, 1760):
            with self.subTest(x0):
                self.assertEqual(self.both(ln("Quý 2", x0, x0 + 60, 860), own=own),
                                 ["Quý 2 Năm nay", "Quý 2 Năm trước"])
        self.assertEqual(self.both(ln("Quý 2", 1890, 1950, 860), own=own)[0], "Năm nay")

    def test_misread_group_line_empties_both(self):
        for text in ["Ouy 2", "[?]/[?]"]:
            with self.subTest(text):
                got = self.both({**ln(text, 1720, 1780, 860), "sure": False})
                self.assertEqual(got, ["Năm nay", "Năm trước"] if text == "Ouy 2" else ["[?]/[?] Năm nay", "Năm trước"])

    def test_columns_with_whole_headings_of_their_own_are_left(self):
        own = (ln("Từ 01/01/2001", 1500, 1650, 870), ln("đến 31/03/2001", 1500, 1650, 920),
               ln("Từ 01/01/2000", 1900, 2050, 870), ln("đến 31/03/2000", 1900, 2050, 920))
        self.assertEqual(headings(*own), ["Từ 01/01/2001 đến 31/03/2001", "Từ 01/01/2000 đến 31/03/2000"])

    def test_a_line_with_another_beside_it_is_one_column_s(self):
        got = self.both(ln("30/9/2001 (Trình", 1560, 1900, 870), ln("31/12/2000", 1910, 2090, 870), own=self.PAIR)
        self.assertEqual(got, ["30/9/2001 (Trình Quý II", "31/12/2000 Lũy kế"])

    def test_two_headings_read_as_one_line(self):
        got = self.both(ln("Từ 01/01/2001 đến Từ 01/01/2000 đến", 1500, 2050, 860), own=self.PAIR)
        self.assertEqual(got[1], "Lũy kế")

    def test_lines_that_name_no_group(self):
        for name, above in {"unit": ln("Đơn vị tính: VND", 1650, 1900, 860),
                            "unit misread": ln("Đơn vị fính: Đổng", 1650, 1900, 860),
                            "title's period, high up": ln("Quý 2 năm 2001", 1650, 1900, 700),
                            "title's period, off the middle": ln("Quý 2 năm 2001", 1400, 1500, 860),
                            "wider than both columns": ln("Quý 2 năm 2001 của Ví Dụ", 1300, 2200, 860)}.items():
            with self.subTest(name):
                self.assertNotIn(above["text"], self.both(above, own=self.PAIR)[1])

    def test_no_own_heading_over_the_figures(self):
        # a note column's "minh" and a unit under one column are no heading of its own
        for text, x0, x1 in [("minh", 1300, 1400), ("VND", 1500, 1600)]:
            with self.subTest(text):
                got = self.both(ln("1/1/2001", 1720, 1780, 860),
                                own=(ln(text, x0, x1, 920), ln("31/12/2001", 1900, 2000, 920)))
                self.assertNotIn("1/1/2001", got[1])

    def test_own_heading_is_over_the_figures(self):
        # reaches the first column's edge but stands beyond it
        got = self.both(ln("1/1/2001", 1800, 1860, 860),
                        own=(ln("Ví Dụ", 1690, 1790, 920), ln("31/12/2001", 1900, 2000, 920)))
        self.assertNotIn("1/1/2001", got[1])

    def test_a_second_line_is_close_above_the_first(self):
        got = self.both(ln("Ví Dụ", 1725, 1775, 735), ln("Quý 2", 1720, 1780, 860))
        self.assertEqual(got[0], "Quý 2 Năm nay")

    def test_does_not_cross_another_pair(self):
        cols = [1700.0, 2100.0, 2500.0]
        rows = [{"values": [ln("1.000", x - 250, x, 1000) for x in cols]}]
        lines = [ln("Quý 2", 1720, 1780, 860), ln("Lũy kế", 2120, 2180, 830),
                 *(ln("Năm nay", x - 200, x - 100, 920) for x in cols)]
        self.assertEqual(joined(headings_of(lines, cols, 1000, rows)),
                         ["Quý 2 Năm nay", "Quý 2 Năm nay", "Năm nay"])


class OwnOverMerged(unittest.TestCase):
    def test_a_line_above_the_merged_heading_is_not_the_column_s(self):
        got = headings(ln("Ví Dụ", 1500, 1600, 760), ln("Quý 2", 1720, 1780, 860),
                       ln("Năm nay", 1500, 1600, 920), ln("Năm trước", 1900, 2000, 920))
        self.assertEqual(got, ["Quý 2 Năm nay", "Quý 2 Năm trước"])


class SharedDate(unittest.TestCase):
    def over(self, left, right, *shared):
        """Shared lines, top one first, over two columns with these headings of their own."""
        lines = [ln(t, 1700, 1800, 870 - 50 * (len(shared) - 1 - i)) for i, t in enumerate(shared)]
        return headings(*lines, ln(left, 1500, 1600, 920), ln(right, 1900, 2000, 920))

    def assert_current_only(self, left, right, *shared):
        head = " ".join(shared)
        self.assertEqual(self.over(left, right, *shared), [f"{head} {left}", right])

    def assert_both(self, left, right, *shared):
        head = " ".join(shared)
        self.assertEqual(self.over(left, right, *shared), [f"{head} {left}", f"{head} {right}"])

    def test_a_dated_line_is_not_the_earlier_period_s(self):
        for left, right in [("Năm nay", "Năm trước"), ("Kỳ này", "Kỳ trước"), ("Số cuối kỳ", "Số đầu kỳ"),
                            ("Cuối năm", "Đầu năm"), ("Quý III 2001", "Quý III 2000"),
                            ("31/12/2001", "01/01/2001"),
                            ("ngày 30 tháng 6 năm 2001", "ngày 1 tháng 1 năm 2001")]:
            with self.subTest(right):
                self.assert_current_only(left, right, "Quý 1 năm 2001")

    def test_the_earlier_column_can_be_the_first(self):
        for left, right in [("Năm trước", "Năm nay"), ("Năm 2000", "Năm 2001")]:
            with self.subTest(left):
                self.assertEqual(self.over(left, right, "Quý 1 năm 2001"), [left, f"Quý 1 năm 2001 {right}"])

    def test_a_date_without_the_century_or_unread_counts(self):
        for text in ["31/3/01", "Quý 1 năm [?]", "[?]/[?]", "[?]"]:
            with self.subTest(text):
                got = headings({**ln(text, 1700, 1800, 870), "sure": not text.startswith("[")},
                               ln("Năm nay", 1500, 1600, 920), ln("Năm trước", 1900, 2000, 920))
                self.assertEqual(got[1], "Năm trước")

    def test_an_unread_year_of_the_other_column(self):
        self.assert_current_only("Lũy kế 2001", "Lũy kế [?]", "Quý 1 năm 2001")

    def test_a_wrapped_line_goes_as_one(self):
        self.assert_current_only("Năm nay", "Năm trước", "Cho kỳ kế toán", "kết thúc ngày", "31/03/2001")
        self.assert_current_only("NĂM NAY", "NĂM TRƯỚC", "LŨY KẾ ĐẾN", "NGÀY 31/03/2001")

    def test_a_line_of_its_own_under_a_dated_one_stays(self):
        self.assertEqual(self.over("Năm nay", "Năm trước", "Quý 1 năm 2001", "Lũy kế"),
                         ["Quý 1 năm 2001 Lũy kế Năm nay", "Lũy kế Năm trước"])

    def test_stays_shared_without_a_year(self):
        for text in ["Quý 2", "Lũy kế từ đầu năm"]:
            with self.subTest(text):
                self.assert_both("Năm nay", "Năm trước", text)

    def test_stays_shared_over_columns_of_one_period(self):
        for left, right in [("Quý II", "Lũy kế"), ("Số quý này", "Số lũy kế"),
                            ("Số quý này Năm nay", "Số lũy kế Năm nay"),
                            ("Số quý này Năm trước", "Số lũy kế Năm trước"),
                            ("Quý 4", "Lũy kế từ đầu năm"), ("Quý 2", "6 tháng đầu năm")]:
            with self.subTest(right):
                self.assert_both(left, right, "Năm 2001")

    def test_a_title_with_an_unread_year_over_dated_columns(self):
        self.assertEqual(self.over("Quý III 2001", "Quý III 2000", "Quý III năm [?]"),
                         ["Quý III 2001", "Quý III 2000"])

    def test_a_number_waited_for_keeps_its_mark(self):
        mark = {**ln("[?]", 1580, 1620, 960), "sure": False}
        for text in ["Quý II năm", "Quý 2 năm", "ngày 31 tháng 3 năm", "Quý"]:
            with self.subTest(text):
                self.assertEqual(headings(ln(text, 1500, 1700, 900), mark)[0], f"{text} [?]")

    def test_a_mark_under_the_year_that_followed(self):
        mark = {**ln("[?]", 1580, 1620, 960), "sure": False}
        got = headings(ln("Quý IV Năm", 1500, 1700, 850), ln("2001", 1550, 1650, 900), mark)
        self.assertEqual(got[0], "Quý IV Năm 2001")

    def test_the_end_of_a_wrapped_line_alone(self):
        self.assertEqual(headings(ln("này năm trước", 1500, 1700, 900))[0], "")


    def test_the_earlier_period_in_other_words(self):
        for left, right in [("Đầu năm nay", "Đầu năm trước"), ("Số cuối kì", "Số đầu kì"),
                            ("Kỳ này", "Cùng kỳ"), ("Kỳ này", "Cùng kì"), ("Số liệu", "Số so sánh"),
                            ("This year", "Last year")]:
            with self.subTest(right):
                self.assert_current_only(left, right, "Quý 1 năm 2001")

    def test_words_that_name_no_earlier_period(self):
        for left, right in [("Quý II", "Lũy kế đầu năm"), ("Trước kiểm toán", "Sau kiểm toán"),
                            ("Trước khi soát xét", "Sau khi soát xét")]:
            with self.subTest(left):
                self.assert_both(left, right, "Năm 2001")

    def test_short_and_dotted_dates_are_compared(self):
        for left, right in [("31/03/26", "31/12/25"), ("31.03.2026", "31.12.2025"),
                            ("31.03.26", "31.12.25")]:
            with self.subTest(right):
                self.assert_current_only(left, right, "Quý 1 năm 2026")

    def test_short_quarters_and_unread_days_are_dated(self):
        for text in ["Quý 1/26", "Q1/26", "Quý III/26", "31.03.26", "ngày 31/03/[?]"]:
            with self.subTest(text):
                self.assert_current_only("Năm nay", "Năm trước", text)

    def test_numbers_that_are_no_date(self):
        for text in ["1.234.567", "12.11.23.400", "3.2.25.1", "4.1.12.25", "Thông tư 200/TT-BTC", "B 01a-DN", "V.12.25"]:
            with self.subTest(text):
                self.assertFalse(dated(text))
                self.assertIsNone(latest(text))
        self.assertEqual(latest("31.12.25"), (2025, 12, 31))


class RunningHeader(unittest.TestCase):
    """A page's header at its right edge lands on the last column."""
    def page(self, *lines):
        return headings(*lines)

    def left(self, text, y=900):
        return ln(text, 1500, 1600, y)

    def right(self, text, y=900):
        return ln(text, 1900, 2000, y)

    def test_off_the_last_column(self):
        for text in ["Quý 1/2001", "31/03/2001", "Quý 1 năm [?]"]:
            with self.subTest(text):
                self.assertEqual(self.page(self.right(text, 700), self.left("Số cuối kỳ"), self.right("Số đầu năm")),
                                 ["Số cuối kỳ", "Số đầu năm"])

    def test_off_a_column_of_an_earlier_period_that_is_not_last(self):
        for own in ["Năm trước", "Số đầu năm"]:
            with self.subTest(own):
                self.assertEqual(self.page(self.left("Quý 1/2001", 700), self.left(own), self.right("Số cuối kỳ")),
                                 [own, "Số cuối kỳ"])

    def test_off_a_column_whose_own_heading_names_an_earlier_year(self):
        for own in ["Quý 1/2000", "Từ 01/01/2000 đến 31/03/2000"]:
            with self.subTest(own):
                self.assertEqual(self.page(self.left("Quý 1/2001", 700), self.left(own), self.right("Số cuối kỳ")),
                                 [own, "Số cuối kỳ"])

    def test_stays_over_an_own_heading_of_the_same_or_a_later_year(self):
        for own in ["Từ 01/01/2001", "Năm 2002"]:
            with self.subTest(own):
                self.assertEqual(self.page(self.left("Quý 1/2001", 700), self.left(own), self.right("Số cuối kỳ")),
                                 [f"Quý 1/2001 {own}", "Số cuối kỳ"])

    def test_stays_on_a_current_column_that_is_not_last(self):
        self.assertEqual(self.page(self.left("Quý 1/2001", 700), self.left("Năm nay"), self.right("Năm trước")),
                         ["Quý 1/2001 Năm nay", "Năm trước"])

    def test_the_own_date_under_the_header_stays(self):
        got = self.page(self.right("Quý III/2001", 700), self.left("Năm nay", 900), self.right("Năm trước", 860),
                        self.right("Quý III/2000", 910))
        self.assertEqual(got[1], "Năm trước Quý III/2000")

    def test_a_date_that_reaches_down_to_the_others_stays(self):
        for lines in [(self.left("31/03/2001"), self.right("01/01/2001")),
                      (self.left("Năm nay", 850), self.right("Quý III/2001", 850)),
                      (self.left("Năm nay"), self.right("31/12/2000", 850), self.right("Số dư", 900))]:
            with self.subTest(lines[1]["text"]):
                self.assertTrue(self.page(*lines)[1].startswith(lines[1]["text"]))

    def test_a_line_that_says_it_is_earlier_stays(self):
        for text in ["Năm trước (2000)", "Đầu năm 01/01/2001"]:
            with self.subTest(text):
                self.assertEqual(self.page(self.right(text, 700), self.left("Năm nay"))[1], text)

    def test_a_high_line_with_no_date_stays(self):
        self.assertEqual(self.page(self.right("Lũy kế", 700), self.left("Năm nay"), self.right("Năm trước")),
                         ["Năm nay", "Lũy kế Năm trước"])

    def test_a_unit_line_of_another_column_does_not_count(self):
        got = self.page(self.left("Đơn vị tính: VND", 600), self.right("Quý 1/2001", 700),
                        self.left("Số cuối kỳ"), self.right("Số đầu năm"))
        self.assertEqual(got[1], "Số đầu năm")

    def test_alone_on_the_last_column(self):
        self.assertEqual(self.page(self.right("Quý 1/2001", 700)), ["", ""])
        # over the unit line: outside the table, and the unit line heads nothing
        self.assertEqual(self.page(self.right("Quý 1/2001", 700), self.right("Đơn vị tính: VND", 850)), ["", ""])

    def test_alone_but_a_heading(self):
        # "VND" between the columns, on neither, printed right under it
        unit = ln("VND", 1760, 1820, 750)
        for name, lines in [("a unit under it", [ln("Quý 1/2001", 1750, 2100, 700), unit]),
                            ("just above the figures", [self.right("Quý 1/2001", 950)]),
                            ("says it is earlier", [self.right("Năm trước 2000", 700)]),
                            ("from the start", [self.right("Đầu năm 2001", 700)]),
                            ("two lines", [self.right("Lũy kế", 700), self.right("Năm 2001", 800)])]:
            with self.subTest(name):
                self.assertEqual(self.page(*lines)[1], " ".join(x["text"] for x in lines if x is not unit))
        self.assertEqual(self.page(self.left("Quý 1/2001", 700)), ["Quý 1/2001", ""])

    def test_alone_over_the_only_column(self):
        got = joined(headings_of([ln("Quý 1/2001", 1500, 1700, 700)], COLS[:1], 1000, [{"values": figs(1000)[:1]}]))
        self.assertEqual(got, ["Quý 1/2001"])


class HeaderStack(unittest.TestCase):
    """Lines stacked under a line naming the report are the page's header."""
    NAME = ln("Báo cáo tài chính hợp nhất", 1500, 2040, 600)
    START = ln("Cho kỳ báo cáo", 1700, 2040, 645)
    END = ln("kết thúc ngày 31/03/2001", 1500, 2040, 690)
    OWN = ln("Kỳ này", 1500, 1600, 850), ln("Kỳ trước", 1900, 2000, 850)

    def test_a_period_wrapped_under_the_name_heads_nothing(self):
        self.assertEqual(headings(self.NAME, self.START, self.END, *self.OWN), ["Kỳ này", "Kỳ trước"])

    def test_a_clear_space_ends_the_header(self):
        over = ln("Lũy kế", 1500, 2000, 780)
        self.assertEqual(headings(self.NAME, over, *self.OWN), ["Lũy kế Kỳ này", "Lũy kế Kỳ trước"])

    def test_a_line_beside_the_name_is_not_stacked_under_it(self):
        lines = [ln("Báo cáo tài chính", 200, 900, 600), ln("Lũy kế", 1500, 2000, 645),
                 ln("Kỳ này", 1500, 1600, 750), ln("Kỳ trước", 1900, 2000, 750)]
        self.assertEqual(headings(*lines), ["Lũy kế Kỳ này", "Lũy kế Kỳ trước"])

    def test_a_stack_that_reaches_the_figures_is_the_heading(self):
        lines = [ln("BÁO CÁO TÀI CHÍNH", 1500, 2040, 880), ln("Kỳ này", 1500, 1600, 925),
                 ln("Kỳ trước", 1900, 2000, 925)]
        self.assertEqual(headings(*lines), ["Kỳ này", "Kỳ trước"])

    def test_under_a_unit_line_the_stack_is_not_looked_for(self):
        unit = ln("Đơn vị tính: VND", 1750, 2040, 645)
        under = ln("Lũy kế", 1500, 2000, 690)
        own = ln("Kỳ này", 1500, 1600, 790), ln("Kỳ trước", 1900, 2000, 790)
        self.assertEqual(headings(self.NAME, unit, under, *own), ["Lũy kế Kỳ này", "Lũy kế Kỳ trước"])


class SameHeading(unittest.TestCase):
    def filled(self, *heads):
        c = column_page(*heads)
        fill_masked([c])
        return c["headings"]

    def test_both_left_empty(self):
        for heads in [("Số cuối kỳ", "Số cuối kỳ"), ("Số cuối kỳ VND", "Số cuối kỳ"),
                      ("Đơn vị tính: VN Năm trước", "Năm trước")]:
            with self.subTest(heads):
                self.assertEqual(self.filled(*heads), ["", ""])

    def test_different_ones_stay(self):
        self.assertEqual(self.filled("Năm nay VND", "Năm trước VND"), ["Năm nay VND", "Năm trước VND"])

    def test_two_units_alone(self):
        self.assertEqual(self.filled("VND", "VND"), ["", ""])

    def test_masked_years_are_filled_first(self):
        columns = [column_page("Năm [?]", "Năm [?]"), column_page("Năm 2001", "Năm 2000")]
        columns[0]["sure"] = [False, False]
        fill_masked(columns)
        self.assertEqual(columns[0]["headings"], ["Năm 2001", "Năm 2000"])


def two_levels(merged, own):
    return {"x": COLS, "headings": list(own), "sure": [True] * len(own),
            "merged_headings": list(merged), "merged_sure": [True] * len(own)}


class TwoLevelsAlike(unittest.TestCase):
    def filled(self, merged, own):
        c = two_levels(merged, own)
        fill_masked([c])
        return c["merged_headings"], c["headings"]

    def test_told_apart_by_the_merged_heading(self):
        both = ["Quý 2", "Lũy kế"], ["Năm trước", "Năm trước"]
        self.assertEqual(self.filled(*both), both)

    def test_alike_at_both_levels_are_emptied_at_both(self):
        for merged in (["Quý 2", "Quý 2"], ["", ""]):
            with self.subTest(merged):
                self.assertEqual(self.filled(merged, ["Năm trước", "Năm trước VND"]), (["", ""], ["", ""]))

    def test_merged_headings_alone_that_cannot_tell_apart(self):
        self.assertEqual(self.filled(["Quý 2", "Quý 2"], ["", ""]), (["", ""], ["", ""]))

    def test_a_masked_number_is_filled_from_its_own_level(self):
        first = two_levels(["Năm [?]", "Năm [?]"], ["Năm nay", "Năm trước"])
        first["merged_sure"] = [False, False]
        other = two_levels(["Năm 2001", "Năm 2001"], ["Năm nay", "Năm trước"])
        fill_masked([first, other])
        self.assertEqual(first["merged_headings"], ["Năm 2001", "Năm 2001"])
        # the same words as a column's own heading do not fill a merged one
        first = two_levels(["Năm [?]", "Năm [?]"], ["Năm nay", "Năm trước"])
        first["merged_sure"] = [False, False]
        fill_masked([first, two_levels(["", ""], ["Năm 2001", "Năm 2000"])])
        self.assertEqual(first["merged_headings"], ["", ""])


class StrayMarks(unittest.TestCase):
    def test_a_narrow_mark_is_a_column_s_number(self):
        for text in ["[?]", "[?].", "[[?]]"]:
            with self.subTest(text):
                mark = {**ln(text, 1590, 1630, 960), "sure": False}
                self.assertEqual(headings(ln("Số cuối quý", 1500, 1700, 900), mark)[0], "Số cuối quý")

    def test_a_masked_year_stays_to_be_seen(self):
        for name, head, width in [("wide", "Số cuối", 120), ("narrow, under a lone word", "Năm", 40)]:
            with self.subTest(name):
                mark = {**ln("[?]", 1580, 1580 + width, 960), "sure": False}
                self.assertEqual(headings(ln(head, 1500, 1700, 900), mark)[0], f"{head} [?]")

    def test_months_from_are_no_circular(self):
        for text in ["Lũy kế 6 tháng từ đầu năm", "Số lũy kế đến tháng tư"]:
            with self.subTest(text):
                self.assertEqual(headings(ln(text, 1500, 1700, 900))[0], text)

    def test_form_number_with_a_masked_digit(self):
        for text in ["Mu sô B [?]a - DN/HN", "Mu B [?]a-DN"]:
            with self.subTest(text):
                form = {**ln(text, 1400, 1700, 800), "sure": False}
                self.assertEqual(headings(form, ln("31/12/2001", 1500, 1700, 900))[0], "31/12/2001")

    def test_up_to_is_a_heading_word(self):
        text = "Lũy kế từ đầu năm tới cuối quý"
        self.assertEqual(headings({**ln(text, 1500, 1700, 900), "sure": False})[0], text)


class MaskedYear(unittest.TestCase):
    def filled(self, *others):
        columns = [{**column_page("Năm [?] VND", "Số đầu năm"), "sure": [False, True]}, *others]
        fill_masked(columns)
        return columns[0]["headings"][0]

    def test_taken_from_a_page_that_read_it(self):
        self.assertEqual(self.filled(column_page("Năm 2001 VND", "Số đầu năm")), "Năm 2001 VND")

    def test_left_empty(self):
        for name, others in {"no other page": [],
                             "read unsurely": [column_page("Năm 2001 VND", "x", sure=False)],
                             "other words": [column_page("Quý 2001 VND", "x")],
                             "the other column": [column_page("x", "Năm 2001 VND")],
                             "two answers": [column_page("Năm 2001 VND", "x"), column_page("Năm 2002 VND", "x")]}.items():
            with self.subTest(name):
                self.assertEqual(self.filled(*others), "")


class DateIsNoCode(unittest.TestCase):
    def test_heading_keeps_the_day_of_the_month(self):
        pieces = split_codes([ln("31 tháng 12 năm 2001", 1400, 1700, 900)])
        self.assertEqual(headings(*pieces)[0], "31 tháng 12 năm 2001")


if __name__ == "__main__":
    unittest.main()


B01_TITLE, B02_TITLE = "BẢNG CÂN ĐỐI KẾ TOÁN", "BÁO CÁO KẾT QUẢ HOẠT ĐỘNG KINH DOANH"
B02_CODES = ["01", "02", "10", "11", "20", "21", "22", "50", "51", "52", "60"]
B03_CODES = ["01", "02", "03", "04", "05", "08", "09", "10", "11", "12"]
SHARED = ["01", "02", "10", "11", "20", "21", "22"]       # printed by both B02 and B03


def topped(pg, text):
    """The page with a line at its top: a form, or the notes' heading."""
    pg["lines"].insert(0, ln(text, 1700, 2300, 150))
    return pg


class PrintedTwice(unittest.TestCase):
    """A code on two rows of a page, their sure values differing in a column: left unsure."""

    def row(self, code, *values, page=1):
        return {"code": code, "page": page,
                "values": [v if v is None or isinstance(v, dict) else {"value": v, "sure": True}
                           for v in values]}

    def test_differing_values_are_left_unsure(self):
        rows = [self.row("60", 0, 0, 0), self.row("60", -7, 0, 5)]
        printed_twice(rows)
        self.assertEqual([[v["value"] for v in r["values"]] for r in rows],
                         [[None, 0, None], [None, 0, None]])
        self.assertFalse(rows[1]["values"][0]["sure"])

    def test_a_value_beside_an_empty_cell_is_kept(self):
        rows = [self.row("60", None, {"value": None, "sure": False}), self.row("60", -7, 5)]
        printed_twice(rows)
        self.assertEqual([v["value"] for v in rows[1]["values"]], [-7, 5])

    def test_on_two_pages_each_is_kept(self):
        rows = [self.row("60", 0), self.row("60", -7, page=2)]
        printed_twice(rows)
        self.assertEqual([r["values"][0]["value"] for r in rows], [0, -7])

    def test_other_codes_are_kept(self):
        rows = [self.row("52", 0), self.row("60", -7)]
        printed_twice(rows)
        self.assertEqual([r["values"][0]["value"] for r in rows], [0, -7])


class Untitled(unittest.TestCase):
    """A page whose title is not read: its form or its codes say which statement it starts."""
    def found(self, *pages):
        return [(s["statement"], s["pages"]) for s in statements_of({"pages": list(pages)})]

    def b01(self):
        return page(1, ["100", "110", "111", "120", "130", "131"], B01_TITLE)

    def test_income_statement_codes_after_a_balance_sheet(self):
        self.assertEqual(self.found(self.b01(), page(2, B02_CODES)), [("B01", [1]), ("B02", [2])])

    def test_cash_flow_codes_after_an_income_statement(self):
        draft = (page(1, B02_CODES, B02_TITLE), page(2, B03_CODES))
        self.assertEqual(self.found(*draft), [("B02", [1]), ("B03", [2])])

    def test_codes_that_name_neither_are_left_out(self):
        self.assertEqual(self.found(self.b01(), page(2, SHARED)), [("B01", [1])])

    def test_the_form_names_them(self):
        self.assertEqual(self.found(self.b01(), topped(page(2, SHARED), "Mẫu số B 03 - DN")),
                         [("B01", [1]), ("B03", [2])])

    def test_a_form_the_codes_contradict_is_left_out(self):
        self.assertEqual(self.found(self.b01(), topped(page(2, B02_CODES), "Mẫu số B 03 - DN")),
                         [("B01", [1])])

    def test_balance_sheet_codes_after_an_income_statement(self):
        draft = (page(1, B02_CODES, B02_TITLE), page(2, ["100", "110", "111", "120", "130"]))
        self.assertEqual(self.found(*draft), [("B02", [1]), ("B01", [2])])

    def test_its_own_statement_goes_on(self):
        draft = (self.b01(), page(2, ["140", "141", "150", "151", "200"]))
        self.assertEqual(self.found(*draft), [("B01", [1, 2])])

    def test_not_in_the_notes(self):
        notes = topped(page(2, B02_CODES), "THUYẾT MINH BÁO CÁO TÀI CHÍNH")
        # no statement starts there (an untitled page of codes goes on as it always did)
        self.assertEqual([k for k, _ in self.found(self.b01(), notes, page(3, B03_CODES))], ["B01"])


class HeadingAgainstCodes(unittest.TestCase):
    """A page whose heading and codes disagree is left out, and warned of."""
    def found(self, *pages):
        warned = []
        got = [(s["statement"], s["pages"]) for s in statements_of({"pages": list(pages)},
                                                                   warnings=warned)]
        return got, [(w["page"], w["title"], w["codes"]) for w in warned]

    def b01(self):
        return page(1, ["100", "110", "111", "120", "130", "131"], B01_TITLE)

    def test_income_statement_codes_under_a_balance_sheet_title(self):
        got, warned = self.found(self.b01(), page(2, B02_CODES, B01_TITLE))
        self.assertEqual(got, [("B01", [1])])
        self.assertEqual(warned, [(2, "B01", "B02/B03")])

    def test_balance_sheet_codes_under_an_income_statement_title(self):
        got, warned = self.found(page(1, ["100", "110", "111", "120", "130"], B02_TITLE))
        self.assertEqual((got, warned), ([], [(1, "B02", "B01")]))

    def test_income_statement_codes_under_the_notes_heading(self):
        notes = topped(page(2, B02_CODES), "THUYẾT MINH BÁO CÁO TÀI CHÍNH")
        got, warned = self.found(self.b01(), notes)
        self.assertEqual(got, [("B01", [1])])
        self.assertEqual(warned, [(2, "notes", "B02/B03")])

    def test_a_form_line_that_names_another_statement_is_not_enough(self):
        b02 = topped(page(1, B02_CODES, B02_TITLE), "Mẫu số B 03 - DN")
        self.assertEqual(self.found(b02), ([("B02", [1])], []))

    def test_the_title_and_codes_agreeing_warn_of_nothing(self):
        self.assertEqual(self.found(self.b01(), page(2, B02_CODES, B02_TITLE)),
                         ([("B01", [1]), ("B02", [2])], []))

    def test_too_few_codes_tell_nothing(self):
        got, warned = self.found(page(1, ["01", "02", "10"], B01_TITLE))
        self.assertEqual(warned, [])


class UntitledStartingOver(unittest.TestCase):
    """An untitled page that would go on with a statement but whose codes start again."""
    def found(self, *pages):
        warned = []
        got = [(s["statement"], s["pages"]) for s in statements_of({"pages": list(pages)},
                                                                   warnings=warned)]
        return got, [(w["page"], w["title"], w["codes"]) for w in warned]

    def test_codes_shared_by_two_statements_are_left_out_and_warned_of(self):
        # a cash flow's codes that an income statement prints too: which one, unknown
        again = ["01", "02", "10", "11", "20", "21", "22", "30", "40", "50"]
        self.assertEqual(self.found(page(1, B02_CODES, B02_TITLE), page(2, again)),
                         ([("B02", [1])], [(2, "untitled", "start over")]))

    def test_codes_going_on_join_the_statement(self):
        got, warned = self.found(page(1, ["01", "02", "10", "11", "20"], B02_TITLE),
                                 page(2, ["21", "22", "30", "40", "50", "60"]))
        self.assertEqual((got, warned), ([("B02", [1, 2])], []))

    def test_a_titled_statement_printed_again_is_its_own(self):
        got, warned = self.found(page(1, B02_CODES, B02_TITLE), page(2, B02_CODES, B02_TITLE))
        self.assertEqual((got, warned), ([("B02", [1]), ("B02", [2])], []))

    def test_a_balance_sheet_page_printed_again_is_left_out(self):
        codes = ["100", "110", "111", "120", "130", "131"]
        self.assertEqual(self.found(page(1, codes, B01_TITLE), page(2, codes)),
                         ([("B01", [1])], [(2, "untitled", "start over")]))


INCOME = [("01", 1000), ("02", 100), ("10", 900), ("11", 600), ("20", 300), ("21", 50), ("22", 30),
          ("25", 20), ("26", 100), ("30", 200), ("31", 10), ("32", 5), ("40", 5), ("50", 205),
          ("51", 41), ("52", 0), ("60", 164)]


def income(figures):
    return {"statement": "B02", "rows": [{"code": c, "values": [v if v is None else
                                          {"text": str(v), "value": v, "sure": True}]}
                                         for c, v in figures]}


class SumsFail(unittest.TestCase):
    def test_figures_that_add_up_are_kept(self):
        s = income(INCOME)
        sums_fail(s, ("2014",))
        self.assertEqual([r["values"][0]["value"] for r in s["rows"]], [v for _, v in INCOME])
        self.assertNotIn("sums_fail", s)

    def test_figures_a_row_off_are_left_unsure(self):
        # each code beside the figure of the line under it, as when a code column runs a line off
        s = income([(c, v) for (c, _), (_, v) in zip(INCOME, INCOME[1:] + [(None, None)])])
        sums_fail(s, ("2014",))
        self.assertEqual(s["sums_fail"], [0])
        self.assertTrue(all(r["values"][0] is None or (r["values"][0]["value"] is None
                                                        and not r["values"][0]["sure"]) for r in s["rows"]))
        self.assertEqual(s["rows"][0]["values"][0]["text"], "100")   # what was read stays in place

    def test_one_misprinted_total_is_left_alone(self):
        s = income([(c, 165 if c == "60" else v) for c, v in INCOME])
        sums_fail(s, ("2014",))
        self.assertNotIn("sums_fail", s)
        self.assertEqual(s["rows"][-1]["values"][0]["value"], 165)

    def test_every_form_it_may_be_must_fail(self):
        s = income([(c, v) for (c, _), (_, v) in zip(INCOME, INCOME[1:] + [(None, None)])])
        with mock.patch("fs_rows.sums_of", side_effect=lambda form, *a: [] if form == "2026"
                        else [(t, t, "fails") for t in ("10", "20", "30")]):
            sums_fail(s, ("2014", "2026"))
        self.assertNotIn("sums_fail", s)
