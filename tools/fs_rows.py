"""Rows of the three primary statements, rebuilt from a draft's line boxes (FS1 and FS2).

Profile 2 (METHOD.md, "Financial statements"). A draft (tools/read_pdf.py) keeps each
line's text, whether it is sure, and its box [x0, y0, x1, y1] on the 300 dpi page.

- **Which statement** (FS1): the topmost title line in a page's top band names it (the band is a
  fifth of the page's long side, as deep on a landscape page as on a portrait one; the title is a
  line in capitals holding the name, or one that starts with it; not the notes'):
  "BẢNG CÂN ĐỐI KẾ TOÁN" or, in the form used from 2026, "BÁO CÁO TÌNH HÌNH TÀI CHÍNH"
  starts B01; "KẾT QUẢ HOẠT ĐỘNG KINH DOANH" (or "… SẢN XUẤT KINH DOANH") B02; "LƯU
  CHUYỂN TIỀN TỆ" B03; a title printed over two lines is read joined. A title in capitals
  read a letter off ("KIẾ TOÁN", "TIỀN TIỆ") still names it: each of its words one letter
  off at most, and no more than one word in three. A page whose size the
  draft does not record is its image's; with no image, A4, landscape when its lines run
  past a portrait page's width. A page with
  the same title right after it ("(tiếp theo)"), or with no title but row codes,
  continues it; with fewer than 5 codes, only when they rise past the last code read
  before, one stray number aside (the last totals, alone over the signatures). An
  untitled page whose codes start again (half or more no later than the last read:
  starts_over) is another statement or the same one printed again, and does not say
  which: it is left out, and warned of. A numbered note naming a
  statement (its items "ngoài bảng" / "ngoài báo cáo tình hình tài chính") is no title. A page with no title read but 8+ codes, nearly all 100 or more, is a
  balance sheet, if no statement came before it and it holds no prose (a letter
  explaining a restatement has codes too): only B01's codes run past 99, and B01
  comes first. Before the notes, any other page with no title read but a statement's form
  ("Mẫu số B 02 - DN") or codes that are not the statement's before it starts the
  one they name (untitled): 5+ codes nearly all 100 or more are B01's; nearly all under
  100, B02's or B03's by the codes only one of them prints. Codes under 100 after a
  balance sheet that name neither, or a form that the codes contradict, end the
  statement before: the page is left out rather than filed under a guess. A titled page whose
  codes say otherwise (a balance sheet's title over codes under 100, or another title over
  codes nearly all 100 or more: code_range) is left out too, and warned of; so is a page
  under the notes' heading whose codes are not the statement's it would go on with. The form ("Mẫu số B 01 - DN") is kept when printed, often it is not;
  printed with its digits unread ("Mẫu số B [?]-DN"), it is kept as read;
  the unit is one of VND / đồng, in nghìn, triệu or tỷ when so scaled, after "Đơn vị
  tính" or alone on a line over the columns.
- **Columns:** numbers are right-aligned, so value columns are the clusters of the right
  edges of the page's numbers, left to right. A page that goes on with a statement and
  finds fewer columns of its own, all in the page before's places, takes that page's
  (carried_columns), when nearly all its codes are the statement's and come after the
  last code it read. A column's heading is what is printed over it inside the table above the
  first row, or nothing, and apart from it the text of a merged cell over several columns
  (headings_of, fill_masked; fs_lines for the drawn table).
- **Rows:** a row is anchored on its code (a line of 2 or 3 digits in the leftmost such
  column, left of the values; notes form a column of their own to its right; a line read as [?] in the codes' column anchors a row whose code is None; a label line
  ending in the codes' column with a code is split there). Each figure goes to one row (owners): beside a label's continuing line,
  the code above; else the code nearest once its column's offset from the codes is taken
  off (a page scanned askew), within the code line's band. A figure
  no code reaches goes to the one code beside it with no figure, on its label's evidence
  (a label wrapped onto an abbreviation, "TNDN"; a tall cell with its code at the bottom).
  Words to its left are its label; a short line between the code and the first value is its note.
  On a page marked coarse (read_pdf.coarse_pages: an image too coarse to read figures
  from) every figure is kept unsure, its value empty: the readers' few sure ones there
  are not to be trusted, and are not guessed at.

- **Text-layer pages** hold no boxes in a draft; given the PDF, their words are placed
  again from it (layer_lines), and every line of them is sure.

A value is a whole number with its sign: "(1.234)" and "-1.234" are negative, "-" alone is
zero. A value on an unsure line is None ([?] in the draft): empty, never guessed.

Usage: .venv/bin/python -I tools/fs_rows.py some.draft.json [its.pdf]   (prints a summary;
       the PDF, for text-layer pages, defaults to cache/pdfs/<the draft's file>)
"""
import json
import os
import re
import statistics
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # works under python -I too
from sort_kinds import fold  # noqa: E402
from fs_codes import form_of  # noqa: E402
from fs_sums import sums_of  # noqa: E402
from fs_lines import border_top, cell_of, image_of, levelled, rules_of, unreadable  # noqa: E402

TITLES = {"B01": r"bang can doi ke toan|bao cao tinh hinh tai chinh",
          "B02": r"ket \w{2,3} (?:hoat dong )?(?:san xuat )?kinh doanh|\w{3} \w{3} ket \w{2,3} hoat dong kinh d\w{1,3}nh",
          "B03": r"luu chuy\w*n ti\w*n te|bao cao luu chuy\w*n ti\w*n\b"}   # "CHUYẾỄN": a misread vowel
                                                # still folds near; "tệ" is left off by some filers
NEAR_TITLES = {"B01": ["bang can doi ke toan", "bao cao tinh hinh tai chinh"],   # TITLES word by word,
               "B02": [f"ket qua {a}{b}kinh doanh" for a in ("", "hoat dong ") for b in ("", "san xuat ")],
               "B03": ["luu chuyen tien te", "bao cao luu chuyen tien"]}   # for a title read a letter off
NEW_FORM = r"bao cao tinh hinh tai chinh"   # the balance sheet's name in the form for 2026 on
FORM_RE = re.compile(r"\bB\s*0\s*([123])\s*([a-z])?\s*[-–/]\s*(DN(?:\s*/\s*HN)?|CTCK|TCTD|[A-Z/]+)", re.I)
FORM_SEEN = re.compile(r"\bm[aâẫ]u\s*(?:s\S\s*)?b\s*(?:\[\?\]|\d)\S*\s*[a-z]?\s*[-–/]\s*[A-Z/]+", re.I)  # digits unread
UNIT_RE = re.compile(r"đơn\s*vị\s*(?:tính)?\s*:?\s*((?:nghìn|ngàn|triệu|tỷ)?\s*(?:VND|VNĐ|đồng))", re.I)
UNIT_ALONE = re.compile(r"\(?\s*((?:nghìn|ngàn|triệu|tỷ)?\s*(?:VND|VNĐ|đồng))\s*\)?", re.I)  # over the columns
CODE_RE = re.compile(r"\d{2,3}")
LEAD_CODE_RE = re.compile(r"(\d{2,3}|\[\?\])\s+(\S.*)")
TRAIL_LABEL_RE = re.compile(r"(.*[^\W\d_].*?)\s+(\d{2,3}|\[\?\])")   # a label, then its code
TRAIL_CODE_RE = re.compile(r"(\d{2,3})\s*[.,]")     # a code with a stop read after it
NOTE_RE = re.compile(r"(?:[IVX]{1,4}\.?\s?)?\d{1,2}(?:\.\d{1,2})*[a-z]?(?:\s*[,;&]\s*\d{1,2}(?:\.\d{1,2})*)*")
NUM_RE = re.compile(r"\(?-?\s*\d{1,3}(?:[.,]\s?\d{3})+\s*\)?|\(?-?\s*\d{1,3}\s*\)?|-")
PORTRAIT = (2480, 3508)   # an A4 page at 300 dpi
TOP_SHARE = 0.2           # a statement's title is in the top part of its page (top_band)
HEADER = r"^(?:ma so|chi tieu)\b"   # the table's header row: its top ends the title's search
CENTRED = 0.15            # share of the page's width a centred title's middle is off its centre
COL_GAP = 120             # px at 300 dpi between two columns' right edges
MIN_COL = 3               # values a column needs on a page
SIZE_SLACK = 0.03         # pages this near in height are one size: scans of a paper differ by a few
                          # pixels; a turned page differs by a third, A4 and Letter by 6%
WIDE, NARROW = 150, 100   # px: a [?] box as wide as an amount; as narrow as a code
CODE_GAP = 40             # px between two code lines' right edges in one column
PAIR_OFF = 60             # px a merged pair's estimated edges may stand off their columns
TILT_PAIRS = 5             # pairs of figures a page's tilt is measured on, at least (tilt_of)
REPEAT = 0.5              # share of a titled page's codes already seen: the statement again
MIN_CODES = 5             # codes that tell a page's statement with no title read
B02_ONLY = {"51", "52", "62", "71"}                 # tax and earnings per share lines
B03_ONLY = {f"{c:02d}" for c in [*range(3, 10), *range(12, 18), *range(33, 38)]}   # adjustments, working capital, financing
NOTES = r"thuyet minh bao cao tai chinh"           # a page whose top says it: the notes begin
PROSE, MAX_PROSE = 60, 2  # chars of a sentence's line; more such lines: a letter, not a statement


def value_of(text: str) -> int | None:
    """A printed amount as a signed whole number; None when it is not one."""
    t = text.strip().replace(" ", "")
    if t in ("-", "–"):
        return 0
    if "[?]" in t or not t:
        return None
    neg = t.startswith("(") and t.endswith(")") or t.startswith("-")
    t = t.strip("()-")
    if not re.fullmatch(r"\d{1,3}(?:[.,]\d{3})*", t):
        return None
    v = int(re.sub(r"[.,]", "", t))
    return -v if neg else v


def is_amount(text: str) -> bool:
    t = text.strip()
    return bool(NUM_RE.fullmatch(t)) and (value_of(t) is not None) and not CODE_RE.fullmatch(t)


def in_cell(text: str) -> bool:
    """Text a value cell can hold: an amount, [?], or 2-3 bare digits, a small figure
    that only its place tells from a code (the caller checks it ends on a column)."""
    return is_amount(text) or text == "[?]" or bool(CODE_RE.fullmatch(text))


def mid(b) -> float:
    return (b[1] + b[3]) / 2


def capitals(text: str) -> bool:
    """A title is printed in capitals; a sentence that names a statement is not."""
    letters = [ch for ch in text if ch.isalpha()]
    return len(letters) >= 8 and sum(ch.isupper() for ch in letters) >= 0.8 * len(letters)


def top_band(width: float, height: float) -> float:
    """How far down a page its top reaches: TOP_SHARE of its long side. A landscape page's
    header (company, address, form, title) is as tall as a portrait page's; a share of its
    shorter height would end above the title."""
    return TOP_SHARE * max(width, height)


def table_top(lines: list[dict]) -> float | None:
    """Where the page's table starts: its header row ("Chỉ tiêu", "Mã số") or its second
    code, whichever is higher (one stray number above the table is not its start)."""
    codes = sorted(ln["box"][1] for ln in lines if CODE_RE.fullmatch(ln["text"].strip()))
    tops = [ln["box"][1] for ln in lines if re.match(HEADER, fold(ln["text"]))]
    tops += codes[1:2]
    return min(tops) if tops else None


def title_of(lines: list[dict], height: float, width: float = PORTRAIT[0]) -> tuple[str, str] | None:
    """(statement, the title as folded) from the page's topmost title line.

    A line in ordinary case must also be centred: a table's row label can start with a
    statement's name ("Bảng cân đối kế toán hợp nhất", in a letter on a restatement).
    A title printed over two lines ("Báo cáo kết quả hoạt động" / "kinh doanh riêng") is
    read as the line joined to the one right under it.

    The title is searched in the page's top band, and under it down to the table's start
    (table_top): a tall header (company, address, form, a stamp) can push it lower. Under
    the band a line must be in capitals and begin with the statement's name, so a heading
    that only mentions it ("Thông tin bổ sung cho các khoản mục trình bày trong Báo cáo lưu
    chuyển tiền tệ"), or a sentence in a note that begins with it ("Báo cáo kết quả kinh
    doanh bộ phận theo lĩnh vực…"), is not taken for it; nor is any line under the band
    once the notes' heading has been passed: a note's own table can carry a statement's
    name, or a heading over two lines end with it ("…trình bày trong Báo cáo" / "Kết quả
    hoạt động kinh doanh").

    A centred title is taken over one printed to a side: a running header in a corner can
    name another statement than the page's own title under it."""
    band = top_band(width, height)
    start = table_top(lines)
    bottom = max(band, start) if start is not None else band
    top = sorted((ln for ln in lines if ln["box"][1] < bottom), key=lambda ln: ln["box"][1])
    notes = False
    aside = None                                    # the first title found off the centre
    for i, ln in enumerate(top):
        low = ln["box"][1] >= band
        if low and notes:
            break
        for t, text, box in [(fold(ln["text"]), ln["text"], ln["box"]), *_joined(ln, top[i + 1:])]:
            if re.search(r"thuyet minh|ngoai (?:bang|bao cao)|trinh bay trong", t):   # the notes, their
                notes = True                                # off-balance items, what they add to a statement
                break
            centred = abs((box[0] + box[2]) / 2 - width / 2) < CENTRED * width
            found = None
            for k, pat in TITLES.items():
                begins = re.match(rf"(?:bao cao )?(?:{pat})", t)
                if (begins and capitals(text) if low else
                        re.search(pat, t) if capitals(text) else begins and centred):
                    found = k, t
                    break
            if not found and capitals(text) and not low and (k := near_title(t)):
                found = k, t
            if found and centred:
                return found
            aside = aside or found
    return aside


def one_off(a: str, b: str) -> bool:
    """Whether two words differ by at most one letter: one added, dropped or changed."""
    if a == b:
        return True
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    short, long_ = sorted((a, b), key=len)
    return any(long_[:i] + long_[i + 1:] == short for i in range(len(long_)))


def near_title(t: str) -> str | None:
    """The statement a folded line names with a letter misread ("BẢNG CÂN ĐỐI KIẾ TOÁN"):
    its words in a run, each one letter off at most, and no more than one word in three off."""
    words = t.split()
    for k, titles in NEAR_TITLES.items():
        for title in titles:
            want = title.split()
            for i in range(len(words) - len(want) + 1):
                got = words[i:i + len(want)]
                if all(map(one_off, got, want)) and sum(g != w for g, w in zip(got, want)) <= len(want) // 3:
                    return k
    return None


def _joined(ln: dict, below: list[dict]) -> list[tuple[str, str, list]]:
    """The line and the next one under it, as one title (folded, as printed, their box): the
    next starts within a line's height under it and overlaps it across the page."""
    h = ln["box"][3] - ln["box"][1]
    for nx in below:
        if nx["box"][1] > ln["box"][3] + h:
            break
        if nx["box"][1] > ln["box"][1] + h / 2 and nx["box"][0] < ln["box"][2] and nx["box"][2] > ln["box"][0]:
            text = ln["text"] + " " + nx["text"]
            box = [min(ln["box"][0], nx["box"][0]), ln["box"][1], max(ln["box"][2], nx["box"][2]), nx["box"][3]]
            return [(fold(text), text, box)]
    return []


def same_size(a: float | None, b: float) -> bool:
    """Two pages' heights are one page size (SIZE_SLACK), so a code column found on one
    stands where it was on the other."""
    return a is not None and abs(a - b) <= SIZE_SLACK * max(a, b)


def size_of(page: dict, lines: list[dict], images: str | None = None) -> tuple[float, float]:
    """A page's (width, height): as the draft records it (a turned page), else its image's,
    else A4, landscape when its lines run past a portrait page's width (a landscape page
    read as it lies). The guess is wrong when junk at a scan's edge reaches past the width."""
    if page.get("size"):
        return tuple(page["size"])
    png = os.path.join(images, page["key"] + ".png") if images and page.get("key") else None
    if png and os.path.exists(png):
        from PIL import Image
        try:
            with Image.open(png) as im:
                return im.size
        except unreadable():
            pass                                # as with no image
    if any(ln["box"][2] > PORTRAIT[0] for ln in lines if ln.get("box")):
        return PORTRAIT[1], PORTRAIT[0]
    return PORTRAIT


def columns_of(lines: list[dict], unread: bool = False) -> list[float]:
    """Right edges of the value columns, left to right. On a page with no sure amount,
    the wide [?] boxes (amounts not read) place them, so its cells are found and left empty."""
    xs = sorted(ln["box"][2] for ln in lines if ln["box"] and (unread or is_amount(ln["text"])
                and len(re.sub(r"\D", "", ln["text"])) >= 4))
    groups, cur = [], []
    for x in xs:
        if cur and x - cur[-1] > COL_GAP:
            groups.append(cur)
            cur = []
        cur.append(x)
    if cur:
        groups.append(cur)
    cols = [sorted(g)[len(g) // 2] for g in groups if len(g) >= MIN_COL]
    if not cols and not unread:                     # a page read as nothing sure: place by the unread
        return columns_of([ln for ln in lines if ln["text"].strip() == "[?]"
                           and ln["box"][2] - ln["box"][0] >= WIDE], unread=True)
    return cols


def code_column(lines: list[dict], cols: list[float], known: tuple | None = None) -> list[dict]:
    """The row codes: the column of 2-3 digit lines, by right edge, that holds the most.

    Note references ("21", "V.1") are short numbers too, in a column of their own between
    the codes and the values; some statements also number their rows left of the label
    ("14 Tổng lợi nhuận..."). Codes run on every row, notes and two-digit row numbers on
    some, so the fullest column is the codes'; of two as full, the leftmost. known:
    the codes' (x0, x1) on the statement's page before; a page that continues it may hold
    only a few rows, so there any code in that place counts, unless the page's own fullest
    column holds more (a stray number on the page before can shift that place). That place
    is wide enough to take a notes column beside the codes; of what it takes, the fullest
    column is the codes'."""
    cand = sorted((ln for ln in lines if CODE_RE.fullmatch(ln["text"].strip())
                   and ln["box"][2] < min(cols) - 150), key=lambda ln: ln["box"][2])
    got = [ln for ln in cand if known[0] - 60 <= (ln["box"][0] + ln["box"][2]) / 2 <= known[1] + 60] if known else []
    if not cand:                                    # no code read: the narrow [?] boxes
        cand = sorted((ln for ln in lines if ln["text"].strip() == "[?]"
                       and ln["box"][2] - ln["box"][0] < NARROW and ln["box"][2] < min(cols) - 150),
                      key=lambda ln: ln["box"][2])
    groups = [g for g in by_column(cand) if len(g) >= MIN_COL]
    best = max(groups, key=len) if groups else []     # max keeps the first of equals
    got = max(by_column(got), key=len, default=[])  # the place before may reach a notes column
    return got if got and len(got) >= len(best) else best   # the place before, unless a stray widened it


def by_column(lines: list[dict]) -> list[list[dict]]:
    """Lines sorted by right edge, cut into columns where two edges are CODE_GAP apart."""
    groups, cur = [], []
    for ln in lines:
        if cur and ln["box"][2] - cur[-1]["box"][2] > CODE_GAP:
            groups.append(cur)
            cur = []
        cur.append(ln)
    if cur:
        groups.append(cur)
    return groups


def split_codes(lines: list[dict]) -> list[dict]:
    """A code read on one line with its label ("110 I. Tiền", "[?] A. TÀI SẢN") as two, and
    a code read with a stop after it ("11.") as the code.

    The split point's x is estimated from the line's mean character width."""
    out = []
    for ln in lines:
        t = TRAIL_CODE_RE.fullmatch(ln["text"].strip())
        if t:                                       # "11." : a stop read after a code; the column decides
            ln = {**ln, "text": t.group(1), "trimmed": True}
        m = LEAD_CODE_RE.match(ln["text"].strip())
        if not m or not re.search(r"[^\W\d_]", m.group(2)):
            out.append(ln)
            continue
        x0, y0, x1, y1 = ln["box"]
        cw = (x1 - x0) / max(len(ln["text"].strip()), 1)
        cut = x0 + cw * len(m.group(1))
        a = {**ln, "text": m.group(1), "box": [x0, y0, cut, y1], "split": True}
        b = {**ln, "text": m.group(2), "box": [cut + cw, y0, x1, y1], "split": True}
        if fold(m.group(2)).startswith("thang"):    # "31 tháng 12": a heading keeps its day;
            a["day"], b["whole"] = True, ln         # the rows are placed from the two pieces
        out += [a, b]
    return out


def split_amounts(lines: list[dict], cols: list[float]) -> list[dict]:
    """Two amounts read as one line ("(1.234.567) 8.901.234") as two, one per column.

    Taken only when the text is exactly two well-formed amounts of 4 digits or more and
    each part's right edge, the first's estimated from the line's mean character width,
    lies within PAIR_OFF of two neighbouring columns; otherwise the line is left as read.
    A dash beside an amount is left: "- 1.234" can be a minus sign."""
    out = []
    for ln in lines:
        m = re.fullmatch(r"(\S+)\s+(\S+)", ln["text"].strip())
        if not (m and len(cols) >= 2 and all(
                is_amount(g) and len(re.sub(r"\D", "", g)) >= 4 for g in m.groups())):
            out.append(ln)
            continue
        x0, y0, x1, y1 = ln["box"]
        cw = (x1 - x0) / len(ln["text"].strip())
        cut = x0 + cw * len(m.group(1))
        i = min(range(len(cols)), key=lambda k: abs(cols[k] - cut))
        if not (i + 1 < len(cols) and abs(cols[i] - cut) <= PAIR_OFF
                and abs(cols[i + 1] - x1) <= PAIR_OFF):
            out.append(ln)
            continue
        out += [{**ln, "text": m.group(1), "box": [x0, y0, cut, y1], "split": True},
                {**ln, "text": m.group(2), "box": [cut + cw, y0, x1, y1], "split": True}]
    return out


SPACED_RE = re.compile(r"(\(?-?\s*)(\d{1,3}(?: \d{3})+)(\s*\)?)")
WIDE_CHARS = 1.5          # a line's mean character width over its page's usual: two figures read as one


def spaced_amounts(lines: list[dict]) -> list[dict]:
    """Amounts grouped by spaces ("1 234 567") as grouped by stops, where the page shows
    they are figures; other lines as read.

    The shape alone does not tell: codes read as one line ("100 110 120") and two figures
    read as one line ("1 234 567 890" for "1 234" and "567 890") look the same. So a
    line is taken only when its mean character width is not over WIDE_CHARS times its
    page's usual (two figures read as one span the gap between them), its right edge lies
    within PAIR_OFF of a value column that this makes, and that column lies right of the
    page's codes, the fullest column of 2-3 digit lines. A page with no such codes
    keeps its lines as read: there is nothing to tell a figure's place from a code's."""
    cand = [ln for ln in lines if ln.get("box") and SPACED_RE.fullmatch(ln["text"].strip())]
    codes = [g for g in by_column(sorted((ln for ln in lines if ln.get("box")
                                          and CODE_RE.fullmatch(ln["text"].strip())),
                                         key=lambda ln: ln["box"][2])) if len(g) >= MIN_COL]
    if not cand or not codes:
        return lines
    edge = max(ln["box"][2] for ln in max(codes, key=len)) + 150

    def cw(ln):
        return (ln["box"][2] - ln["box"][0]) / len(ln["text"].strip())
    def stops(text):                                # the digits' spaces as stops; a sign as read
        sign, digits, close = SPACED_RE.fullmatch(text.strip()).groups()
        return sign + digits.replace(" ", ".") + close
    usual = sorted(cw(ln) for ln in cand)[len(cand) // 2]
    as_read = {id(ln): {**ln, "text": stops(ln["text"])}
               for ln in cand if cw(ln) <= WIDE_CHARS * usual and ln["box"][2] > edge}
    if not as_read:
        return lines
    trial = [as_read.get(id(ln), ln) for ln in lines]
    cols = [c for c in columns_of(trial) if c > edge]
    return [{**as_read[id(ln)], "spaced": True}
            if id(ln) in as_read and cols and min(abs(c - ln["box"][2]) for c in cols) <= PAIR_OFF
            else ln for ln in lines]


def continues(text: str) -> bool:
    """A label's second line: it starts in lower case ("nộp", "cung cấp dịch vụ")."""
    m = re.search(r"[^\W\d_]", text)
    return bool(m) and m.start() == 0 and text[0].islower()


def tilt_of(lines: list[dict], cols: list[float]) -> float:
    """A page's tilt, px of height per px of width, positive where lines fall to the right.
    One printed line's amounts in two neighbouring columns are a column apart, close enough
    to pair without doubt (nearest in height, within half a line); the tilt is the median of
    their slopes, from TILT_PAIRS pairs, else 0. Dashes are left out: a bar sits at its own
    height, not the digits'. A page scanned askew puts a figure far right of its code a line
    higher or lower; owners() and read_pdf's dash cells follow the tilt."""
    if len(cols) < 2:
        return 0.0
    figs = [[] for _ in cols]
    for ln in lines:
        b, t = ln.get("box"), ln["text"].strip()
        if b and is_amount(t) and t not in ("-", "–") and b[2] - b[0] >= 60:
            k = min(range(len(cols)), key=lambda i: abs(cols[i] - b[2]))
            if abs(cols[k] - b[2]) <= COL_GAP:
                figs[k].append(b)
    hs = sorted(b[3] - b[1] for f in figs for b in f)
    if not hs:
        return 0.0
    h = hs[len(hs) // 2]
    slopes = []
    for k in range(len(cols) - 1):
        for b in figs[k]:
            near = min(figs[k + 1], key=lambda o: abs(mid(o) - mid(b)), default=None)
            if near is not None and abs(mid(near) - mid(b)) <= 0.5 * h:
                slopes.append((mid(near) - mid(b)) / ((near[0] + near[2]) / 2 - (b[0] + b[2]) / 2))
    slopes.sort()
    return round(slopes[len(slopes) // 2], 4) if len(slopes) >= TILT_PAIRS else 0.0


def owners(lines: list[dict], cols: list[float], codes: list[dict], tilt: float = 0.0) -> list[tuple]:
    """Each figure's row: (column, figure line, code line), one row per figure.

    A figure is printed beside its label's last line, so it may sit a line below its code
    when the label wraps; and on a page scanned askew, a column far from the codes sits
    higher or lower than they do. So, column by column from the codes outwards, the
    column's offset from the codes is the median of its figures' offsets from the code
    the previous column's offset points them to (a skew grows with x; the first column
    starts from none). The page's tilt (tilt_of) is where each
    column's search starts: the offset before it, plus the tilt times the way across, so a
    column half a line off its codes is not taken for the row below. A figure beside a label line that continues the one above belongs
    to the nearest code above it; any other, to the nearest code once the offset is taken
    off, within the band a code's own line allows. Of two figures one row gets in a
    column, the nearer is kept."""
    if not codes:
        return []
    x_code = max(c["box"][2] for c in codes)
    figs = [[] for _ in cols]
    labels = []
    for ln in lines:
        b, text = ln["box"], ln["text"].strip()
        if not b or any(ln is c for c in codes):
            continue
        if b[0] > min(c["box"][2] for c in codes) and in_cell(text):
            k = min(range(len(cols)), key=lambda i: abs(cols[i] - b[2]))
            if abs(cols[k] - b[2]) <= COL_GAP:
                figs[k].append(ln)
                continue
        if b[2] < min(cols) - 100:
            labels.append(ln)

    line_h = sorted(c["box"][3] - c["box"][1] for c in codes)[len(codes) // 2]

    def nearest(y):
        return min(codes, key=lambda c: abs(mid(c["box"]) - y))

    def wrapped(f):
        """Beside a label line that continues the one above (the leftmost line at its height).
        Measured on a text line's height at least: a dash's box is a few px tall."""
        h = max(f["box"][3] - f["box"][1], line_h)
        beside = [ln for ln in labels if abs(mid(ln["box"]) - mid(f["box"])) <= 0.35 * h]
        return bool(beside) and continues(min(beside, key=lambda ln: ln["box"][0])["text"].strip())

    out, shift, shifts = [], 0.0, {}
    x_was = sorted((c["box"][0] + c["box"][2]) / 2 for c in codes)[len(codes) // 2]
    for k in sorted(range(len(cols)), key=lambda i: abs(cols[i] - x_code)):
        xf = sorted((f["box"][0] + f["box"][2]) / 2 for f in figs[k])
        x_at = xf[len(xf) // 2] if xf else cols[k]
        shift += tilt * (x_at - x_was)
        x_was = x_at
        offs = sorted(mid(f["box"]) - mid(nearest(mid(f["box"]) - shift)["box"])
                      for f in figs[k] if not wrapped(f))
        if offs:
            shift = offs[len(offs) // 2]
        got = {}
        for f in figs[k]:
            y = mid(f["box"]) - shift
            c = nearest(y)
            h = c["box"][3] - c["box"][1]
            reach = 0.85 * h                          # a code's line and a third of one each side
            if abs(mid(c["box"]) - y) > 0.35 * h and wrapped(f):
                above = [c2 for c2 in codes if mid(c2["box"]) < y]
                if above:
                    c, reach = above[-1], 3.5 * h     # a label of up to four lines
            if abs(mid(c["box"]) - y) > reach:
                continue
            if f["box"][0] <= c["box"][2]:
                continue
            d = abs(mid(c["box"]) - y)
            if id(c) not in got or d < got[id(c)][0]:
                got[id(c)] = (d, f, c)
        out += [(k, f, c) for _, f, c in got.values()]
        shifts[k] = shift
    return out + orphans(figs, codes, labels, out, shifts)


ITEM_RE = re.compile(r"(?:[IVX]{1,4}|\d{1,2}(?:\.\d{1,2})?|[A-Za-z])\s?[.)]\s|[-–+*]\s")


def orphans(figs: list[list], codes: list[dict], labels: list[dict], out: list,
            shifts: dict) -> list[tuple]:
    """Figures no code reached, given to the one row they can belong to.

    A label that wraps puts its figures on its last line, which need not start in lower
    case ("TNDN"); a tall cell puts them at its top, with the code alone at its bottom.
    Either way the figures sit between two codes, or below a page's last, beyond a code
    line's reach. They go to the code above or below them that holds no figure in any
    column, when exactly one of the two is so, within a label of four lines, and only on
    the label's evidence: for the code above, the label line beside the figures continues
    a label (it starts in lower case or with a short abbreviation, never with an item's
    number or a dash) or starts under the code's label text, past its item's number; for
    the code below, one label line stands beside the figures, starting no item, and
    beside the code none (a note or a bare item number aside) or the label's last line,
    in lower case, at most a line and a half below.
    A row whose code was not read leaves figures between two codes too, and a neighbour
    whose dashes were not read looks free; its label starting a new item keeps it so.
    Given so, a row is free no longer, and the figures left are gone over again: of two
    wrapped rows one under the other, each with its figures above its code, the second's
    stand between two free codes until the first has its own."""
    owned = {id(f) for _, f, _ in out}
    full = {id(c) for _, _, c in out}

    def bare(ln):
        m = ITEM_RE.match(text(ln) + " ")
        return bool(m) and m.end() >= len(text(ln))

    xs = sorted(c["box"][0] for c in codes)
    labels_left = bool(xs) and 2 * sum(ln["box"][2] <= xs[len(xs) // 2] for ln in labels) > len(labels)

    def beside(y, h, code=None):
        """The leftmost label line level with y; level with a code, an item's bare number
        and, where labels stand left of the codes, a note right of it are passed over."""
        near = [ln for ln in labels if abs(mid(ln["box"]) - y) <= 0.5 * h
                and not (code and (bare(ln) or labels_left and ln["box"][0] >= code["box"][2]))]
        return min(near, key=lambda ln: ln["box"][0]) if near else None

    def text(ln):
        return ln["text"].strip() if ln else None

    def carries_on(t):
        if t is None or ITEM_RE.match(t):
            return False
        first = t.split()[0] if t.split() else ""
        return continues(t) or (first.isupper() and len(first) <= 5 and len(t.split()) <= 3)

    def under_text(ln, c, h):
        """The line starts under the text of the code's label, past its item's number: the
        label's next line, whatever its case ("Nhà nước")."""
        if ln is None or ITEM_RE.match(text(ln)):
            return False
        near = sorted((l for l in labels if abs(mid(l["box"]) - mid(c["box"])) <= 0.5 * h),
                      key=lambda l: l["box"][0])
        if not near:
            return False
        first, t = near[0], text(near[0])
        m = ITEM_RE.match(t + " ")
        if not m:
            return False
        if m.end() >= len(t):                       # the number alone, its text a line of its own
            if len(near) < 2:
                return False
            start = near[1]["box"][0]
        else:                                       # the number and text on one line
            start = first["box"][0] + (first["box"][2] - first["box"][0]) * m.end() / len(t)
        return abs(ln["box"][0] - start) <= 0.6 * h and ln["box"][0] > first["box"][0] + 0.5 * h

    def evidence(f, y, c):
        h = c["box"][3] - c["box"][1]
        at_figs, at_code = beside(y, h), beside(mid(c["box"]), h, c if mid(c["box"]) > y else None)
        if mid(c["box"]) < y:                        # the code above: a wrapped label
            return carries_on(text(at_figs)) or under_text(at_figs, c, h)
        if at_figs is None:
            return False
        # a tall cell: the code alone at its bottom, or on its label's last line, which then
        # starts in lower case ("hạn"; a heading in capitals beside a total is no such line)
        # with the label's first line, no item of its own, at most a line and a half above
        return at_code is None or (continues(text(at_code)) and not ITEM_RE.match(text(at_figs))
                                   and mid(c["box"]) - y <= 2.5 * h)

    given = []
    while True:
        got = {}
        for k, col in enumerate(figs):
            for f in col:
                if id(f) in owned:
                    continue
                y = mid(f["box"]) - shifts.get(k, 0.0)
                above = [c for c in codes if mid(c["box"]) < y][-1:]
                below = [c for c in codes if mid(c["box"]) >= y][:1]
                free = [c for c in above + below if id(c) not in full
                        and abs(mid(c["box"]) - y) <= 3.5 * (c["box"][3] - c["box"][1])
                        and f["box"][0] > c["box"][2]]
                free = [c for c in free if evidence(f, y, c)] if len(free) == 1 else []
                if len(free) == 1 and (len(above + below) == 2 or free == above):   # or a page's last
                    got.setdefault((k, id(free[0])), []).append((f, free[0]))
        new = [(k, *v[0]) for (k, _), v in got.items() if len(v) == 1]   # two for one cell: neither
        if not new:
            return given
        given += new
        owned |= {id(f) for _, f, _ in new}
        full |= {id(c) for _, _, c in new}


def trail_codes(lines: list[dict], codes: list[dict], x0: float, x1: float) -> list[dict]:
    """A label read on one line with the code printed right of it ("Doanh thu ... 10"): the
    line ends in the codes' column (x0, x1) with 2-3 digits, so the code is split off and
    joins the codes. Only where the codes' column is known, so a note number stays a label's."""
    out = []
    for ln in lines:
        m = TRAIL_LABEL_RE.fullmatch(ln["text"].strip())
        b = ln["box"]
        if ln in codes or not m or not b or not x0 <= b[2] <= x1 or b[0] >= x0:
            out.append(ln)
            continue
        cw = (b[2] - b[0]) / max(len(ln["text"].strip()), 1)
        cut = b[2] - cw * len(m.group(2))
        code = {**ln, "text": m.group(2), "box": [cut, b[1], b[2], b[3]], "split": True}
        out += [{**ln, "text": m.group(1), "box": [b[0], b[1], cut - cw, b[3]], "split": True}, code]
        codes.append(code)
    return out


def rows_of(lines: list[dict], cols: list[float], known: tuple | None = None,
            tilt: float = 0.0) -> list[dict]:
    """Rows anchored on codes. A row's label is its words left of the values (left of the
    code, or right of it when the code comes first); its note is a short reference."""
    if not cols:
        return []
    codes = code_column(lines, cols, known)
    if codes:                                       # a code read as [?] still anchors its row
        x0 = min(c["box"][0] for c in codes) - 30
        x1 = max(c["box"][2] for c in codes) + 30
        lines = trail_codes(lines, codes, x0, x1)
        codes += [ln for ln in lines if ln["text"].strip() == "[?]"
                  and x0 <= (ln["box"][0] + ln["box"][2]) / 2 <= x1]
    codes = sorted(codes, key=lambda ln: mid(ln["box"]))
    owner = owners(lines, cols, codes, tilt)
    rows = []
    for c in codes:
        y0, y1 = c["box"][1], c["box"][3]
        h = y1 - y0
        band = (y0 - 0.35 * h, y1 + 0.35 * h)
        values = [None] * len(cols)
        label, note = [], []
        for k, f, o in owner:
            if o is c:
                text = f["text"].strip()
                values[k] = {"text": text, "value": value_of(text) if f["sure"] else None,
                             "sure": f["sure"], "box": f["box"],
                             **({"look": f["look"]} if f.get("look") else {})}
        for ln in lines:
            b = ln["box"]
            if not b or ln is c or not band[0] <= mid(b) <= band[1]:
                continue
            text = ln["text"].strip()
            if b[0] > c["box"][2] and in_cell(text) \
                    and min(abs(x - b[2]) for x in cols) <= COL_GAP:
                continue                            # a figure: placed by owners()
            if b[2] >= min(cols) - 100:
                continue
            if b[0] >= c["box"][2] and NOTE_RE.fullmatch(text):
                note.append(text)
            else:
                label.append((b[0], text))
        code = c["text"].strip()
        rows.append({"code": code if CODE_RE.fullmatch(code) else None,
                     "code_sure": c["sure"] and bool(CODE_RE.fullmatch(code)),
                     "y": round(mid(c["box"])), "code_box": [round(v) for v in c["box"]],
                     "label": " ".join(t for _, t in sorted(label)), "note": " ".join(note),
                     "values": values})
    return rows


# Lines over a column that are no heading of it, matched on fold(text). The statement's
# title, "(tiếp theo)", the method, the form number, the rest of a circular's line:
NOT_HEADING_RE = re.compile(
    r"\bbao cao (tinh hinh|ket qua|luu chuyen|tai chinh)|\bbang can doi\b|\bluu chuyen tien te\b"
    r"|\bket qua (hoat dong )?(san xuat )?kinh doanh\b|\btinh hinh tai chinh\b|\btiep theo\b"
    r"|\bphuong phap (gian|truc) tiep\b|^mau( so)?\b|\bmau so b\b|\bb ?0?[1-9] ?a? ?dn\b"
    r"|\bbtc\b|^ngay .*\bcua\b|^tai chinh$")
# the circular that prescribes the form, found with one letter of a phrase misread
CIRCULAR = ("thong tu", "bo tai chinh", "bo truong", "ban hanh theo")
MONTH_FROM_RE = re.compile(r"\bthang tu\b(?! so\b)")   # "tháng từ", one letter from "thông tư"
PERIOD_START_RE = re.compile(r"(cho|ky ke toan)\b")
FORM_NO_RE = re.compile(r"\bb ?0?[1-9] ?a? ?dn\b")   # "B [?]a-DN": the masked digit stands in
DATED_RE = re.compile(r"\bnam 20\d\d\b|\b\d\d? \d\d? 20\d\d\b")
# the company's name or address at the head of the page; "Công ty" alone can head a column
LETTERHEAD_RE = re.compile(r"^(don vi\W+)?(tong )?cong ty (co phan|cp|tnhh)\b|^dia chi\b")
AMOUNT_RE = re.compile(r"\(?-?\d{1,3}([.,]\d{3})+\)?")   # a figure of the first row, not a heading
COLUMN_NO_RE = re.compile(r"\(?[1-9]\)?")   # "(4)" under a heading: read after "Quý" it names one
# the words headings are made of, without tone marks: an unsure line with any other word
# was misread, and what was printed there is not known
HEADING_WORDS = frozenset("""
    toi lieu so cuoi dau nam ky quy qui thang ngay nay truoc sau tai luy ke tu den ket thuc nien do
    vnd dong viet trieu ty ngan nghin usd don vi tinh dvt lk phan loai lai trinh bay sanh
    kiem toan da duoc dieu chinh soat xet chua hop nhat rieng me cong cho hoat dong giua
    giai doan theo va cua bao cao het ki mot hai ba bon chin muoi i ii iii iv""".split())


def near(phrase: str, text: str) -> bool:
    """Whether phrase stands in text with at most one letter wrong, missing or added."""
    row = list(range(len(phrase) + 1))
    for c in text:
        diag = 0                                    # a match may start anywhere in text
        for i, p in enumerate(phrase, 1):
            diag, row[i] = row[i], min(diag + (p != c), row[i] + 1, row[i - 1] + 1)
        if row[-1] <= 1:
            return True
    return False


def not_heading(text: str) -> bool:
    """A line that names the company, the statement, its form, its circular or its period, or
    is a figure or the column's number. A period line starts "Cho" and gives the year; "Cho năm kết thúc ngày" over
    two columns does not."""
    t = fold(text)
    phrases = MONTH_FROM_RE.sub(" ", t)
    return bool(NOT_HEADING_RE.search(t) or FORM_NO_RE.search(fold(text.replace("[?]", "1")))
                or LETTERHEAD_RE.match(t) or AMOUNT_RE.fullmatch(text.strip())
                or COLUMN_NO_RE.fullmatch(text.strip()) or any(near(p, phrases) for p in CIRCULAR)
                or PERIOD_START_RE.match(t) and (DATED_RE.search(t) or "[?]" in text))


UNIT_WORDS_RE = re.compile(r"\b(don vi( tinh)?|dvt|trieu|nghin|ngan|ty|vnd|vn( d)?|dong( viet nam)?)\b")


def unit_label(text: str) -> bool:
    """"Đơn vị tính: ...", "ĐVT ..." or "Đơn vị: VND": the table's unit, which the statement
    gives apart. It is no column's heading."""
    t = fold(text)
    return near("don vi tinh", t) or bool(re.search(r"\bdvt\b", t)
                                          or re.fullmatch(r"don vi( (vnd|vn d|dong|trieu|nghin|ngan|ty|usd|viet|nam))*", t))


def unit_line(text: str) -> bool:
    """"Đơn vị tính: ..." or a lone "VND", with a letter misread or not: it names no period."""
    t = fold(text)
    return near("don vi", t) or len(t) <= 4 and near("vnd", t)


def column_number(text: str, box: list) -> bool:
    """Marks with no letter or digit, at most 1.6 times as wide as high: a column's number
    misread. A year left unread is wider."""
    return "[?]" in text and not re.search(r"[^\W_]|/", text.replace("[?]", "")) \
        and box[2] - box[0] <= 1.6 * (box[3] - box[1])


def group_of(box: list, placed: list[list], lefts: list, cols: list[float],
             others: list[list] = ()) -> int | None:
    """The first of the two neighbouring columns a line is printed over together, or None.

    Both columns have heading lines of their own below it (over the figures, and more than a
    unit: a unit or the note column's heading sits elsewhere). Its middle is halfway between
    theirs or between the two columns' figures (a filing may centre it on either), or within a
    fifth of the distance of that, where a line of one column alone is half of it off. Nothing
    stands beside it over either column (others: the other lines' boxes), as the lines of two
    columns' own wrapped headings do. It is at most two of its heights above the columns' own
    lines, is not much wider than the two columns, and does not cross another pair's line. A
    further line over the same two (a wrapped one) is at most one height above."""
    h = box[3] - box[1]
    lefts = [2 * cols[k] - cols[k + 1] if x is None and k + 1 < len(cols) else x
             for k, x in enumerate(lefts)]
    if lefts[-1] is None and len(cols) > 1:
        lefts[-1] = cols[-2]
    best = None
    for k in range(len(cols) - 1):
        own, gaps, grouped = [], [], False
        for j in (k, k + 1):
            below = [x for x in placed[j] if (x["box"][1] + x["box"][3]) / 2 >= box[3] - 0.3 * h]
            mine = [m for x in below if x["pair"] is None and UNIT_WORDS_RE.sub(" ", fold(x["text"])).strip()
                    for m in [(x["box"][0] + x["box"][2]) / 2] if lefts[j] <= m <= cols[j] + 30]
            if not mine or any(x["pair"] not in (None, k) for x in below):
                break
            own.append(statistics.median(mine))
            gaps.append(min(x["box"][1] for x in below) - box[3])
            grouped |= any(x["pair"] == k for x in below)
        else:
            low, high = sorted((sum(own) / 2, sum(lefts[k:k + 2] + cols[k:k + 2]) / 4))
            m = (box[0] + box[2]) / 2
            off = max(low - m, m - high, 0) / max(own[1] - own[0], 1)
            beside = any(min(o[3], box[3]) - max(o[1], box[1]) > 0.5 * min(o[3] - o[1], h)
                         and lefts[k] <= (o[0] + o[2]) / 2 <= cols[k + 1] + 30 for o in others)
            if off <= 0.2 and not beside and min(gaps) <= (1 if grouped else 2) * h \
                    and box[2] - box[0] <= 1.15 * (cols[k + 1] - lefts[k]) \
                    and (best is None or off < best[0]):
                best = off, k
    return best and best[1]


# a year or date, read or not, also as "31.12.25", "Quý 1/26" or "Q1/26": a line with one is
# true of one period only
MASKED_YEAR_RE = re.compile(r"\bn[aă]m \[\?\]|\[\?\]/|\d/\d\d?/\[\?\]|^\W*\[\?\]\W*$", re.IGNORECASE)
YEAR_OR_DATE_RE = re.compile(r"(?<!\d)20\d\d(?!\d)|\d/\d\d?/\d"
                             r"|(?<![\d.])[0-3]?\d\.[01]?\d\.[23]\d(?![\d.]\d|\d)"
                             r"|\bq(u[yýỳỷỹỵ])? ?([1-4]|[iv]+) ?/ ?\d\d(?!\d)", re.IGNORECASE)
# day, month and year, with "/", "." or in words; a figure or a circular's number is not one
DATE_RE = re.compile(r"(?<![\d.,/])([0-3]?\d)(/|\.| tháng )([01]?\d)(/|\.| năm | )"
                     r"(20\d\d|[23]\d)(?![\d/]|[.,]\d)", re.IGNORECASE)
YEAR_RE = re.compile(r"(?<!\d)20\d\d(?!\d)")
# an earlier period in words. "Trước kiểm toán" names no period
AUDIT_RE = re.compile(r"\b(truoc|sau) (khi )?(kiem toan|soat xet)\b")
BEFORE_RE = re.compile(r"\btruoc\b|\bcung (ky|ki)\b|\bso sanh\b|\blast\b")
# the start of the year or period, unless it is where a sum from then on starts
START_RE = re.compile(r"(?<!tu )(?<!thang )(?<!luy ke )\bdau (nam|ky|ki|quy)\b")
# a "Quý" or "Năm" that its number has not followed
WAITS_RE = re.compile(r"^(quy|qui|nam|thang)$|\b((quy|qui) ([ivx]+|\d)|thang \d\d?) nam$")


# a quarter whose number was not read, with its year, read or not, or without one
QUARTER_UNREAD_RE = re.compile(r"quý\s*\[\?\](\s*(/|\snăm\s)\s*(20\d\d|\[\?\]))?", re.IGNORECASE)


# "Quý 1V": the digit 1 typed for the letter I; no other quarter is meant
QUARTER_TYPO_RE = re.compile(r"\b(quý\s*)1(v)\b", re.IGNORECASE)
# "Quý /": the letter I read as a slash, where nothing else can be meant: the whole heading,
# or its start with a year after it, or before "- Năm". Not before a digit ("Quý /2001"), where
# the number itself may be missing, nor where the slash is an "or" ("Số cuối quý / năm")
QUARTER_SLASH_RE = re.compile(r"^(quý\s+)/(?=\s*(?:$|năm\s+(?:\d|nay\b|trước\b)))"
                              r"|\b(quý\s+)/(?=\s*-\s*năm\b)", re.IGNORECASE)


def dated(text: str) -> bool:
    return bool(YEAR_OR_DATE_RE.search(text) or MASKED_YEAR_RE.search(text))


def before(text: str) -> bool:
    return bool(BEFORE_RE.search(AUDIT_RE.sub(" ", fold(text))))


def from_start(text: str) -> bool:
    return bool(START_RE.search(fold(text)))


def latest(text: str) -> tuple | None:
    """The latest date in a heading as (year, month, day), else its latest year."""
    found = [(int(y) + 2000 * (len(y) == 2), int(m), int(d)) for d, _, m, _, y in DATE_RE.findall(text)] \
        or [(int(y), 0, 0) for y in YEAR_RE.findall(text)]
    return max(found, default=None)


def prior_of(own: list[str]) -> list[int]:
    """Which of two columns, by their own headings, hold an earlier period than the current
    one: those that say so in words ("trước" before "đầu năm"); else the one with the
    earlier date, or the second when one is dated and the other's year is unread."""
    said = [j for j, t in enumerate(own) if before(t)] \
        or [j for j, t in enumerate(own) if from_start(t)]
    if said:
        return said if len(said) == 1 else []
    a, b = map(latest, own)
    if a and b:
        return [] if a == b else [int(b < a)]
    return [1] if (a or b) and "[?]" in own[a is not None] else []


def goes_on(text: str) -> bool:
    """Whether a line carries on the one above it: it starts with no capital, or is all
    capitals."""
    return not text[:1].isupper() or text.isupper()


def off_header(placed: list[list], lines: list, first_row_y: float | None) -> None:
    """Takes a page's running header or title ("Quý 1/2026" at its right edge) off the last
    column, and off one whose other lines say it is an earlier period, in words or by naming
    an earlier year: a year or date that stands over
    every line of the other columns, unit lines aside, with a clear space under it. A
    column's own heading reaches down to the level of the others'. With no line on another
    column, only a last column's single line counts, unit lines aside, with a space of its
    own height between it and whatever is printed under it."""
    for j, column in enumerate(placed):
        others = [o for m, p in enumerate(placed) if m != j for o in p if not unit_line(o["text"])]
        if not others:
            named = [x for x in column if not unit_line(x["text"])]
            if j and j == len(placed) - 1 and len(named) == 1 and dated(named[0]["text"]) \
                    and not before(named[0]["text"]) and not from_start(named[0]["text"]):
                b = named[0]["box"]
                under = min((o["box"][1] for o in lines                  # "VND" and the like too
                             if o["box"][1] >= b[3] - 0.3 * (b[3] - b[1])
                             and o["box"][0] < b[2] and o["box"][2] > b[0]), default=first_row_y)
                if under - b[3] >= b[3] - b[1]:
                    placed[j] = [x for x in column if x is not named[0]]
            continue
        top = min(o["box"][1] for o in others)
        blocks = []                                 # lines with no clear space between them
        for x in sorted(column, key=lambda x: x["box"][1]):
            last = blocks and max(blocks[-1], key=lambda y: y["box"][3])
            small = last and min(y["box"][3] - y["box"][1] for y in (x, last))
            if last and x["box"][1] - last["box"][3] <= 0.65 * small:
                blocks[-1].append(x)
            else:
                blocks.append([x])
        for block in blocks:
            if max(x["box"][3] - 0.3 * (x["box"][3] - x["box"][1]) for x in block) > top:
                break
            rest = [x["text"] for x in column if x not in block]
            own, over = (max((latest(t)[0] for t in texts if latest(t)), default=None)
                         for texts in (rest, [x["text"] for x in block]))
            earlier = any(before(t) or from_start(t) for t in rest) \
                or bool(own and over and own < over)
            if j == len(placed) - 1 or earlier:
                placed[j] = [x for x in placed[j] if x not in block or not dated(x["text"])
                             or before(x["text"]) or from_start(x["text"])]


def running_header(lines: list[dict], first_row_y: float) -> list:
    """The boxes of a page's running header: the lines stacked with no clear space under a
    line naming the report ("Báo cáo tài chính ...")."""
    stack = []
    for ln in sorted((ln for ln in lines if ln["box"] and mid(ln["box"]) < first_row_y - 20),
                     key=lambda ln: ln["box"][1]):
        b = ln["box"]
        if "bao cao tai chinh" in fold(ln["text"]) or any(
                m[1] < b[1] and b[1] - m[3] <= 0.65 * min(b[3] - b[1], m[3] - m[1])
                and b[0] < m[2] and b[2] > m[0] for m in stack):
            stack.append(b)
    return stack


def apart(placed: list[list]) -> None:
    """Takes a merged heading not known to be inside the table (no drawn top was found) off a
    column it is not true of. Where one of the two columns is an
    earlier period (prior_of), a shared line holding a year or date, with the lines it wraps
    over, is not that column's. A shared line with an unread year, over two columns that each
    have a date of their own, is neither's: it is not needed, and would empty both."""
    for k in range(len(placed) - 1):
        shared = sorted((x for x in placed[k] if x["pair"] == k and not x["inside"]),
                        key=lambda x: x["box"][1])
        if not shared:
            continue
        own = [" ".join(x["text"] for x in sorted(placed[j], key=lambda x: x["box"][1])
                        if x["pair"] is None) for j in (k, k + 1)]
        phrases = []
        for x in shared:
            if phrases and goes_on(x["text"]):
                phrases[-1].append(x)
            else:
                phrases.append([x])
        for phrase in phrases:
            text = " ".join(x["text"] for x in phrase)
            if not dated(text):
                continue
            out = prior_of(own)
            if MASKED_YEAR_RE.search(text) and all(map(latest, own)):
                out = [0, 1]
            for j in out:
                placed[k + j] = [x for x in placed[k + j] if x not in phrase]


def under_headings(above: list[tuple], cols: list[float], lefts: list, top: float) -> bool:
    """Whether a drawn top is the line under the headings and not the table's: no line below
    it stands over the columns, and just above it lines of two columns stand side by side. A
    page's header over a table with no heading row is not split that way. above: (box, text)
    of the lines over the table's first row."""
    start = cols[0] - 300 if lefts[0] is None else lefts[0]
    over = [b for b, t in above if b[2] > start and b[0] < cols[-1] + 60 and not unit_line(t)]
    if any(mid(b) >= top - 10 for b in over):
        return False
    close = [(b, min(range(len(cols)), key=lambda k: abs(cols[k] - b[2]))) for b in over
             if top - b[3] <= 3 * (b[3] - b[1])]
    return any(j != k and a[2] <= b[0] and min(a[3], b[3]) > max(a[1], b[1])
               for a, j in close for b, k in close)


def in_heading_row(part: list[dict], placed: list[list]) -> bool:
    """Whether a surely read merged heading over two other columns stands level with these
    merged lines, as in a table's row of merged headings."""
    return any(x["sure"] and x["pair"] is not None and x["pair"] != y["pair"]
               and min(x["box"][3], y["box"][3]) > max(x["box"][1], y["box"][1])
               for column in placed for x in column for y in part)


def headings_of(lines: list[dict], cols: list[float], first_row_y: float | None,
                rows: list[dict] = (), rules: list[tuple] = (), tilt: float = 0.0,
                unread: list | None = None) -> tuple[list, list, list, list]:
    """Per value column, the column's own heading and the text of the merged cell over it (""
    where there is none), and whether all of each was read surely: (headings, merged, sure,
    merged_sure). A merged "Quý [?]" is given from below a drawn top, or else beside a
    merged heading (in_heading_row). rules: the page's vertical rules (fs_lines.rules_of), when it has them, made
    with the same tilt. unread, when given, gets the box of each unsure line standing as a merged
    heading that is a quarter with its number not read (read_pdf.quarter_look)."""
    lefts = [min((r["values"][k]["box"][0] for r in rows if r["values"][k]), default=None)
             for k in range(len(cols))]
    top = border_top(rules, cols) if rules else None
    above = []
    for ln in lines:
        if ln.get("day"):
            continue
        ln = ln.get("whole", ln)
        b = ln["box"]
        if not b or first_row_y is None or mid(b) >= first_row_y - 20 or mid(b) < first_row_y - 500:
            continue
        text = ln["text"].strip()
        if not_heading(text) or text == "[?]" and b[2] - b[0] >= WIDE:  # or a figure, unread
            continue
        above.append((ln, text))
    units = [ln["box"] for ln, text in above if unit_label(text)]
    flat = (lambda b: levelled(b, tilt, cols[0], first_row_y)) if top is not None else (lambda b: b)
    if top is not None and under_headings([(flat(ln["box"]), t) for ln, t in above], cols, lefts, top):
        top, flat = None, lambda b: b
    if top is not None:
        above = [(ln, t) for ln, t in above if mid(flat(ln["box"])) >= top - 10]
    elif len(units) == 1:           # above the unit line, or a bare unit beside it: outside
        u = units[0]
        above = [(ln, t) for ln, t in above if ln["box"][3] > u[1] + 0.3 * (u[3] - u[1])
                 and not (unit_line(t) and mid(ln["box"]) < u[3])]
    if top is None and not units:
        header = running_header(lines, first_row_y) if above else []
        kept = [ln["box"] for ln, t in above if ln["box"] not in header and not unit_line(t)]
        # a header line has a heading under it; else the stack is the column's own heading
        above = [(ln, t) for ln, t in above if ln["box"] not in header or not any(
            k[1] >= ln["box"][3] and k[0] < ln["box"][2] and k[2] > ln["box"][0] for k in kept)]
    above = [(ln, t) for ln, t in above if not unit_label(t)]
    placed = [[] for _ in cols]
    for ln, text in sorted(above, key=lambda a: -mid(a[0]["box"])):
        b = ln["box"]
        words = re.findall(r"[a-z]+", fold(text))
        cell = cell_of(rules, cols, lefts, flat(b), top) if top is not None else None
        if cell and len(cell) > 1:
            # headings side by side in an open cell are the columns' own, not one over both;
            # so is a lone line that stands within the figures of the first or last column
            x0, _, x1, _ = flat(b)
            own = any(max(cols[k] - 300, cols[k] - 150 if lefts[k] is None else lefts[k]) - 30 <= x0
                      and x1 <= cols[k] + 30 for k in (cell[0], cell[-1]))
            beside = any((flat(o["box"])[0] >= x1 or flat(o["box"])[2] <= x0) and not unit_line(t)
                         and cell_of(rules, cols, lefts, flat(o["box"]), top) == cell
                         for o, t in above)
            if own or beside:
                x = (x0 + x1) / 2
                cell = [min(cell, key=lambda k: abs(cols[k] - (150 if lefts[k] is None
                                                             else cols[k] - lefts[k]) / 2 - x))]
        if cell is None:
            # a unit is no group's name; a line whose first word comes again is two read as one
            named = "[?]" in text or UNIT_WORDS_RE.sub(" ", fold(text)).strip()
            if named and not unit_line(text) and words[:1] not in [[w] for w in words[1:]]:
                others = [o["box"] for o, t in above if o is not ln and not unit_line(t)]
                pair = group_of(b, placed, lefts, cols, others)
                if pair is not None:
                    cell = [pair, pair + 1]
        if cell is None:
            for k, x in enumerate(cols):
                at_edge = b[0] <= x <= b[2] + 60 and b[2] >= x - 450
                centred = lefts[k] is not None and lefts[k] <= (b[0] + b[2]) / 2 <= x \
                    and b[2] - b[0] <= 1.2 * (x - lefts[k])
                if at_edge or centred:
                    cell = [k]
                    break
        if not cell:
            continue
        line = {"box": b, "text": text, "sure": ln["sure"], "inside": top is not None,
                "pair": cell[0] if len(cell) > 1 else None}
        for k in cell:
            placed[k].append(line)
    if top is None:
        off_header(placed, lines, first_row_y)
    apart(placed)
    if unread is not None:
        for x in (x for column in placed for x in column):
            if x["pair"] is not None and not x["sure"] and QUARTER_UNREAD_RE.fullmatch(x["text"]) \
                    and x["box"] not in unread:
                unread.append(x["box"])
    levels = [], [], [], []                             # own, merged, own sure, merged sure
    for o in placed:
        o = sorted(o, key=lambda x: (x["box"][1], x["text"]))
        # a narrow mark is a column's number, unless the line above it waits for one
        kept, waits = [], False
        for x in o:
            if not column_number(x["text"], x["box"]):
                waits = bool(WAITS_RE.search(fold(x["text"])))
            elif not waits:
                continue
            kept.append(x)
        # a column's own line above its merged heading is not in the table's heading
        head = min((x["box"][1] for x in kept if x["pair"] is not None), default=None)
        kept = [x for x in kept if x["pair"] is not None or head is None or mid(x["box"]) > head]
        for level, part in enumerate(([x for x in kept if x["pair"] is None],
                                      [x for x in kept if x["pair"] is not None])):
            bad = [x for x in part if not x["sure"]
                   and set(re.findall(r"[a-z]+", fold(x["text"]))) - HEADING_WORDS]
            misread = any(not unit_line(x["text"]) for x in bad)
            part = [x for x in part if x not in bad]
            # "này" first: the end of a wrapped line whose start went elsewhere
            misread = misread or bool(part) and part[0]["text"].lower().split()[:1] == ["này"]
            joined = "" if misread else " ".join(x["text"] for x in part)
            joined = QUARTER_TYPO_RE.sub(lambda m: m[1] + ("I" if m[2] == "V" else "i") + m[2], joined)
            joined = QUARTER_SLASH_RE.sub(lambda m: m[0][:-1] + "I", joined)
            # alone and without a drawn top, it may be the page's header
            if level and top is None and QUARTER_UNREAD_RE.fullmatch(joined) \
                    and not in_heading_row(part, placed):
                joined, misread = "", True
                if bare_year(levels[0][-1]):    # the quarter's, not a full year's
                    levels[0][-1] = ""
            levels[level].append(joined)
            levels[level + 2].append(not misread and all(x["sure"] for x in part))
    return levels


LEVELS = (("headings", "sure"), ("merged_headings", "merged_sure"))


def drop_same(columns: list[dict], masked: bool) -> None:
    """Two columns of a page with the same merged and own heading cannot be told apart: both
    are left empty. Unit words name no period and are not compared, and every merged "Quý [?]"
    is the same one, whatever its year. Before the masked years are filled, a column that
    still has one is passed over."""
    for c in columns:
        texts = list(zip(c["merged_headings"], c["headings"]))
        keys = [tuple(("quy", "[?]") if level == 0 and QUARTER_UNREAD_RE.fullmatch(h)
                      else tuple(UNIT_WORDS_RE.sub(" ", fold(h)).split() or fold(h).split())
                      for level, h in enumerate(t)) for t in texts]
        same = [any(k) and keys.count(k) > 1 and (masked or not any("[?]" in h for h in t))
                for k, t in zip(keys, texts)]
        for text, sure in LEVELS:
            c[text] = ["" if d else h for d, h in zip(same, c[text])]
            if sure in c:
                c[sure] = [s and not d for s, d in zip(c[sure], same)]


# a quarter named in a title or page header: with its year, or among the words of a report's title
TITLE_QUARTER_RE = re.compile(r"\bqu[ýíy]\s*(iv|i{1,3}|0?[1-4])\b(?:\s*(?:[/.\-]|năm)\s*(20\d\d)\b)?", re.IGNORECASE)
TITLE_WORDS_RE = re.compile(r"bao cao|nien do|tai chinh|ket thuc")
# the day a period ends on, after the word that says so (accents removed)
END_RE = re.compile(r"\b(?:den|tai|ket thuc)(?:\s+het)?(?:\s+ngay)?\s*(\d{1,2})\s*(?:thang|[/.\-])\s*(\d{1,2})"
                    r"\s*(?:nam|[/.\-])\s*(20\d\d)")
QUARTER_ENDS = {(31, 3): 1, (30, 6): 2, (30, 9): 3, (31, 12): 4}
NUMERALS = {"i": 1, "ii": 2, "iii": 3, "iv": 4}
# words that make a line speak of another period than the report's
OTHER_PERIOD_RE = re.compile(r"so voi|cung ky|truoc|dau nam|dau ky")
# a financial year that is not the calendar year
FISCAL_RE = re.compile(r"(?:nien do|tai chinh)\D{0,20}20\d\d\s*-\s*20\d\d|(?:nien do|nam tai chinh)"
                       r".*(?:tu (?:ngay )?0?1\s*(?:/|thang )\s*0?(?:4|7|10)\b|ket thuc\D*(?:31\s*(?:/|thang )\s*0?3"
                       r"|30\s*(?:/|thang )\s*0?(?:6|9))\b)")


def plain(text: str) -> str:
    """Lower case without accents, every other mark kept."""
    return "".join(c for c in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(c) != "Mn"
                   ).replace("đ", "d")


def quarter_clues(lines: list[tuple]) -> dict:
    """What a report's titles and page headers say of its quarter. lines: (text, sure) of the
    lines above the figures on its pages. {"named": the quarters named in them, "ends": the
    quarters whose last day they give as a period's end, "years": the years beside either,
    "fiscal": whether a financial year other than the calendar year is spoken of}. Only surely
    read lines name a quarter or an end; any line may speak of a financial year."""
    out = {"named": set(), "ends": set(), "years": set(), "fiscal": False}
    for text, sure in lines:
        bare = plain(text)
        out["fiscal"] = out["fiscal"] or bool(FISCAL_RE.search(bare))
        if not sure or OTHER_PERIOD_RE.search(bare):
            continue
        for m in TITLE_QUARTER_RE.finditer(unicodedata.normalize("NFC", text)):
            if m[2] or TITLE_WORDS_RE.search(bare):
                out["named"].add(NUMERALS.get(m[1].lower()) or int(m[1]))
                if m[2]:
                    out["years"].add(int(m[2]))
        for day, month, year in END_RE.findall(bare):
            quarter = QUARTER_ENDS.get((int(day), int(month)))
            if quarter:
                out["ends"].add(quarter)
                out["years"].add(int(year))
    return out


def filing_quarter(clues: dict, columns: list[dict]) -> int | None:
    """The quarter a statement's unread merged headings are of, worked out from its report
    (quarter_clues): named, and its last day given, both the same one and no other. None when
    the financial year is not the calendar year, when a column of the statement names another
    quarter or the one before, when a page has more columns under unread quarters than the two
    of one heading, or when the columns' latest year is not one the report gives."""
    if clues["fiscal"] or len(clues["named"]) != 1 or clues["ends"] != clues["named"]:
        return None
    quarter = next(iter(clues["named"]))
    years = set()
    for c in columns:
        texts = c["headings"] + c["merged_headings"]
        for h in texts:
            years.update(int(y) for y in re.findall(r"20\d\d", h))
            if "quy truoc" in plain(h) or any((NUMERALS.get(n.lower()) or int(n)) != quarter
                                              for n, _ in TITLE_QUARTER_RE.findall(h)):
                return None
        if sum(bool(QUARTER_UNREAD_RE.fullmatch(h)) for h in c["merged_headings"]) > 2:
            return None
    if years and clues["years"] and max(years) not in clues["years"]:
        return None
    return quarter


def fill_masked(columns: list[dict], clues: dict | None = None) -> None:
    """A heading with a number left empty ("Năm [?]") is taken from another page of the
    statement when that page has as many columns, its heading of the same level over the
    same one was read surely and differs only in the numbers, and no other page says
    otherwise. Else empty.

    A merged "Quý [?]" is filled so too, unless the report's titles and headers (clues, from
    quarter_clues) name another quarter. One still unread, without a year of its own to read,
    is given the report's quarter (filing_quarter), or left as "Quý [?]".

    columns: one entry a page, {"x", "headings", "sure", "merged_headings", "merged_sure"};
    the two "sure" are used up here. Each gets "merged_how", per value column: "read" (the
    merged heading as read on its page), "filing" (a number of it taken from elsewhere in the
    filing), "unread" (it has "[?]"), "" (none). Columns of a page with the same headings are
    emptied before and after (drop_same)."""
    drop_same(columns, masked=False)
    named = clues["named"] | clues["ends"] if clues else set()
    taken = set()                                       # (column entry, value column) filled below
    for text, sure in LEVELS:
        read = [(len(c["x"]), k, h) for c in columns
                for k, (h, s) in enumerate(zip(c[text], c.pop(sure))) if s and "[?]" not in h]
        for n_c, c in enumerate(columns):
            for k, h in enumerate(c[text]):
                if "[?]" not in h:
                    continue
                quarter = text == "merged_headings" and QUARTER_UNREAD_RE.fullmatch(h)
                like = re.compile(r"\d+(?:[.,]\d+)*".join(re.escape(p) for p in h.split("[?]")))
                found = {o for n, j, o in read if n == len(c["x"]) and j == k and like.fullmatch(o)}
                value = found.pop() if len(found) == 1 else ""
                if quarter and value:
                    number = TITLE_QUARTER_RE.match(value)
                    if not number or named - {NUMERALS.get(number[1].lower()) or int(number[1])}:
                        value = ""
                if value and text == "merged_headings":
                    taken.add((n_c, k))
                c[text][k] = value or (h if quarter else "")
    quarter = filing_quarter(clues, columns) if clues else None
    if quarter:
        for n_c, c in enumerate(columns):
            for k, h in enumerate(c["merged_headings"]):
                if QUARTER_UNREAD_RE.fullmatch(h) and h.count("[?]") == 1:
                    c["merged_headings"][k] = h.replace("[?]", str(quarter))
                    taken.add((n_c, k))
    drop_same(columns, masked=True)
    for n_c, c in enumerate(columns):
        drop_bare_years(c)
        c["merged_how"] = ["" if not h else "unread" if "[?]" in h else
                           "filing" if (n_c, k) in taken else "read"
                           for k, h in enumerate(c["merged_headings"])]


BARE_YEAR_RE = re.compile(r"(nam )?20\d\d")


def bare_year(text: str) -> bool:
    """Whether a heading is only a year, unit words aside."""
    return bool(BARE_YEAR_RE.fullmatch(" ".join(UNIT_WORDS_RE.sub(" ", fold(text)).split())))


def drop_bare_years(column: dict) -> None:
    """On a page where a column has a merged heading, another without one whose own text is
    only a year is left empty: its "Quý" or "Lũy kế" was not read, and the year alone would
    say a full year."""
    if not any(column["merged_headings"]):
        return
    for k, text in enumerate(column["headings"]):
        if not column["merged_headings"][k] and bare_year(text):
            column["headings"][k] = ""


def layer_lines(pdf: str) -> dict[int, tuple[list[dict], tuple[float, float]]]:
    """Per page of a PDF: its text layer as lines with boxes at 300 dpi, and the page's size.

    A draft keeps a text-layer page as text alone. Its words are placed again here
    (pdftotext, as the page is shown), joined into lines by their middle's height, and a
    line is cut where a gap between words is wider than its type is high: a label, a note
    and two amounts on one printed row become four lines, as OCR gives them. These lines
    are exact, so all are sure."""
    from label_pages import read_pages
    k = 300 / 72
    out = {}
    for n, pg in enumerate(read_pages(pdf), 1):
        words = sorted(pg["words"], key=lambda w: ((w[1] + w[3]) / 2, w[0]))
        rows: list[list] = []
        for w in words:
            m, h = (w[1] + w[3]) / 2, w[3] - w[1]
            if rows and abs(m - rows[-1][0]) < 0.4 * h:
                rows[-1][1].append(w)
            else:
                rows.append([m, [w]])
        lines = []
        for _, ws in rows:
            ws.sort(key=lambda w: w[0])
            run = [ws[0]]
            for w in ws[1:] + [None]:
                if w is not None and w[0] - run[-1][2] <= run[-1][3] - run[-1][1]:
                    run.append(w)
                    continue
                box = [min(r[0] for r in run) * k, min(r[1] for r in run) * k,
                       max(r[2] for r in run) * k, max(r[3] for r in run) * k]
                lines.append({"text": " ".join(r[4] for r in run), "sure": True,
                              "box": [round(v) for v in box]})
                run = [w]
        out[n] = (lines, (pg["w"] * k, pg["h"] * k))
    return out


def begin(kind: str, found: tuple, lines: list[dict], height: float) -> dict:
    """A statement starting on this page: its form and unit from the page's top."""
    text = " ".join(ln["text"] for ln in lines if ln["box"][1] < 0.3 * height)
    form = FORM_RE.search(text) or FORM_SEEN.search(text)
    unit = UNIT_RE.search(text) or next((m for ln in lines if ln["box"][1] < 0.3 * height
                                         for m in [UNIT_ALONE.fullmatch(ln["text"].strip())] if m), None)
    return {"statement": kind, "form": form.group(0) if form else None,
            "form_2026": bool(re.search(NEW_FORM, found[1])) if kind == "B01" else None,
            "title": found[1], "unit": unit.group(1).strip() if unit else None,
            "pages": [], "columns": [], "rows": []}


def restarts(before: list[dict], rows: list[dict]) -> bool:
    """A page that holds the statement's codes again: half or more already seen.

    A continued page's codes are new ones; some filings print a statement twice (the
    quarter's and the year to date's, portrait and landscape), or reprint a page. Half,
    not any: a stray number read as a code (in an address, say) repeats on every page."""
    seen = {r["code"] for r in before if r["code"]}
    codes = [r["code"] for r in rows if r["code"]]
    return bool(codes) and sum(c in seen for c in codes) >= REPEAT * len(codes)


def starts_over(before: list[dict], rows: list[dict], statement: str) -> bool:
    """A page whose codes in the statement's range (B01's from 100, the others' below) go
    back: half or more of them no later than the last code read before, three at least.

    A statement's codes only rise, so a page that goes on with it holds later ones. Codes
    that start again are a statement printed again or another one (a cash flow after an
    income statement shares its small codes), and an untitled page does not say which."""
    def mine(rs):
        return [int(r["code"]) for r in rs if r["code"] and r["code"].isdigit()
                and (int(r["code"]) >= 100) == (statement == "B01")]
    seen, codes = mine(before), mine(rows)
    return bool(seen) and len(codes) >= 3 and sum(c <= max(seen) for c in codes) >= REPEAT * len(codes)


def code_range(lines: list[dict]) -> str | None:
    """"B01" when a page's codes (the fullest column of them, MIN_CODES or more) are nearly
    all 100 or more, "B02/B03" when nearly all are under 100, else None.

    Only the range: a balance sheet's codes run from 100, the others' stay under it. Which
    of B02 and B03 the small codes are, and the form printed at the top, are weaker: a
    filer's form line can name another statement than its title and codes."""
    cols = columns_of(spaced_amounts(lines))
    if not cols:
        return None
    codes = [ln["text"].strip() for ln in code_column(lines, cols)]
    codes = [c for c in codes if CODE_RE.fullmatch(c)]
    if len(codes) < MIN_CODES:
        return None
    big = sum(int(c) >= 100 for c in codes)
    return "B01" if big >= 0.8 * len(codes) else "B02/B03" if big <= 0.2 * len(codes) else None


def untitled(lines: list[dict], height: float, before: str | None,
             width: float = PORTRAIT[0]) -> str | None:
    """The statement an untitled page starts, by the form printed at its top and by its
    codes (the fullest column of them, MIN_CODES or more): B01 when nearly all are 100 or
    more; under 100, B02 or B03 by which of the codes only one of them prints it holds more.
    "" when the page is not before's statement but nothing says which it is, or the form and
    the codes disagree: left out, never guessed. None when nothing tells (the caller goes
    on as before: a page of few codes, or of mixed ones, or with no column of figures).

    Codes overrule a title missing or misread: the codes 01 to 70 of an income or cash flow
    statement cannot be a balance sheet's, nor its codes 100 to 440 theirs."""
    top = " ".join(ln["text"] for ln in lines if ln["box"][1] < top_band(width, height))
    m = FORM_RE.search(top)
    form = f"B0{m.group(1)}" if m else None
    cols = columns_of(spaced_amounts(lines))
    if not cols:                                    # no figures: a contents page names forms too
        return None
    codes = [ln["text"].strip() for ln in code_column(lines, cols)]
    codes = [c for c in codes if CODE_RE.fullmatch(c)]
    by = None
    if len(codes) >= MIN_CODES:
        big = sum(int(c) >= 100 for c in codes)
        if big >= 0.8 * len(codes):
            by = "B01"
        elif big <= 0.2 * len(codes):
            b2, b3 = len(set(codes) & B02_ONLY), len(set(codes) & B03_ONLY)
            by = "B02" if b2 > b3 else "B03" if b3 > b2 else "" if before == "B01" else None
    if form and by:
        return form if form == by else ""
    if form and by == "":
        return form if form != "B01" else ""
    return form or by


def carries_on(cur: dict, page: int, lines: list[dict]) -> bool:
    """An untitled page of few codes that ends the statement before it: the page right
    after, its codes (top to bottom) rising and past the last code read before, but for one
    stray number at most (a note's, read as a code).

    A statement's last totals often spill onto a page of their own (B03's 50 to 70 over
    the signatures). Few codes alone are not enough: a notes page holds stray numbers too."""
    if not cur["pages"] or cur["pages"][-1] != page - 1:
        return False
    seen = [int(r["code"]) for r in cur["rows"] if r["code"] and r["code"].isdigit()]
    if not seen:
        return False
    nums = [int(ln["text"]) for ln in sorted(lines, key=lambda ln: ln["box"][1])
            if CODE_RE.fullmatch(ln["text"].strip())]
    past = [n for n in nums if n > max(seen)]
    return (len(past) >= 2 and len(nums) - len(past) <= 1      # one stray number at most (a note's)
            and all(a < b for a, b in zip(past, past[1:])))


def carried_columns(cols: list[float], before: list[float], statement: str, lines: list[dict],
                    last: int | None = None) -> list[float]:
    """A page that goes on with a statement keeps the columns of its page before, when it
    finds fewer of its own and each of those is one of them: a last-totals page has too few
    figures a column (MIN_COL) to place them by itself. More columns, or another place, are
    its own. Only when nearly all its codes are the statement's (B01's from 100, the others'
    below) and come after the last code it read (last): an annex after the statements (a
    list of branches, numbered) is let on by its count of codes too, and its own columns,
    too few, were all that kept its rows out. Below 100 the range alone tells nothing (an
    annex numbered 11, 12, ... holds B03's codes); a statement's codes only rise. Codes are
    the numbers left of those columns, as code_column takes them (a small figure, a share's
    earnings, is a number too), so one stray among two codes or more is let pass, as in
    carries_on (a note's, the page's number)."""
    nums = [int(ln["text"]) for ln in lines if CODE_RE.fullmatch(ln["text"].strip())
            and ln["box"][2] < min(before) - 150]
    mine = sum((n >= 100) == (statement == "B01") and (last is None or n > last) for n in nums)
    strays = len(nums) - mine
    if (len(cols) < len(before) and mine and strays <= max(0.2 * len(nums), 1 if mine >= 2 else 0)
            and all(any(abs(c - b) <= COL_GAP for b in before) for c in cols)):
        return before
    return cols


def statements_of(draft: dict, pdf: str | None = None, told: dict | None = None,
                  images: str | None = None, warnings: list | None = None) -> list[dict]:
    """The primary statements found in a draft, each with its pages, form, unit and rows.
    images: the draft's page images, whose sizes are the pages' (size_of) and whose drawn
    lines show the tables (fs_lines).

    A page whose heading and codes disagree is left out, not filed under either, and listed
    in warnings, when given, as {"page", "title", "codes"} (code_range): a statement's
    title over another's codes, or the notes' heading over codes that are not those of
    the statement the page would go on with (a filer printed an income statement under
    the notes' heading, right after the balance sheet; title "notes").

    With the draft's PDF, text-layer pages are placed from it (layer_lines); without, they
    have no boxes and are passed over. told (page -> statement), for building truth only:
    a person said the statement is printed there, so those pages are taken as it whatever
    their title reads; the reading itself never passes it."""
    out, cur = [], None
    layer, notes = None, False
    above = {}                                  # page -> the lines above its figures (quarter_clues)
    for p in draft["pages"]:
        src = p["lines"]
        width, height = size_of(p, src, images)
        if p.get("kind") == "text layer" and pdf:
            layer = layer or layer_lines(pdf)
            src, size = layer.get(p["page"], ([], None))
            width, height = size or (width, height)
        lines = split_codes([ln for ln in src if ln.get("box")])
        found = title_of(lines, height, width)
        if told and p["page"] in told:
            found = (told[p["page"]], found[1] if found and found[0] == told[p["page"]] else "")
        kind = found and found[0]
        nums = [int(ln["text"]) for ln in lines if CODE_RE.fullmatch(ln["text"].strip())]
        codes = len(nums)
        prose = sum(len(ln["text"]) >= PROSE for ln in lines)
        if (not kind and not out and codes >= 8 and sum(n >= 100 for n in nums) >= 0.8 * codes
                and prose <= MAX_PROSE):
            kind, found = "B01", ("B01", "")        # an untitled page of balance-sheet codes
        notes = notes or any(ln["box"][1] < top_band(width, height) and re.search(NOTES, fold(ln["text"]))
                             for ln in lines)
        heads = kind if kind and found[1] and not notes else cur and notes and not kind and "notes"
        if heads and not told and prose <= MAX_PROSE:
            by = code_range(lines)
            if by and (by == "B01") != ((kind or cur["statement"]) == "B01"):   # heading and codes disagree
                if warnings is not None:
                    warnings.append({"page": p["page"], "title": heads, "codes": by})
                cur = None
                continue
        if not kind and not notes and not told and prose <= MAX_PROSE:
            by = untitled(lines, height, cur["statement"] if cur else None, width)
            if by == "":                            # not the statement before; which, unknown
                cur = None
                continue
            if by and (cur is None or by != cur["statement"]):
                kind, found = by, (by, "")
        go_on = bool(kind and cur and cur["statement"] == kind and cur["pages"]
                     and cur["pages"][-1] == p["page"] - 1)
        fresh = bool(kind and not go_on)
        if fresh:
            cur = begin(kind, found, lines, height)
            out.append(cur)
        elif cur is None or (codes < 5 and kind != cur["statement"]
                             and not (kind is None and carries_on(cur, p["page"], lines))):
            cur = None
            continue
        lines = spaced_amounts(lines)
        cols = columns_of(lines)
        known = cur.get("code_x") if cur and same_size(cur.get("size"), height) else None
        if not fresh and known and cur["columns"]:
            seen = [int(r["code"]) for r in cur["rows"] if r["code"] and r["code"].isdigit()
                    and (int(r["code"]) >= 100) == (cur["statement"] == "B01")]
            cols = carried_columns(cols, cur["columns"][-1]["x"], cur["statement"], lines,
                                   max(seen, default=None))
        lines = split_amounts(lines, cols)
        tilt = tilt_of(lines, cols)
        rows = rows_of(lines, cols, known, tilt)
        if not fresh and not kind and not told and starts_over(cur["rows"], rows, cur["statement"]):
            if warnings is not None:                # untitled, its codes start again: which statement, unknown
                warnings.append({"page": p["page"], "title": "untitled", "codes": "start over"})
            cur = None
            continue
        if not fresh and restarts(cur["rows"], rows):    # the same statement printed again
            cur = begin(cur["statement"], found or (cur["statement"], cur["title"]), lines, height)
            out.append(cur)
            rows = rows_of(lines, cols, tilt=tilt)
        if not rows:
            if not kind:
                cur = None
            continue
        xs = [r["code_box"] for r in rows if r["code"]]
        if xs:
            cur["code_x"], cur["size"] = (min(b[0] for b in xs), max(b[2] for b in xs)), height
        cur["pages"].append(p["page"])
        above[p["page"]] = [(ln["text"], ln.get("sure", True)) for ln in src
                            if ln.get("box") and mid(ln["box"]) < rows[0]["y"]]
        path = image_of(p, images)
        rules = (rules_of(path, (width, height), cols, rows[0]["y"], tilt, rows[-1]["y"])
                 if path and cols else [])
        unread = []
        headings, merged, sure, merged_sure = headings_of(lines, cols, rows[0]["y"], rows, rules,
                                                          tilt, unread)
        cur["columns"].append({"page": p["page"], "x": cols, "tilt": tilt, "headings": headings,
                               "merged_headings": merged, "sure": sure, "merged_sure": merged_sure,
                               "unread_quarters": unread})
        blank = p.get("blank_cells") or []          # read_pdf.blank_cells: cells looked at, no ink
        coarse = bool(p.get("coarse"))              # read_pdf.coarse_pages: left empty, not guessed
        for r in rows:
            r["page"] = p["page"]
            if coarse:
                r["values"] = [v and {**v, "value": None, "sure": False} for v in r["values"]]
                continue
            at = sorted(b["column"] for b in blank if b["code_box"] == r["code_box"])
            if at:
                r["blank"] = at                     # the values there stay None: blank is not read
        cur["rows"] += rows
    pages = {n for s in out for n in s["pages"]}
    for s in out:
        # a report's statements stand page after page; another report bound with it does not
        report = set(s["pages"])
        for n in sorted(report):
            for step in (-1, 1):
                m = n + step
                while m in pages:
                    report.add(m)
                    m += step
        fill_masked(s["columns"], quarter_clues([x for n in sorted(report) for x in above.get(n, ())]))
        if s["statement"] == "B02":
            older_numbering(s["rows"])
        printed_twice(s["rows"])
    form = form_of(out)
    for s in out:
        sums_fail(s, (form,) if form else ("2014", "2026"))
    return [s for s in out if s["rows"]]


def sums_fail(s: dict, forms: tuple) -> None:
    """A column whose printed sums mostly fail is left unsure, empty, in place: at least
    three fail and at least twice as many fail as hold, on every form it may be printed on.

    The sums are the page's own check on the reading. When most fail, figures have gone to
    the wrong rows (a filer's code column a line off its figures) or from another column,
    and which ones cannot be told; a figure that cannot be checked is not given as sure.
    One or two failing sums are left alone: filers misprint a total now and then."""
    if s["statement"] not in ("B01", "B02", "B03"):
        return
    rows = [r for r in s["rows"] if r.get("code")]
    for k in range(max((len(r["values"]) for r in rows), default=0)):
        values = {}
        for r in rows:
            v = r["values"][k] if k < len(r["values"]) else None
            if v:
                values.setdefault(r["code"], v["value"])
        def bad(form):
            res = [x[2] for x in sums_of(form, s["statement"], values)]
            fails = res.count("fails")
            return fails >= 3 and fails >= 2 * res.count("holds")
        if all(bad(f) for f in forms):
            s.setdefault("sums_fail", []).append(k)
            for r in rows:
                if k < len(r["values"]) and r["values"][k]:
                    r["values"][k] = {**r["values"][k], "value": None, "sure": False}


def printed_twice(rows: list[dict]) -> None:
    """A code printed on two rows of one page whose sure values in a column differ: those
    values are left unsure, empty, in place. Which row the code belongs to cannot be told
    from the page (a filer's code column can run a line off its labels); a cell answered
    twice, differently, is answered not at all. Rows that agree, or a sure value beside an
    empty or unsure one, are kept."""
    groups: dict[tuple, list[dict]] = {}
    for r in rows:
        if r.get("code"):
            groups.setdefault((r["code"], r.get("page")), []).append(r)
    for same in groups.values():
        if len(same) < 2:
            continue
        for k in range(max(len(r["values"]) for r in same)):
            held = [r for r in same if k < len(r["values"]) and r["values"][k]
                    and r["values"][k].get("value") is not None]
            if len({r["values"][k]["value"] for r in held}) > 1:
                for r in held:
                    r["values"][k] = {**r["values"][k], "value": None, "sure": False}


OLDER_B02 = [   # (code as printed, the 2014 form's code, words its label holds, the code that
                #  must be absent): lines an income statement numbers as the form before 2014 did
    ("03", "02", "giam tru", "02"),                     # deductions from revenue
    ("24", "25", "chi phi ban", "26"),                  # selling expenses
    ("25", "26", "quan ly", "26"),                      # general and administrative expenses
]


def older_numbering(rows: list[dict]) -> None:
    """An income statement numbered as before the 2014 form, renumbered to it in place; the
    code as printed is kept as "printed".

    Before 2014, deductions from revenue were 03, selling expenses 24 and administrative
    expenses 25; the 2014 form has 02, 25 and 26 (its 24 is the share of associates' profit).
    A code is renumbered only when its label says which line it is and the 2014 code it
    would take is not printed; selling and administrative expenses go together or not at
    all, since moving one alone would put two lines on 25."""
    by = {r["code"]: r for r in rows if r.get("code")}
    def says(code, words):
        return code in by and words in fold(by[code].get("label") or "")
    moves = [(old, new) for old, new, words, absent in OLDER_B02
             if says(old, words) and absent not in by]
    if len({o for o, _ in moves} & {"24", "25"}) == 1:
        moves = [m for m in moves if m[0] not in ("24", "25")]
    for old, _ in moves:
        by[old]["printed"] = old
    for old, new in moves:
        by[old]["code"] = new


def main():
    with open(sys.argv[1], encoding="utf-8") as fh:
        d = json.load(fh)
    pdf = sys.argv[2] if len(sys.argv) > 2 else os.path.join("cache", "pdfs", d["file"])
    pdf = pdf if os.path.exists(pdf) else None
    warned = []
    found = statements_of(d, pdf, images=os.path.join(os.path.dirname(sys.argv[1]), "images"),
                          warnings=warned)
    for w in warned:
        print(f"warning: page {w['page']} titled {w['title']}, its codes {w['codes']}'s: left out")
    for s in found:
        vals = [v for r in s["rows"] for v in r["values"] if v]
        print(s["statement"], s["form"], s["unit"], "pages", s["pages"], "rows", len(s["rows"]),
              "values", len(vals), "sure", sum(v["value"] is not None for v in vals),
              "columns", [len(c["x"]) for c in s["columns"]])
    from fs_contents import check                   # here: it uses this module
    got = check(d, found, pdf)
    if got is not None:
        print("contents page", got["page"], "; ".join(got["flags"]) or "agrees")


if __name__ == "__main__":
    main()
