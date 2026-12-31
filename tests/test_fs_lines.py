"""The drawn lines of a table (fs_lines) and the two levels of headings read with them, on
small invented pages."""
import os
import sys
import tempfile
import unittest
from unittest import mock

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
from fs_lines import border_top, cell_of, image_of, levelled, rules_of  # noqa: E402
from fs_rows import drop_bare_years, fill_masked, headings_of, size_of, under_headings  # noqa: E402

SIZE = (2400, 1200)
COLS = [1700.0, 2100.0]
LEFTS = [1500.0, 1900.0]
FIRST = 700


def ln(text, x0, x1, y, sure=True):
    return {"text": text, "box": [x0, y, x1, y + 30], "sure": sure}


ROWS = [{"values": [ln("1.000", x - 200, x, FIRST) for x in COLS]}]

# a label cell, then two columns under one merged cell: the middle rule starts lower
ACROSS = [((1300, 300), (2150, 300)), ((1750, 360), (2150, 360)), ((1300, 360), (1750, 360)),
          ((1300, 440), (2150, 440))]
UPRIGHT = [((1300, 300), (1300, 1100)), ((1750, 360), (1750, 1100)), ((2150, 300), (2150, 1100))]
MERGED, OWN = ln("Quý 2", 1700, 1800, 315), (ln("Năm nay", 1500, 1600, 385), ln("Năm trước", 1900, 2000, 385))


def draw(lines, ink=0, scale=1.0):
    im = Image.new("L", (int(SIZE[0] * scale), int(SIZE[1] * scale)), 255)
    d = ImageDraw.Draw(im)
    for a, b in lines:
        d.line([(a[0] * scale, a[1] * scale), (b[0] * scale, b[1] * scale)], fill=ink, width=3)
    return im


def ends(*found):
    """Rules as rules_of gives them, from (x, the top's y, whether a line ends it there)."""
    return [(float(x), float(x), float(y), met) for x, y, met in sorted(found)]


def rules(lines=ACROSS + UPRIGHT, size=SIZE, tilt=0.0, last=None, **kw):
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "p.png")
        draw(lines, **kw).save(path)
        return rules_of(path, size, COLS, FIRST, tilt, last)


class Top(unittest.TestCase):
    def assert_top(self, found, at=300):
        self.assertAlmostEqual(border_top(found, COLS), at, delta=6)

    def test_where_the_rules_meet_a_line(self):
        self.assert_top(rules())

    def test_faint_broken_or_tilted_rules(self):
        self.assert_top(rules(ink=180))
        broken = [((x0, y0), (x1, 500)) for (x0, y0), (x1, _) in UPRIGHT] \
            + [((x, 505), (x, 1100)) for (x, _), _ in UPRIGHT]
        self.assert_top(rules(ACROSS + broken))
        tilted = [((x0 + 6, y0), (x1 - 6, y1)) for (x0, y0), (x1, y1) in UPRIGHT]
        self.assert_top(rules(ACROSS + tilted))

    def test_an_image_at_another_scale(self):
        self.assert_top(rules(scale=0.5))

    def test_an_image_of_another_shape_is_not_used(self):
        self.assertEqual(rules(size=(2400, 1300)), [])

    def test_a_rule_that_runs_into_nothing_shows_no_top(self):
        self.assertIsNone(border_top(rules(UPRIGHT), COLS))

    def test_a_page_box_and_a_letterhead_line_are_not_the_table(self):
        box = [((2250, 20), (2250, 1150)), ((1900, 20), (2250, 20)), ((1100, 100), (2200, 100))]
        self.assert_top(rules(ACROSS + UPRIGHT + box))

    def test_a_row_without_borders_of_its_own_is_climbed_over(self):
        row = [((1300, 600), (2150, 600)), ((1300, 660), (2150, 660))]
        pieces = [((x, y0), (x, y1)) for (x, y0), (_, y1) in UPRIGHT for y0, y1 in ((y0, 600), (660, y1))]
        self.assert_top(rules(ACROSS + row + pieces))
        # a stroke as short as a letter's, over the table, is not a further piece of a rule
        stroke = [((x, 252), (x, 280)) for x in (1300, 1750, 2150)]
        self.assert_top(rules(ACROSS + UPRIGHT + stroke + [((1300, 252), (2150, 252)), ((1300, 280), (2150, 280))]))
        # nor is a line with nothing across its foot
        loose = [((x, 220), (x, 275)) for x in (1300, 1750, 2150)]
        self.assert_top(rules(ACROSS + UPRIGHT + loose + [((1300, 220), (2150, 220))]))
        # nor one that runs into nothing at its upper end
        open_end = [((x, 150), (x, 275)) for x in (1300, 1750, 2150)]
        self.assert_top(rules(ACROSS + UPRIGHT + open_end + [((1300, 275), (2150, 275))]))

    def test_a_turned_page_has_its_own_image(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("p.png", "p-r90.png"):
                Image.new("L", (10, 10)).save(os.path.join(tmp, name))
            self.assertEqual(image_of({"key": "p", "turned": 90}, tmp), os.path.join(tmp, "p-r90.png"))
            self.assertEqual(image_of({"key": "p"}, tmp), os.path.join(tmp, "p.png"))
            self.assertIsNone(image_of({"key": "q"}, tmp))
            self.assertIsNone(image_of({"key": "p"}, None))


    def test_a_box_round_the_page_is_not_the_table_s_top(self):
        for left, right in ((1100, 2250), (1250, 2200)):
            box = [((left, 20), (right, 20)), ((left, 20), (left, 1150)), ((right, 20), (right, 1150)),
                   ((left, 1150), (right, 1150))]
            self.assert_top(rules(ACROSS + UPRIGHT + box))
            self.assertIsNone(border_top(rules(box), COLS))

    def test_the_sides_are_the_nearest_rules_only(self):
        found = ends((1100, 100, True), (1300, 300, True), (1750, 360, True), (2150, 300, True),
                     (2250, 100, True))
        self.assertEqual(border_top(found, COLS), 300)

    def test_a_side_that_ends_far_above_the_columns_rules_is_not_the_table_s(self):
        found = ends((1100, 300, True), (1300, 300, True), (1750, 360, True), (2250, 20, True))
        self.assertEqual(border_top(found, COLS), 300)

    def test_a_side_that_runs_into_nothing_says_nothing(self):
        found = ends((1100, 300, True), (1300, 300, True), (1750, 300, True), (2150, 200, False))
        self.assertEqual(border_top(found, COLS), 300)

    def test_no_top_where_a_side_is_lost_and_a_rule_further_out_goes_on_up(self):
        found = ends((1300, 300, False), (1750, 300, True), (2150, 300, True))
        self.assertEqual(border_top(found, COLS), 300)
        self.assertIsNone(border_top(found + ends((1100, 200, True)), COLS))

    def test_a_top_is_where_a_line_ends_one_rule_and_another_ends_with_it(self):
        self.assertIsNone(border_top(ends((1300, 300, True), (1750, 300, False)), COLS))
        self.assertIsNone(border_top(ends((1300, 360, True), (1750, 300, True)), COLS))
        self.assertIsNone(border_top(ends((1750, 300, True), (1753, 300, True)), COLS))   # one rule
        self.assertIsNone(border_top(ends((1300, 300, True), (2150, 300, True)), COLS))   # none between

    def test_a_column_s_rule_may_stand_a_little_left_of_its_figures_edge(self):
        self.assertEqual(border_top(ends((1300, 300, True), (1690, 300, True)), COLS), 300)

    def test_a_tilted_page_is_read_level(self):
        t = 0.05
        def tilted(x, y):
            return x - t * (y - FIRST), y + t * (x - COLS[0])
        lines = [(tilted(*a), tilted(*b)) for a, b in ACROSS + UPRIGHT]
        self.assert_top(rules(lines, tilt=t))
        self.assertIsNone(border_top(rules(lines), COLS))
        self.assertEqual(levelled([1700, 685, 1900, 715], t, 1700.0, 700.0), [1700, 680, 1900, 710])

    def test_a_short_table(self):
        short = [(a, (b[0], min(b[1], 795))) for a, b in UPRIGHT]
        with mock.patch("fs_lines.pieces", return_value=[]):    # by the figure rows alone
            self.assert_top(rules(ACROSS + short, last=720))
            self.assertIsNone(border_top(rules(ACROSS + short), COLS))
        self.assert_top(rules(ACROSS + short))                  # the heading rows show them

    def test_an_image_that_cannot_be_read_is_no_image(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "p.png")
            draw(ACROSS + UPRIGHT).save(path)
            with open(path, "rb") as f:
                whole = f.read()
            for data in (whole[:len(whole) // 2], b"not a png", b""):
                with open(path, "wb") as f:
                    f.write(data)
                self.assertEqual(rules_of(path, SIZE, COLS, FIRST), [])
            with open(path, "wb") as f:
                f.write(whole)
            with mock.patch.object(Image, "MAX_IMAGE_PIXELS", 100):
                self.assertEqual(rules_of(path, SIZE, COLS, FIRST), [])
                self.assertEqual(size_of({"key": "p"}, [], tmp), size_of({}, []))
            with open(path, "wb") as f:
                f.write(b"not a png")
            self.assertEqual(size_of({"key": "p"}, [], tmp), size_of({}, []))


class PaleRules(unittest.TestCase):
    """Rules pale over the figures and darker in the heading rows."""

    ROWS_END, FOOT = 690, 1100

    def found(self, head=170, body=235, extra=(), lean=0):
        """The rules of the grid drawn with grey head down to the first row and grey body
        below; extra: (lines, grey) drawn after it."""
        upper = [((x + lean, y), (x, self.ROWS_END)) for (x, y), _ in UPRIGHT]
        lower = [((x, self.ROWS_END), (x - lean, self.FOOT)) for (x, _), _ in UPRIGHT]
        im = draw([])
        for lines, grey in [(ACROSS + upper, head), (lower, body), *extra]:
            d = ImageDraw.Draw(im)
            for a, b in lines:
                d.line([a, b], fill=grey, width=3)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "p.png")
            im.save(path)
            return rules_of(path, SIZE, COLS, FIRST)

    def pieces(self, y0, y1, extra=()):
        """The rules of a page with nothing but three short pieces between two lines."""
        lines = [((x, y0), (x, y1)) for x in (1300, 1750, 2150)]
        lines += [((1300, y), (2150, y)) for y in (y0, y1)]
        return self.found(head=255, body=255, extra=[(lines, 170), *extra])

    def assert_top(self, found):
        self.assertAlmostEqual(border_top(found, COLS), 300, delta=6)

    def test_found_by_the_heading_rows_rules(self):
        self.assert_top(self.found())
        self.assert_top(self.found(head=215))
        self.assert_top(self.found(lean=4))

    def test_a_heading_rule_broken_for_a_few_rows(self):
        gaps = [((x - 1, y), (x + 1, y)) for x in (1300, 1750, 2150) for y in (540, 600, 660)]
        self.assert_top(self.found(extra=[(gaps, 255)]))

    def test_pieces_as_short_as_a_letter_are_no_rules(self):
        self.assertIsNone(border_top(self.pieces(625, 690), COLS))
        self.assertAlmostEqual(border_top(self.pieces(560, 690), COLS), 560, delta=6)

    def test_pieces_that_end_far_above_the_figures_are_no_rules(self):
        self.assertIsNone(border_top(self.pieces(465, 580), COLS))

    def test_pieces_among_a_shade_s_dots_are_no_rules(self):
        def dots(*sides):
            return [((x + a, y), (x + b, y)) for x in (1300, 1750, 2150) for a, b in sides
                    for y in range(451, 690, 10)]
        both = dots((-12, -5), (5, 12))
        self.assertIsNone(border_top(self.found(extra=[(both, 100)]), COLS))
        self.assert_top(self.found(extra=[(dots((5, 12)), 100)]))

    def test_not_looked_for_where_the_figure_rows_show_the_top(self):
        stray = [((1900, 540), (1900, 690))], [((1800, 540), (2000, 540))]
        found = self.found(head=0, body=0, extra=[(stray[0] + stray[1], 210)])
        self.assertEqual([round(r[0], -1) for r in found], [1300, 1750, 2150])

    def test_a_rule_the_figure_rows_show_keeps_its_own_end(self):
        lower = [((2150, 600), (2150, 1100)), ((1900, 600), (2150, 600))]
        found = self.found(extra=[([((2150, 300), (2150, 600))], 215), (lower, 0)])
        self.assertEqual([round(r[0], -1) for r in found], [1300, 1750, 2150])
        self.assertAlmostEqual(found[-1][2], 600, delta=6)


class Cell(unittest.TestCase):
    def cell(self, line, found=None):
        found = rules() if found is None else found
        return cell_of(found, COLS, LEFTS, line["box"], 300)

    def test_a_merged_cell_and_a_column_s_own(self):
        self.assertEqual(self.cell(MERGED), [0, 1])
        self.assertEqual([self.cell(x) for x in OWN], [[0], [1]])

    def test_one_far_left_figure_does_not_move_a_column(self):
        found = rules()
        self.assertEqual(cell_of(found, COLS, [1500.0, 1200.0], OWN[0]["box"], 300), [0])

    def test_a_label_s_cell_holds_no_column(self):
        self.assertEqual(self.cell(ln("Chỉ tiêu", 1340, 1440, 315), rules(ACROSS + UPRIGHT + [((1450, 300), (1450, 1100))])),
                         [])

    def test_a_shaded_area_is_no_rule(self):
        shade = [((x, 360), (x, 1100)) for x in range(1500, 1540, 2)]
        self.assertFalse([r for r in rules(ACROSS + UPRIGHT + shade) if 1480 < r[0] < 1560])

    def test_a_line_wider_than_its_cell(self):
        self.assertIsNone(self.cell(ln("Một tiêu đề rộng", 1320, 1850, 385)))

    def test_not_shown(self):
        self.assertIsNone(self.cell(ln("Ví Dụ", 1700, 1800, 200)))                  # above the top
        self.assertIsNone(self.cell(ln("Một tiêu đề rộng", 1100, 2300, 315)))       # wider than any cell
        # the rule between the columns was lost altogether
        self.assertIsNone(self.cell(MERGED, rules(ACROSS + [UPRIGHT[0], UPRIGHT[2]])))
        # a rule that starts lower with no line at its start: its beginning was lost
        lost = [x for x in ACROSS if x[0][1] != 360]
        self.assertIsNone(self.cell(MERGED, rules(lost + UPRIGHT)))


# the rule between the columns stops under the merged cell, above an open row
OPEN = ACROSS + [UPRIGHT[0], UPRIGHT[2], ((1750, 440), (1750, 1100))]


class TwoLevels(unittest.TestCase):
    def read(self, *lines, found=None, tilt=0.0):
        found = rules() if found is None else found
        own, merged = headings_of(list(lines), COLS, FIRST, ROWS, found, tilt)[:2]
        return merged, own

    def test_merged_and_own(self):
        self.assertEqual(self.read(MERGED, *OWN), (["Quý 2", "Quý 2"], ["Năm nay", "Năm trước"]))

    def test_the_drawn_cell_says_what_a_line_covers(self):
        # at the cell's left end, far from the middle of the two columns
        self.assertEqual(self.read(ln("Quý 2", 1320, 1400, 315), *OWN)[0], ["Quý 2"] * 2)

    def test_a_date_in_a_drawn_cell_is_the_earlier_column_s_too(self):
        dated = ln("Quý 2/2001", 1700, 1800, 315)
        self.assertEqual(self.read(dated, *OWN)[0], ["Quý 2/2001"] * 2)
        # without the drawn cell it is not known to be, and stays off "Năm trước"
        self.assertEqual(self.read(dated, *OWN, found=[])[0], ["Quý 2/2001", ""])

    def test_a_date_inside_the_table_stays_where_the_cell_is_not_shown(self):
        # the middle rule starts with no line: the position says what the line covers
        found = rules([x for x in ACROSS if x[0][1] != 360] + UPRIGHT)
        self.assertEqual(self.read(ln("Quý 2/2001", 1750, 1850, 315), *OWN, found=found)[0], ["Quý 2/2001"] * 2)

    def test_text_above_the_table_is_no_heading(self):
        above = [ln("Quý 1 năm 2001", 1900, 2100, 200), ln("Đơn vị tính: VND", 1800, 2100, 250),
                 ln("Ví Dụ", 1500, 1600, 250)]
        self.assertEqual(self.read(*above, MERGED, *OWN), (["Quý 2", "Quý 2"], ["Năm nay", "Năm trước"]))

    def test_a_bare_unit_in_the_table_stays_and_a_labelled_one_does_not(self):
        units = ln("VND", 1550, 1600, 450), ln("Đơn vị: VND", 1900, 2000, 450)
        self.assertEqual(self.read(MERGED, *OWN, *units)[1], ["Năm nay VND", "Năm trước"])

    def test_two_headings_side_by_side_in_an_open_cell_are_the_columns_own(self):
        apart = ln("Số cuối năm", 1450, 1720, 385), ln("Số đầu năm", 1730, 2000, 385)
        for lines in (OWN, apart):
            self.assertEqual(self.read(*lines, found=rules(OPEN)),
                             (["", ""], [x["text"] for x in lines]))

    def test_a_lone_line_within_one_column_s_figures_in_an_open_cell(self):
        self.assertEqual(self.read(OWN[0], found=rules(OPEN)), (["", ""], ["Năm nay", ""]))

    def test_a_unit_beside_a_merged_heading_leaves_it_merged(self):
        self.assertEqual(self.read(MERGED, ln("VND", 1950, 2050, 315), *OWN)[0], ["Quý 2"] * 2)

    def test_a_line_over_the_drawn_top_is_no_heading(self):
        self.assertEqual(self.read(ln("Ví Dụ", 1900, 2100, 250), *OWN)[1], ["Năm nay", "Năm trước"])

    def test_the_drawn_top_is_followed_down_a_tilted_page(self):
        # level with the top on the left, above it at this column
        line = ln("Ví Dụ", 2000, 2100, 300)
        found = rules()
        self.assertEqual(self.read(line, *OWN, found=found)[1], ["Năm nay", "Ví Dụ Năm trước"])
        self.assertEqual(self.read(line, *OWN, found=found, tilt=0.1)[1], ["Năm nay", "Năm trước"])

    def test_the_drawn_cell_is_found_on_a_tilted_page(self):
        line = ln("Năm 2001", 1720, 1820, 385)
        self.assertEqual(self.read(line, tilt=-0.1)[1], ["", "Năm 2001"])

    def test_a_dated_heading_in_the_table_is_no_running_header(self):
        found = rules([((1300, 300), (2150, 300))] + [((x, 300), (x, 1100)) for x in (1300, 1750, 2150)])
        self.assertEqual(self.read(ln("Số cuối kỳ", 1500, 1600, 400), ln("Năm 2000", 1900, 2000, 320),
                                   found=found)[1], ["Số cuối kỳ", "Năm 2000"])

    def test_a_bare_unit_beside_the_unit_line_is_outside_too(self):
        units = ln("Đơn vị tính:", 1300, 1450, 300), ln("VND", 1950, 2050, 300)
        self.assertEqual(self.read(*units, *OWN, found=[])[1], ["Năm nay", "Năm trước"])

    def test_the_line_under_the_headings_is_not_the_table_s_top(self):
        found = ends((1300, 440, True), (1750, 440, True), (2150, 440, True))
        self.assertEqual(self.read(*OWN, found=found), (["", ""], ["Năm nay", "Năm trước"]))

    def test_several_merged_lines_are_joined_top_to_bottom(self):
        lines = ln("Lũy kế", 1700, 1800, 305), ln("từ đầu năm", 1700, 1800, 330)
        self.assertEqual(self.read(*lines, *OWN)[0], ["Lũy kế từ đầu năm"] * 2)

    def test_a_misread_merged_line_empties_that_level_alone(self):
        bad = ln("Ouý Z", 1700, 1800, 315, sure=False)
        self.assertEqual(self.read(bad, *OWN), (["", ""], ["Năm nay", "Năm trước"]))


class UnderHeadings(unittest.TestCase):
    def under(self, *lines, top=440):
        return under_headings([(x["box"], x["text"]) for x in lines], COLS, LEFTS, top)

    def test_headings_side_by_side_just_above_a_line(self):
        self.assertTrue(self.under(*OWN))

    def test_two_lines_over_one_column_are_not_two_headings(self):
        self.assertFalse(self.under(ln("Công ty", 1480, 1560, 385), ln("Ví Dụ", 1600, 1700, 385)))

    def test_a_page_s_header_over_a_table_with_no_heading_row(self):
        self.assertFalse(self.under(ln("Giai đoạn từ ngày 01/01/2001", 1400, 2100, 385)))
        self.assertFalse(self.under(ln("Công ty Ví Dụ", 1500, 1600, 385), ln("Mẫu số", 1500, 1600, 345)))

    def test_not_with_a_heading_under_the_line_or_far_above_it(self):
        self.assertFalse(self.under(*OWN, ln("Quý 2", 1900, 2000, 450)))
        self.assertFalse(self.under(*OWN, top=600))


class BareYears(unittest.TestCase):
    def left(self, headings, merged):
        column = {"headings": headings, "merged_headings": merged}
        drop_bare_years(column)
        return column["headings"]

    def test_beside_a_merged_heading_a_year_alone_is_left_empty(self):
        self.assertEqual(self.left(["Năm 2001", "Năm 2000 VND"], ["Quý 2", ""]), ["Năm 2001", ""])

    def test_what_stays(self):
        years = ["Năm 2001", "Năm 2000"]
        self.assertEqual(self.left(list(years), ["", ""]), years)           # no merged heading
        for text in ("Năm nay", "Kỳ trước", "Quý 2 năm 2000", "31/12/2000"):
            self.assertEqual(self.left(["x", text], ["Quý 2", ""])[1], text)

    def test_the_pages_of_a_statement(self):
        columns = [{"page": 1, "x": COLS, "headings": ["Năm nay", "Năm 2000"],
                    "merged_headings": ["Quý 2", ""], "sure": [True, True], "merged_sure": [True, True]}]
        fill_masked(columns)
        self.assertEqual(columns[0]["headings"], ["Năm nay", ""])


class UnreadQuarter(unittest.TestCase):
    """A merged quarter whose number was not read is kept as "Quý [?]"."""

    def columns(self, text, own=("Năm 2001", "Năm 2000"), found=None):
        line = {**ln(text, 1700, 1800, 315), "sure": False}
        heads = [{**x, "text": t} for x, t in zip(OWN, own)]
        found = rules() if found is None else found
        levels = headings_of([line, *heads], COLS, FIRST, ROWS, found)
        column = dict(zip(("headings", "merged_headings", "sure", "merged_sure"), levels), x=COLS)
        fill_masked([column])
        return column["merged_headings"], column["headings"]

    def test_kept_over_its_columns_with_the_years_under_it(self):
        for text in ("Quý [?]", "QUÝ[?]", "Quý [?]/2001", "Quý [?] năm 2001", "Quý [?]/[?]",
                     "Quý [?] năm [?]"):
            with self.subTest(text):
                self.assertEqual(self.columns(text), ([text] * 2, ["Năm 2001", "Năm 2000"]))

    def test_any_other_unread_text_stays_out(self):
        for text in ("Quy [?]", "Ouý [?]", "Quý [?] Ví Dụ", "Quý [?] năm", "Quý [?] [?]", "Tháng [?]"):
            with self.subTest(text):
                self.assertEqual(self.columns(text)[0], ["", ""])

    def test_only_from_inside_the_table(self):
        # no drawn top: it may be the page's header
        self.assertEqual(self.columns("Quý [?] năm [?]", ("Năm nay", "Năm trước"), found=[])[0], ["", ""])
        above = {**ln("Quý [?] năm [?]", 1900, 2100, 200), "sure": False}
        merged = headings_of([above, *OWN], COLS, FIRST, ROWS, rules())[1]
        self.assertEqual(merged, ["", ""])

    def test_without_a_drawn_top_kept_beside_another_merged_heading(self):
        cols, lefts = [1600.0, 2000.0, 2400.0, 2800.0], [1500.0, 1900.0, 2300.0, 2700.0]
        rows = [{"values": [{"box": [x, FIRST, c, FIRST + 30]} for x, c in zip(lefts, cols)]}]
        own = [ln(f"Năm 200{k}", x, x + 100, 385) for k, x in enumerate(lefts)]
        mark = {**ln("Quý [?]", 1700, 1800, 345), "sure": False}
        kept = ["Quý [?]"] * 2
        for name, other, expected in [
                ("level with it", ln("Lũy kế", 2500, 2600, 345), kept),
                ("over it", ln("Lũy kế", 2500, 2600, 310), ["", ""]),
                ("not surely read", {**ln("Lũy kế", 2500, 2600, 345), "sure": False}, ["", ""])]:
            with self.subTest(name):
                merged = headings_of([mark, other, *own], cols, FIRST, rows)[1]
                self.assertEqual(merged[:2], expected)
        # a second line of the same heading is not another one
        wrapped = ln("năm 2001", 1700, 1800, 370)
        self.assertEqual(headings_of([mark, wrapped, *own], cols, FIRST, rows)[1][:2], ["", ""])

    def test_a_year_under_one_left_out_is_no_full_year(self):
        self.assertEqual(self.columns("Quý [?]", ("Năm 2001", "Năm 2000 VND"), found=[]), (["", ""], ["", ""]))
        own = ("Năm nay", "Năm trước")
        self.assertEqual(self.columns("Quý [?]", own, found=[]), (["", ""], list(own)))

    def test_a_column_s_own_heading_stays_out(self):
        self.assertEqual(self.columns("Quý 2", ("Quý [?]", "Năm 2000"))[1], ["", "Năm 2000"])


def pages(*columns):
    """Pages of one statement, each (merged, own), filled together."""
    out = [{"x": COLS * (len(m) // 2), "headings": list(o), "merged_headings": list(m),
            "sure": ["[?]" not in t for t in o], "merged_sure": ["[?]" not in t for t in m]}
           for m, o in columns]
    fill_masked(out)
    return [(c["merged_headings"], c["headings"]) for c in out]


class UnreadQuarterAmongOthers(unittest.TestCase):
    def test_its_number_is_taken_from_another_page_and_it_fills_no_other(self):
        unread = ["Quý [?]"] * 2, ["Năm nay", "Năm trước"]
        read = ["Quý 2"] * 2, ["Năm nay", "Năm trước"]
        self.assertEqual(pages(unread, read), [read, read])
        other = ["Quý [?] Ví Dụ"] * 2, ["Năm nay", "Năm trước"]
        self.assertEqual(pages(unread, other)[1][0], ["", ""])

    def test_it_tells_two_columns_apart_from_another_heading(self):
        for other in ("Lũy kế", "Quý 2", ""):
            with self.subTest(other):
                page = ["Quý [?]", other], ["Năm nay", "Năm nay"]
                self.assertEqual(pages(page), [page])

    def test_two_groups_under_it_are_not_told_apart(self):
        for second in ("Quý [?]", "QUÝ [?] năm [?]", "Quý [?]/2001"):
            with self.subTest(second):
                page = ["Quý [?]"] * 2 + [second] * 2, ["Năm 2001", "Năm 2000"] * 2
                self.assertEqual(pages(page), [([""] * 4, [""] * 4)])

    def test_a_bare_year_is_left_empty_only_where_nothing_stands_over_it(self):
        page = ["Quý [?]", ""], ["Năm 2001", "Năm 2000"]
        self.assertEqual(pages(page), [(["Quý [?]", ""], ["Năm 2001", ""])])


if __name__ == "__main__":
    unittest.main()
