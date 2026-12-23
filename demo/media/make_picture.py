"""Draw sample-page.svg: a scanned page beside what tools/read_pdf.py read on it.

The left side is the page image, its blank margins trimmed. The right side is every line
of the draft's first page, its text exactly as the JSON has it, placed at the line's box.
Numbers on sure lines are green; a line with a figure left empty, [?], is shaded and
outlined. Unsure lines that hold no figure are not marked. Nothing else is added to or
taken from the reading.

Usage, from the repository root:
  python -I demo/media/make_picture.py page.png some.draft.json demo/media/sample-page.svg
"""
import base64
import io
import json
import re
import sys
from xml.sax.saxutils import escape

from PIL import Image

WIDTH = 830                     # GitHub's README column
GAP = 14
PANEL = (WIDTH - GAP) // 2
HEAD, FOOT = 26, 30
MARGIN = 40                     # page pixels kept around the outermost text
JPEG_WIDTH = 1000


def crop_of(image: Image.Image, lines: list[dict]) -> tuple[int, int, int, int]:
    """The page less its blank margins: the box of everything not paper, and of every line."""
    ink = image.convert("L").point(lambda v: 255 if v < 170 else 0).getbbox()
    boxes = [ink] + [ln["box"] for ln in lines]
    return (max(0, min(b[0] for b in boxes) - MARGIN), max(0, min(b[1] for b in boxes) - MARGIN),
            min(image.width, max(b[2] for b in boxes) + MARGIN),
            min(image.height, max(b[3] for b in boxes) + MARGIN))


def draw(image_path: str, draft_path: str) -> str:
    with open(draft_path, encoding="utf-8") as fh:
        lines = json.load(fh)["pages"][0]["lines"]
    image = Image.open(image_path).convert("RGB")
    x0, y0, x1, y1 = crop_of(image, lines)
    page = image.crop((x0, y0, x1, y1))
    scale = PANEL / page.width
    tall = round(page.height * scale)
    small = page.resize((JPEG_WIDTH, round(page.height * JPEG_WIDTH / page.width)), Image.LANCZOS)
    jpeg = io.BytesIO()
    small.save(jpeg, "JPEG", quality=82, optimize=True)
    data = base64.b64encode(jpeg.getvalue()).decode("ascii")

    right = PANEL + GAP
    height = HEAD + tall + FOOT
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" '
        f'viewBox="0 0 {WIDTH} {height}" font-family="Liberation Serif, Times New Roman, DejaVu Serif, serif">',
        f'<rect width="{WIDTH}" height="{height}" fill="#ffffff"/>',
        '<g font-family="Helvetica, Arial, sans-serif" font-size="13" font-weight="bold" fill="#24292f">',
        f'<text x="0" y="17">The scanned page (invented)</text>',
        f'<text x="{right}" y="17">What the tool read</text>',
        '</g>',
        f'<image x="0" y="{HEAD}" width="{PANEL}" height="{tall}" href="data:image/jpeg;base64,{data}"/>',
        f'<rect x="0.5" y="{HEAD + 0.5}" width="{PANEL - 1}" height="{tall - 1}" fill="none" stroke="#d0d7de"/>',
        f'<rect x="{right + 0.5}" y="{HEAD + 0.5}" width="{PANEL - 1}" height="{tall - 1}" '
        'fill="#ffffff" stroke="#d0d7de"/>',
    ]
    for ln in lines:
        bx0, by0, bx1, by1 = ln["box"]
        x, y = right + (bx0 - x0) * scale, HEAD + (by0 - y0) * scale
        w, h = (bx1 - bx0) * scale, (by1 - by0) * scale
        empty = "[?]" in ln["text"]
        if empty:
            out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="2" fill="#fff1b8"/>')
        if empty:
            out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="2" fill="none" '
                       'stroke="#cf222e" stroke-width="1.2"><animate attributeName="stroke-opacity" '
                       'values="1;0.25;1" dur="2.4s" repeatCount="indefinite"/></rect>')
        text = escape(ln["text"])
        if ln["sure"]:
            text = re.sub(r"\d+(?:[./,]\d+)*%?", r'<tspan fill="#1a7f37" font-weight="bold">\g<0></tspan>', text)
        text = text.replace("[?]", '<tspan fill="#cf222e" font-weight="bold">[?]</tspan>')
        out.append(f'<text x="{x + 1.5:.1f}" y="{y + 0.71 * h:.1f}" font-size="{0.76 * h:.1f}" fill="#1f2328" '
                   f'textLength="{w - 3:.1f}" lengthAdjust="spacingAndGlyphs" xml:space="preserve">{text}</text>')
    foot = HEAD + tall + 20
    out += [
        '<g font-family="Helvetica, Arial, sans-serif" font-size="12" fill="#24292f">',
        f'<text x="{right}" y="{foot}" fill="#1a7f37" font-weight="bold">123</text>',
        f'<text x="{right + 28}" y="{foot}">number the tool is sure of</text>',
    ]
    if any("[?]" in ln["text"] for ln in lines):
        out += [f'<text x="{right + 210}" y="{foot}" fill="#cf222e" font-weight="bold">[?]</text>',
                f'<text x="{right + 230}" y="{foot}">figure left empty</text>']
    out += [
        '</g>',
        '</svg>',
    ]
    return "\n".join(out) + "\n"


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    svg = draw(sys.argv[1], sys.argv[2])
    with open(sys.argv[3], "w", encoding="utf-8") as fh:
        fh.write(svg)
    print(f"{sys.argv[3]}: {len(svg.encode('utf-8'))} bytes")


if __name__ == "__main__":
    main()
