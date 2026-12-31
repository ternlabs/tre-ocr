"""The drawn lines of a statement's table, read from the page image (fs_rows.headings_of).

Only the vertical rules between and beside the figure columns are looked for, on the page
levelled by its tilt. Each is found among the first rows and followed upwards to where it
ends. An end counts only where a horizontal line meets it: that is a border. A rule that
fades out or runs into nothing says nothing. The table's rules are those between the figure
columns and the nearest one on each side of them; its top is where they end together.

Some tables have rules over their figures so pale that they are not seen. Where the rules
found show no top, the upright pieces that stand in the heading rows, just over the first
figure row, are looked for at a lighter grey and followed up in the same way.
"""
import os

DARK = 200          # grey below this is ink: scanned rules are often faint
ABOVE = 800         # px above the first row a table's top is looked for
BELOW = 250         # px below it a rule must run through, to be a rule: less on a short table
SHORT = 100         # px it must run through even then
THROUGH = 0.85      # share of those rows that are dark
MISS = 6            # rows a followed rule may be broken for
BAND = 100          # px of a row with no inner borders a rule may be taken up across
PIECE = 40          # px a rule taken up again runs for at least: a letter's stroke does not
ACROSS = 120        # px of a horizontal line beside a rule's end
LEFT = 600          # px left of the first figure column's right edge rules are looked for
SAME = 20           # px within which two ends are on one line, and two rules are one
PAD = 15            # px a column's rule may stand left of its figures' right edge, as levelled
SIDE = 300          # px a side may end above the rules between the columns: merged headings' rows
HEAD_DARK = 225     # grey below this is ink in the heading rows, where pale rules are still seen
HEAD = 250          # px above the first row the heading rows' rules are looked for
HEAD_RUN = 90       # px such a piece runs for at least: more than a letter's stroke
HEAD_FOOT = 100     # px above the first row it ends at most: it stands on the figure rows
BESIDE = 0.25       # share of ink beside it, on both sides, over which it is a shade's dot


def image_of(page: dict, images: str | None) -> str | None:
    """The image the page's boxes are on: the turned one for a turned page."""
    if not images or not page.get("key"):
        return None
    turned = f"-r{page['turned']}" if "turned" in page else ""
    path = os.path.join(images, page["key"] + turned + ".png")
    return path if os.path.exists(path) else None


def unreadable() -> tuple:
    """What PIL raises for an image that is cut off, not an image, or too large."""
    from PIL import Image
    return OSError, SyntaxError, Image.DecompressionBombError


def levelled(box: list, tilt: float, x: float, y: float) -> list[float]:
    """A box moved to where it stands on the page turned level about (x, y). tilt: px of
    height per px of width, positive where lines fall to the right."""
    dx = tilt * ((box[1] + box[3]) / 2 - y)
    dy = -tilt * ((box[0] + box[2]) / 2 - x)
    return [box[0] + dx, box[1] + dy, box[2] + dx, box[3] + dy]


def crosses(dark, x: int, y: int) -> bool:
    """Whether a horizontal line runs from the rule at x, near height y, to one side."""
    for dy in range(-5, 6):
        if not 0 <= y + dy < dark.shape[0]:
            continue
        # a tilted line leaves a single row: three rows are taken together
        rows = dark[max(y + dy - 1, 0):y + dy + 2].any(0)
        for part in (rows[max(x - ACROSS, 0):x], rows[x + 1:x + 1 + ACROSS]):
            if len(part) == ACROSS and part.mean() >= 0.95:
                return True
    return False


def follow(dark, x: int, y: int) -> tuple[int, int]:
    """A rule followed upwards from (x, y): (its x, its y) where it ends."""
    top, at, miss = (x, y), x, 0
    for row in range(y, -1, -1):
        near = dark[row, max(at - 2, 0):at + 3].nonzero()[0]
        if len(near):
            miss = 0
            # one px a row at most: a horizontal line crossed must not pull it sideways
            step = int(round(near.mean())) + max(at - 2, 0) - at
            at += max(-1, min(1, step))
            top = (at, row)
        else:
            miss += 1
            if miss > MISS:
                break
    return top


def climb(dark, x: int, y: int, scale: float) -> tuple[int, int, bool]:
    """A rule followed to its end: (x, y, whether a horizontal line ends it there). A row
    across the table may have no borders of its own (a section's name, the columns' numbers):
    a rule ending at a horizontal line is taken up again above such a row, where another
    piece of it stands between two horizontal lines."""
    x, y = follow(dark, x, y)
    ended = crosses(dark, x, y)
    while ended:
        for row in range(y - MISS - 1, max(y - int(BAND * scale), 0), -1):
            if dark[row, max(x - 2, 0):x + 3].any():
                tx, ty = follow(dark, x, row)
                if row - ty >= PIECE * scale and crosses(dark, x, row) and crosses(dark, tx, ty):
                    x, y = tx, ty
                    break
        else:
            break
    return x, y, ended


def pieces(dark, start: int, scale: float) -> list[tuple[int, int]]:
    """(x, lowest row) of the upright pieces that stand in the heading rows, just over row
    start: where a table's rules are printed darker than over its figures."""
    import numpy as np
    top = max(start - int(HEAD * scale), 0)
    part = dark[top:start + 1]
    length, gap = np.zeros(part.shape[1], int), np.zeros(part.shape[1], int)
    foot = np.full(part.shape[1], -1)
    for y, row in enumerate(part):
        gap = np.where(row, 0, gap + 1)
        length = np.where(row, length + 1, np.where(gap > MISS, 0, length))
        foot = np.where(row & (length >= HEAD_RUN * scale), y, foot)
    runs = []
    for x in (foot >= len(part) - 1 - HEAD_FOOT * scale).nonzero()[0]:
        if runs and x - runs[-1][-1] <= 3:
            runs[-1].append(x)
        else:
            runs.append([x])
    out = []
    for run in runs:
        x = int(run[len(run) // 2])
        y = int(foot[x])
        rows = part[max(y - int(HEAD_RUN * scale), 0):y + 1]
        sides = rows[:, max(x - 11, 0):max(x - 5, 0)], rows[:, x + 6:x + 12]
        if not all(side.size and side.mean() > BESIDE for side in sides):
            out.append((x, top + y))
    return out


def rules_of(path: str, size: tuple[float, float], cols: list[float], first_row_y: float,
             tilt: float = 0.0, last_row_y: float | None = None) -> list[tuple]:
    """The page's vertical rules beside the figure columns, left to right, as (x at the first
    row, x at the top, the top's y, whether a horizontal line ends it there), in the draft's
    pixels, levelled about (cols[0], first_row_y) (levelled). size: the page's (width, height)
    in those pixels. [] for an image that cannot be read."""
    import numpy as np
    from PIL import Image
    try:
        with Image.open(path) as im:
            fx, fy = im.width / size[0], im.height / size[1]
            if abs(fx / fy - 1) > 0.01:     # not the page as it was read: turned, or another one
                return []
            y0 = max(int((first_row_y - ABOVE) * fy), 0)
            # under a short table's last row there is no rule to find
            run = BELOW
            if last_row_y is not None:
                run = min(max(last_row_y - first_row_y + 40, SHORT), BELOW)
            y1 = min(int((first_row_y + run) * fy), im.height)
            x0 = max(int((cols[0] - LEFT) * fx), 0)
            x1 = min(int((cols[-1] + LEFT) * fx), im.width)
            start = min(int(first_row_y * fy), y1 - 1) - y0
            if x1 - x0 < 10 or start < 1:
                return []
            table = im.crop((x0, y0, x1, y1)).convert("L")
    except unreadable():
        return []
    if tilt:                                # each pixel from where it stands on the tilted page
        table = table.transform(table.size, Image.Transform.AFFINE,
                                (1, -tilt, tilt * (first_row_y * fy - y0),
                                 tilt, 1, tilt * (x0 - cols[0] * fx)), fillcolor=255)
    grey = np.asarray(table)
    dark = grey < DARK
    band = dark[start:]
    wide = band.copy()                      # a tilted rule moves a few px over the band
    for d in (1, 2):
        wide[:, d:] |= band[:, :-d]
        wide[:, :-d] |= band[:, d:]
    found = (wide.mean(0) >= THROUGH).nonzero()[0]
    runs = []
    for x in found:
        if runs and x - runs[-1][-1] <= 3:
            runs[-1].append(x)
        else:
            runs.append([x])
    out = []
    for run in runs:
        if len(run) > 24:                   # a shaded area, not a rule
            continue
        x = int(run[len(run) // 2])
        x += int(np.argmax(band[:, max(x - 3, 0):x + 4].sum(0))) - min(x, 3)
        tx, ty, ended = climb(dark, x, start, fy)
        out.append(((x + x0) / fx, (tx + x0) / fx, (ty + y0) / fy, ended))
    if border_top(out, cols) is None:
        # the figure rows' rules may be too pale to be seen: the heading rows' are added where
        # the figure rows show no rule
        ink, head = grey < HEAD_DARK, []
        for x, y in pieces(ink, start, fy):
            tx, ty, ended = climb(ink, x, y, fy)
            head.append(((x + x0) / fx, (tx + x0) / fx, (ty + y0) / fy, ended))
        out = sorted(out + [h for h in head if all(abs(h[0] - r[0]) > SAME for r in out)])
    return out


def border_top(rules: list[tuple], cols: list[float]) -> float | None:
    """The y of the table's top border, or None where the drawn lines do not show it surely.

    The table's rules are those between the figure columns and the nearest one on each side:
    a box round the page or a frame stands further out, or ends far above them. A side that runs
    into nothing says nothing. The top is the highest of their ends, when a horizontal line ends the rule there and a second rule of the
    page ends at the same height. Without a rule between the columns there is no table to speak of."""
    between = [r for r in rules if any(a - PAD < r[0] < b - 20 for a, b in zip(cols, cols[1:]))]
    if not between:
        return None
    highest = min(r[2] for r in between)
    sides = (max((r for r in rules if r[0] < cols[0] - PAD), default=None),
             min((r for r in rules if r[0] > cols[-1] - PAD), default=None))
    mine = between + [r for r in sides if r and r[3] and highest - r[2] <= SIDE]
    best = min(mine, key=lambda r: r[2])
    for r, out in zip(sides, (-1, 1)):
        # a side lost at this height, with a rule further out going on up: the table may too
        if (r and not r[3] and abs(r[2] - best[2]) <= SAME
                and any(o[3] and (o[0] - r[0]) * out > 0 and SAME < best[2] - o[2] <= SIDE for o in rules)):
            return None
    with_it = any(r[3] and r[2] - best[2] <= SAME and abs(r[0] - best[0]) > SAME for r in rules)
    return best[2] if best[3] and with_it else None


def cell_of(rules: list[tuple], cols: list[float], lefts: list, box: list, top: float) -> list[int] | None:
    """The columns the drawn cell holding a line covers, [] when the cell holds none of them
    (a label's or a note's cell), None when the drawn lines do not show the cell.

    lefts: each column's figures' left edge. The cell reaches from the nearest rule left of
    the line's middle that stands at its height to the nearest right of it. A rule that
    starts lower is a border only when a horizontal line ends it: else it was lost."""
    x, y = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    if y < top:
        return None
    standing = [r for r in rules if r[2] <= y]
    left = max((r[1] for r in standing if r[1] < x), default=None)
    right = min((r[1] for r in standing if r[1] > x), default=None)
    if left is None or box[0] < left - 15 or right is not None and box[2] > right + 15:
        return None                         # no cell, or a line wider than it
    if right is None:                       # no border right of the last column
        right = float("inf")
    if any(left < r[1] < right and not r[3] for r in rules):
        return None
    # one far-left "figure" (two boxes read as one) must not move a column's middle
    covered = [k for k, c in enumerate(cols)
               if left < (max(lefts[k] if lefts[k] is not None else c - 150, c - 300) + c) / 2 < right]
    # two columns with no rule found between them anywhere are not known to share a cell
    for a, b in zip(covered, covered[1:]):
        if not any(cols[a] - 5 < r[0] < cols[b] - 20 for r in rules):
            return None
    return covered
