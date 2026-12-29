"""Vietnamese that lost its tone marks against English, and an English copy bound beside a
Vietnamese one. All page text is invented. Run: .venv/bin/python -I -m unittest discover tests"""
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import fs_rows  # noqa: E402
import fs_turn  # noqa: E402
import grow_set_h  # noqa: E402
import read  # noqa: E402
import read_pdf  # noqa: E402

MARKED = ("Công ty Cổ phần Nhựa Mẫu Bảng cân đối kế toán hợp nhất tại ngày cuối năm Tài sản ngắn hạn "
          "Tiền và các khoản tương đương tiền Các khoản phải thu ngắn hạn của khách hàng Hàng tồn kho "
          "Tài sản cố định hữu hình Nguyên giá Giá trị hao mòn lũy kế Đơn vị tính đồng 1.234.567.890")
LOST = ("Cong ty Co phan Nhua Mau BANG CAN DOI KE TOAN HOP NHAT tai ngay cuoi nam Tai san ngan han "
        "Tien va cac khoan tuong duong tien Cac khoan phai thu ngan han cua khach hang Hang ton kho "
        "Tai san co dinh huu hinh Nguyen gia Gia tri hao mon luy ke Thong tus6 Don vi tinh dong 1.234.S67.89O")
ENGLISH = ("Sample Plastics Joint Stock Company Consolidated balance sheet as at the end of the year "
           "The accompanying notes are an integral part of these consolidated financial statements and "
           "should be read in conjunction with them Cash and cash equivalents Trade receivables from "
           "customers Inventories Tangible fixed assets Cost Accumulated depreciation 1,234,567,890")
ENGLISH_TABLE = ("Current assets Cash and cash equivalents Short-term financial investments Trade receivables "
                 "Prepayments to suppliers Other short-term receivables Provision for doubtful debts "
                 "Inventories Deductible value added tax Fixed assets Accumulated depreciation Construction "
                 "in progress Long-term prepaid expenses Total assets 1,234,567,890")
BILINGUAL = ("Cong bo thong tin Disclosure of information To the State Securities Commission Kinh gui "
             "Uy ban Name of the company Ten cong ty Address of the head office Dia chi The person who "
             "is in charge of disclosure Nguoi cong bo This is to certify that the information is true")
NOTES_BY_LINE = ("Thuyết minh báo cáo tài chính Notes to the financial statements Hàng tồn kho Inventories "
                 "Inventories are stated at the lower of cost and net realisable value and the cost of goods "
                 "is determined on the weighted average basis for each of the items in the warehouse of the "
                 "Company Provision is made for obsolete and damaged goods as at the end of the year "
                 "Depreciation of fixed assets is calculated from the date of use on a straight line basis")
TABLE_BY_LINE = MARKED + " Balance sheet as at the end of the year and cash and cash equivalents of the Company"
MISREAD = ("Báo cáo of the Bộard of Directors and cộmpany Các khoản of the ạccounts for the yẹar Tài sản is "
           "of and with Tiền từ các khoản for the Giá trị của các tài sản from the statements of this")
GIBBERISH = ("ẹud uẹu ỊpẠ xq zzk wrf jjẹ ụwx kqz vwz ọqf zjw xxp fjq wzz qkj xvw zfp jwk qzx ọwq zkf jxw "
             "pzq wvk xzj qfw kzx jqp vzw fxk zqj wkx")
SHORT = "Tien thu tu di vay Tien tra no goc vay 1.234.567"
SHORT_ENGLISH = "Notes to the financial statements for the year ended 1,234,567"
FIGURES = "1.234.567 2.345.678 3.456.789 4.567.890"


class LostMarks(unittest.TestCase):
    def setUp(self):
        from syllables import lost_marks, unmarked_language
        self.lost, self.language = lost_marks, unmarked_language

    def test_the_language_of_unmarked_text(self):
        for text, want in ((LOST, "vi"), (ENGLISH, "en"), (ENGLISH_TABLE, "en"), (BILINGUAL, "en"),
                           (FIGURES, None), ("", None)):
            self.assertEqual(self.language(text), want, text[:30])

    def test_only_unmarked_vietnamese_lost_its_marks(self):
        self.assertEqual(self.lost({1: MARKED, 2: LOST, 3: ENGLISH, 4: BILINGUAL, 5: ENGLISH_TABLE}), {2})

    def test_short_pages_go_with_their_file(self):
        self.assertEqual(self.lost({1: LOST, 2: SHORT, 3: FIGURES, 4: SHORT_ENGLISH}), {1, 2, 3})
        self.assertEqual(self.lost({1: MARKED, 2: SHORT, 3: FIGURES}), set())
        self.assertEqual(self.lost({1: ENGLISH, 2: SHORT, 3: FIGURES}), set())

    def test_figures_alone_stay_beside_a_sound_layer(self):
        self.assertEqual(self.lost({1: MARKED, 2: MARKED, 3: LOST, 4: FIGURES}), {3})
        self.assertEqual(self.lost({1: MARKED, 2: LOST, 3: SHORT, 4: FIGURES}), {2, 3})     # its own words show it

    def test_what_a_page_shows(self):
        from syllables import page_language
        for text, want in ((MARKED, "vi"), (ENGLISH, "en"), (ENGLISH_TABLE, "en"), (NOTES_BY_LINE, "en"),
                           (TABLE_BY_LINE, "both"), (MISREAD, "both"), (LOST, None), (GIBBERISH, None),
                           (FIGURES, None), (SHORT, None), ("", None)):
            self.assertEqual(page_language(text), want, text[:40])


class FakeReaders:
    def __init__(self, text):
        self.text, self.read = text, []

    def page(self, png):
        self.read.append(png)
        lines = self.text.split("\n")
        return {"text": self.text, "unsure": [], "boxes": [[0, 0, 9, 9]] * len(lines)}


def drafted(layers, picture):
    """draft() over invented text layers, each page's picture reading as given."""
    pages = [{"w": 595.0, "h": 842.0, "words": [], "blocks": [((50, 50, 500, 700), [t])]} for t in layers]
    labels = [{"page": n, "doc": 1, "stamp": "no", "text_layer": True} for n in range(1, len(layers) + 1)]
    readers = FakeReaders(picture)
    with tempfile.TemporaryDirectory() as tmp, \
            mock.patch.object(read_pdf, "sha256_of", lambda p: "0" * 64), \
            mock.patch.object(read_pdf, "read_pages", lambda p: pages), \
            mock.patch.object(read_pdf, "label_file", lambda p: labels), \
            mock.patch.object(read_pdf, "scan_png", lambda p, n, *a: str(n)):
        return read_pdf.draft("x.pdf", tmp, readers), readers


class Draft(unittest.TestCase):
    def test_a_layer_without_its_marks_is_read_from_the_picture(self):
        d, readers = drafted([LOST, MARKED, SHORT], MARKED)
        self.assertEqual([p["kind"] for p in d["pages"]], ["read", "text layer", "read"])
        self.assertEqual(readers.read, ["1", "3"])
        self.assertEqual(d["pages"][0]["why"], "layer lost its tone marks")
        self.assertNotIn("S67", d["pages"][0]["lines"][0]["text"])      # the layer's digits are gone
        self.assertFalse(grow_set_h.mostly_english(d))

    def test_an_english_layer_stays_english(self):
        d, readers = drafted([ENGLISH, ENGLISH_TABLE], MARKED)
        self.assertEqual(readers.read, [])
        self.assertTrue(grow_set_h.mostly_english(d))

    def test_a_picture_that_reads_as_english_stays_english(self):
        d, _ = drafted([LOST, LOST], ENGLISH)
        self.assertTrue(grow_set_h.mostly_english(d))


def page(n, text, english=False, kind="read"):
    p = {"page": n, "kind": kind, "lines": [{"text": text, "sure": True, "box": None}]}
    return {**p, "english": "few tone marks"} if english else p


FLAGGED = (ENGLISH, ENGLISH_TABLE, BILINGUAL, NOTES_BY_LINE, LOST, GIBBERISH)


def bound(*texts):
    """A draft of pages with these texts, flagged as read_pdf.english flags them."""
    return {"pages": [page(n, t, t in FLAGGED) for n, t in enumerate(texts, 1)],
            "notes": []}


class BoundCopy(unittest.TestCase):
    def test_a_copy_after_or_before_the_vietnamese_one(self):
        self.assertEqual(grow_set_h.bound_copy(bound(MARKED, MARKED, SHORT, ENGLISH, FIGURES, ENGLISH_TABLE, ENGLISH)),
                         {4, 5, 6, 7})
        self.assertEqual(grow_set_h.bound_copy(bound(ENGLISH, ENGLISH, ENGLISH, MARKED, MARKED)), {1, 2, 3})

    def test_a_page_misread_with_marks_does_not_split_the_copy(self):
        self.assertEqual(grow_set_h.bound_copy(bound(*[MARKED] * 6, *[ENGLISH] * 4, MARKED, *[ENGLISH] * 4)),
                         set(range(7, 16)))

    def test_mostly_english_notes_of_a_bilingual_filing_are_no_copy(self):
        self.assertEqual(grow_set_h.bound_copy(bound(*[MARKED] * 14, *[NOTES_BY_LINE] * 21)), set())
        self.assertEqual(grow_set_h.bound_copy(bound(*[MARKED] * 8, *[NOTES_BY_LINE, ENGLISH] * 6)), set())

    def test_pages_that_show_no_english_are_no_copy(self):
        self.assertEqual(grow_set_h.bound_copy(bound(MARKED, *[LOST] * 4)), set())
        self.assertEqual(grow_set_h.bound_copy(bound(MARKED, *[GIBBERISH] * 4)), set())

    def test_a_lone_page_marked_english_is_not_taken_with_the_copy(self):
        self.assertEqual(grow_set_h.bound_copy(bound(MARKED, ENGLISH, MARKED, MARKED, ENGLISH, ENGLISH, ENGLISH)),
                         {5, 6, 7})

    def test_no_vietnamese_page_no_copy(self):
        self.assertEqual(grow_set_h.bound_copy(bound(ENGLISH, SHORT, ENGLISH)), set())

    def test_languages_page_by_page_are_no_bound_copy(self):
        self.assertEqual(grow_set_h.bound_copy(bound(ENGLISH, MARKED, ENGLISH, MARKED, ENGLISH, ENGLISH, MARKED,
                                                     ENGLISH, MARKED, ENGLISH, ENGLISH)), set())


class Statements(unittest.TestCase):
    def read(self, d, statements, on=None, coarse=()):
        """read_statements over a draft; which pages reached the statement finder. on: the
        pages each statement is found on (page 1); coarse: the pages of a coarse image."""
        seen = []

        def look_again(got, *a):
            for p in got["pages"]:
                if p["page"] in coarse:
                    p["coarse"] = "its image is coarse"

        def finder(got, *a, **kw):
            seen.extend(p["page"] for p in got["pages"])
            return [{"statement": s, "form": None, "form_2026": False, "title": s, "unit": None,
                     "pages": (on or {}).get(s, [1]), "columns": [], "rows": []} for s in statements]
        with mock.patch.object(read_pdf, "draft", lambda *a, **kw: d), \
                mock.patch.object(read_pdf, "look_again", look_again), \
                mock.patch.object(fs_turn, "upright", lambda *a: None), \
                mock.patch.object(fs_rows, "statements_of", finder), \
                tempfile.NamedTemporaryFile(suffix=".pdf") as fh:
            return read.read_statements(fh.name, None, None), seen

    def test_the_vietnamese_copy_is_read(self):
        out, seen = self.read(bound(MARKED, MARKED, ENGLISH, ENGLISH, ENGLISH), ["B01", "B02", "B03"])
        self.assertTrue(out["measured"])
        self.assertEqual(seen, [1, 2])
        self.assertIn("Pages 3 to 5", out["notes"][-1])

    def test_a_vietnamese_letter_before_english_statements_is_refused(self):
        for statements in ([], ["B01"]):
            out, _ = self.read(bound(MARKED, ENGLISH, ENGLISH, ENGLISH), statements)
            self.assertFalse(out["measured"])
            self.assertIn("English", out["reason"])

    def refused(self, d, *a, **kw):
        out, _ = self.read(d, *a, **kw)
        self.assertFalse(out["measured"])
        self.assertIn("English", out["reason"])
        self.assertNotIn("statements", out)

    def test_a_bilingual_filing_with_mostly_english_notes_is_refused(self):
        for statement_page in (MARKED, TABLE_BY_LINE):
            self.refused(bound(*[statement_page] * 14, *[NOTES_BY_LINE] * 21), ["B01", "B02", "B03"])

    def test_statements_on_pages_not_shown_vietnamese_are_refused(self):
        every = ["B01", "B02", "B03"]
        d = bound(MARKED, *[ENGLISH] * 9)
        for p in d["pages"][1:4]:
            del p["english"]                # English pages the flag missed
        self.refused(d, every, {"B01": [2], "B02": [3], "B03": [4]})
        self.refused(bound(MARKED, *[MISREAD] * 3, *[ENGLISH] * 6), every, {"B01": [2], "B02": [3], "B03": [4]})
        self.refused(bound(MARKED, *[GIBBERISH] * 3, *[ENGLISH] * 6), every, {"B01": [1, 2], "B02": [3], "B03": [4]})

    def test_statements_in_both_languages_are_refused_without_a_page_in_english_alone(self):
        self.refused(bound(TABLE_BY_LINE, MARKED, MARKED, *[GIBBERISH] * 4), ["B01", "B02"], {"B01": [1], "B02": [2]})

    def test_an_unsure_page_of_a_vietnamese_statement_does_not_refuse_it(self):
        for unsure in (FIGURES, GIBBERISH):
            out, _ = self.read(bound(MARKED, MARKED, unsure, *[ENGLISH] * 5), ["B01", "B02", "B03"],
                               {"B02": [2], "B03": [3]})
            self.assertTrue(out["measured"])

    def test_a_vietnamese_only_filing_is_read(self):
        """No English in it, none needed: sound, badly read, without marks, or of figures."""
        for texts in ([MARKED] * 5, [LOST] * 5, [MARKED] + [LOST] * 4, [MARKED] + [GIBBERISH] * 4,
                      [MARKED, FIGURES, SHORT, GIBBERISH, GIBBERISH, GIBBERISH]):
            d = bound(*texts)
            for statements in (["B01", "B02", "B03"], ["B01"], []):
                out, seen = self.read(d, statements)
                self.assertTrue(out["measured"])
                self.assertEqual(seen, list(range(1, len(texts) + 1)))
                self.assertEqual(out["notes"], read.FS_NOTES)

    def test_a_vietnamese_filing_with_one_english_page_is_read(self):
        out, seen = self.read(bound(ENGLISH, MARKED, MARKED, *[GIBBERISH] * 4), ["B01"], {"B01": [2, 3]})
        self.assertTrue(out["measured"])
        self.assertEqual(len(seen), 7)

    def test_a_vietnamese_only_filing_from_its_text_layers(self):
        """Drafted too: sound tone marks taken from the layer, lost ones read from the picture."""
        for layer, picture in ((MARKED, ""), (LOST, MARKED), (LOST, LOST), (LOST, GIBBERISH)):
            d, readers = drafted([layer] * 4, picture)
            self.assertEqual(len(readers.read), 0 if layer is MARKED else 4)
            out, seen = self.read(d, ["B01", "B02", "B03"])
            self.assertTrue(out["measured"])
            self.assertEqual(seen, [1, 2, 3, 4])

    def test_coarse_statement_pages_are_named(self):
        out, _ = self.read(bound(*[MARKED] * 5), ["B01", "B02"], {"B01": [2, 3], "B02": [5]}, coarse=(1, 2, 3, 5))
        self.assertIn("Pages 2, 3, 5", out["notes"][-1])
        self.assertIn("too coarse", out["notes"][-1])
        out, _ = self.read(bound(*[MARKED] * 5), ["B01"], {"B01": [2]}, coarse=(5,))
        self.assertEqual(out["notes"], read.FS_NOTES)
        out, _ = self.read(bound(MARKED, MARKED), [], coarse=(1, 2))      # none found: the image may be why
        self.assertIn("Pages 1, 2 are too coarse", out["notes"][-1])

    def test_one_coarse_page_is_named_as_one(self):
        out, _ = self.read(bound(*[MARKED] * 3), ["B01"], {"B01": [2]}, coarse=(2,))
        self.assertTrue(out["notes"][-1].startswith("Page 2 is too coarse"))

    def test_an_english_filing_is_refused_unlooked_at(self):
        out, seen = self.read(bound(ENGLISH, ENGLISH_TABLE), ["B01", "B02", "B03"])
        self.assertFalse(out["measured"])
        self.assertEqual(seen, [])

    def test_a_smaller_english_part_changes_nothing(self):
        out, seen = self.read(bound(MARKED, MARKED, MARKED, ENGLISH), ["B01"])
        self.assertTrue(out["measured"])
        self.assertEqual(seen, [1, 2, 3, 4])
        self.assertEqual(out["notes"], read.FS_NOTES)


if __name__ == "__main__":
    unittest.main()
