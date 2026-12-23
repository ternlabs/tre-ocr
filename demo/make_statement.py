"""An invented statement filing, made to look like a clean scan: a balance sheet and an
income statement of a company that does not exist, on two pages with no text layer.

Every name and figure is made up. The line codes are those of the 2014 form
(tools/fs_codes.py); each printed total is worked out from its lines, so the sums add up.
STATEMENTS holds every figure printed, to compare a reading with.

Usage, from the repository root:
  python -I demo/make_statement.py statement.pdf [demo/output/sample-statement-pages.svg]
Needs Pillow and the Liberation Serif fonts.
"""
import base64
import io
import random
import sys
import time

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1654, 2339                   # A4 at 200 dpi
DPI = 200
FONTS = "/usr/share/fonts/truetype/liberation/LiberationSerif-"
INK = (25, 25, 30)
PAPER = (251, 250, 246)


def plus(*rows):
    """The sum of rows' figures, column by column."""
    return tuple(map(sum, zip(*rows)))


def balance_sheet():
    """(code, label, note, (end of the quarter, start of the year)); a 0 is printed as a dash."""
    cash = (48_215_630_274, 39_874_105_662)
    short_invest = (0, 0)
    receivables = (96_402_118_905, 88_730_461_220)
    inventory = (121_774_390_518, 109_356_872_041)
    cost = (268_940_512_370, 251_308_764_190)
    depreciation = (-97_356_204_813, -81_629_447_502)
    fixed = plus(cost, depreciation)
    other_long = (7_418_269_350, 6_902_553_118)
    short_debt = (142_087_554_691, 133_450_208_376)
    long_debt = (58_300_000_000, 64_750_000_000)
    current = plus(cash, short_invest, receivables, inventory)
    long_assets = plus(fixed, other_long)
    assets = plus(current, long_assets)
    debt = plus(short_debt, long_debt)
    equity = tuple(a - d for a, d in zip(assets, debt))
    return [
        ("100", "A. TÀI SẢN NGẮN HẠN", "", current),
        ("110", "I. Tiền và các khoản tương đương tiền", "V.1", cash),
        ("120", "II. Đầu tư tài chính ngắn hạn", "", short_invest),
        ("130", "III. Các khoản phải thu ngắn hạn", "V.2", receivables),
        ("140", "IV. Hàng tồn kho", "V.3", inventory),
        ("200", "B. TÀI SẢN DÀI HẠN", "", long_assets),
        ("220", "I. Tài sản cố định", "", fixed),
        ("221", "1. Tài sản cố định hữu hình", "V.4", fixed),
        ("222", "- Nguyên giá", "", cost),
        ("223", "- Giá trị hao mòn lũy kế", "", depreciation),
        ("260", "II. Tài sản dài hạn khác", "V.5", other_long),
        ("270", "TỔNG CỘNG TÀI SẢN", "", assets),
        ("300", "C. NỢ PHẢI TRẢ", "", debt),
        ("310", "I. Nợ ngắn hạn", "V.6", short_debt),
        ("330", "II. Nợ dài hạn", "V.7", long_debt),
        ("400", "D. VỐN CHỦ SỞ HỮU", "V.8", equity),
        ("440", "TỔNG CỘNG NGUỒN VỐN", "", plus(debt, equity)),
    ]


def income_statement():
    """(code, label, note, (this quarter, the same quarter a year before))."""
    revenue = (185_903_442_116, 162_087_935_404)
    deductions = (1_340_652_870, 879_310_255)
    cogs = (131_947_208_533, 118_356_490_127)
    fin_income = (1_204_587_316, 968_402_771)
    fin_cost = (4_386_120_904, 4_517_883_260)
    selling = (9_872_345_610, 9_106_254_388)
    admin = (11_507_981_245, 10_638_772_019)
    other_income = (412_563_908, 57_204_316)
    other_cost = (96_240_157, 318_649_702)
    net = tuple(r - d for r, d in zip(revenue, deductions))
    gross = tuple(n - c for n, c in zip(net, cogs))
    operating = tuple(g + i - f - s - a for g, i, f, s, a in
                      zip(gross, fin_income, fin_cost, selling, admin))
    other = tuple(i - c for i, c in zip(other_income, other_cost))
    pretax = plus(operating, other)
    tax = tuple(round(p * 0.2) for p in pretax)
    after = tuple(p - t for p, t in zip(pretax, tax))
    return [
        ("01", "1. Doanh thu bán hàng và cung cấp dịch vụ", "VI.1", revenue),
        ("02", "2. Các khoản giảm trừ doanh thu", "VI.2", deductions),
        ("10", "3. Doanh thu thuần về bán hàng và cung cấp dịch vụ", "", net),
        ("11", "4. Giá vốn hàng bán", "VI.3", cogs),
        ("20", "5. Lợi nhuận gộp về bán hàng và cung cấp dịch vụ", "", gross),
        ("21", "6. Doanh thu hoạt động tài chính", "VI.4", fin_income),
        ("22", "7. Chi phí tài chính", "VI.5", fin_cost),
        ("25", "8. Chi phí bán hàng", "VI.6", selling),
        ("26", "9. Chi phí quản lý doanh nghiệp", "VI.7", admin),
        ("30", "10. Lợi nhuận thuần từ hoạt động kinh doanh", "", operating),
        ("31", "11. Thu nhập khác", "", other_income),
        ("32", "12. Chi phí khác", "", other_cost),
        ("40", "13. Lợi nhuận khác", "", other),
        ("50", "14. Tổng lợi nhuận kế toán trước thuế", "", pretax),
        ("51", "15. Chi phí thuế thu nhập doanh nghiệp hiện hành", "VI.8", tax),
        ("60", "16. Lợi nhuận sau thuế thu nhập doanh nghiệp", "", after),
    ]


STATEMENTS = {"B01": balance_sheet(), "B02": income_statement()}
PAGES = [
    ("B01", "B 01 - DN", "BẢNG CÂN ĐỐI KẾ TOÁN", "Tại ngày 30 tháng 9 năm 2025",
     ("Số cuối kỳ", "Số đầu năm")),
    ("B02", "B 02 - DN", "BÁO CÁO KẾT QUẢ HOẠT ĐỘNG KINH DOANH", "Quý 3 năm 2025",
     ("Quý 3/2025", "Quý 3/2024")),
]


def amount(v: int) -> str:
    if v == 0:
        return "-"
    s = f"{abs(v):,}".replace(",", ".")
    return f"({s})" if v < 0 else s


def font(style: str, size: int):
    return ImageFont.truetype(FONTS + style + ".ttf", size)


def page(number: int) -> Image.Image:
    kind, form, title, period, headings = PAGES[number]
    plain, bold, italic = font("Regular", 28), font("Bold", 28), font("Italic", 28)
    im = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(im)

    def left(x, y, s, f=plain):
        d.text((x, y), s, font=f, fill=INK)

    def centre(x, y, s, f=plain):
        left(x - d.textlength(s, font=f) / 2, y, s, f)

    def right(x, y, s, f=plain):
        left(x - d.textlength(s, font=f), y, s, f)

    left(110, 110, "CÔNG TY CỔ PHẦN VÍ DỤ TRE XANH", bold)
    left(110, 150, "Báo cáo tài chính quý 3 năm 2025", italic)
    right(W - 110, 110, "Mẫu số " + form, bold)
    centre(W / 2, 240, title, font("Bold", 38))
    centre(W / 2, 296, period, italic)
    right(W - 110, 360, "Đơn vị tính: VND", italic)

    xs = [100, 750, 865, 1035, 1297, 1560]     # label, code, note, two figure columns
    y, tall = 410, 64
    head = ("Chỉ tiêu" if kind == "B02" else "TÀI SẢN", "Mã số", "Thuyết minh", *headings)
    small = font("Bold", 25)
    rows = [(None, head)] + [(code, (label, code, note, *map(amount, values)))
                             for code, label, note, values in STATEMENTS[kind]]
    for code, cells in rows:
        d.rectangle([xs[0], y, xs[-1], y + tall], outline=INK, width=2)
        for x in xs[1:-1]:
            d.line([x, y, x, y + tall], fill=INK, width=2)
        label = cells[0]
        strong = code is None or label.isupper() or label[:2] in ("A.", "B.", "C.", "D.")
        f = bold if strong else plain
        if code is None:
            for k, s in enumerate(cells):
                centre((xs[k] + xs[k + 1]) / 2, y + 17, s, small)
        else:
            left(xs[0] + 14, y + 16, label, f)
            centre((xs[1] + xs[2]) / 2, y + 16, cells[1], f)
            centre((xs[2] + xs[3]) / 2, y + 16, cells[2], plain)
            right(xs[4] - 14, y + 16, cells[3], f)
            right(xs[5] - 14, y + 16, cells[4], f)
        y += tall

    y += 60
    centre(330, y, "Người lập biểu", bold)
    centre(1280, y, "Tổng Giám đốc", bold)
    centre(330, y + 170, "Nguyễn Văn Mẫu", plain)
    centre(1280, y + 170, "Nguyễn Văn Mẫu", plain)
    centre(W / 2, H - 110, str(number + 1))
    return scanned(im, number)


def scanned(im: Image.Image, seed: int) -> Image.Image:
    """A clean scan's look: a slight skew, light noise, softness, JPEG."""
    rng = random.Random(seed)
    im = im.rotate((0.25, -0.2)[seed % 2], resample=Image.BICUBIC, fillcolor=PAPER)
    px = im.load()
    for y in range(0, H, 2):
        for x in range(0, W, 2):
            n = rng.randint(-10, 10) - int(6 * x / W)
            px[x, y] = tuple(max(0, min(255, c + n)) for c in px[x, y])
    im = im.filter(ImageFilter.GaussianBlur(0.5))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=75)
    return Image.open(buf).convert("RGB")


def svg(pages: list[Image.Image]) -> str:
    """The pages side by side, each embedded as a JPEG."""
    wide, gap, head = 830, 14, 26
    panel = (wide - gap) // 2
    tall = round(H * panel / W)
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{wide}" height="{head + tall}" '
        f'viewBox="0 0 {wide} {head + tall}">',
        f'<rect width="{wide}" height="{head + tall}" fill="#ffffff"/>',
    ]
    for k, im in enumerate(pages):
        x = k * (panel + gap)
        jpeg = io.BytesIO()
        im.resize((1000, round(H * 1000 / W)), Image.LANCZOS).save(jpeg, "JPEG", quality=80, optimize=True)
        data = base64.b64encode(jpeg.getvalue()).decode("ascii")
        out += [
            f'<text x="{x}" y="17" font-family="Helvetica, Arial, sans-serif" font-size="13" '
            f'font-weight="bold" fill="#24292f">Page {k + 1} (invented)</text>',
            f'<image x="{x}" y="{head}" width="{panel}" height="{tall}" href="data:image/jpeg;base64,{data}"/>',
            f'<rect x="{x + 0.5}" y="{head + 0.5}" width="{panel - 1}" height="{tall - 1}" fill="none" '
            'stroke="#d0d7de"/>',
        ]
    out.append("</svg>")
    return "\n".join(out) + "\n"


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    pages = [page(k) for k in range(len(PAGES))]
    day = time.gmtime(0)          # no clock or file name in the PDF: the same run, the same bytes
    pages[0].save(sys.argv[1], "PDF", resolution=DPI, save_all=True, append_images=pages[1:], quality=90,
                  title="Invented statement", creationDate=day, modDate=day)
    if len(sys.argv) == 3:
        drawn = svg(pages)
        with open(sys.argv[2], "w", encoding="utf-8") as fh:
            fh.write(drawn)
        print(f"{sys.argv[2]}: {len(drawn.encode('utf-8'))} bytes")


if __name__ == "__main__":
    main()
