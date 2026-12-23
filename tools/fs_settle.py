"""Cell sides a printed sum settles, so the truth check need not ask a person for them (profile 2).

A side the two filings do not agree on has at most two figures read for it: its own
filing's and the pair's other filing's (the same period, printed in both). It is settled
to one of them when exactly one makes a sum of its statement hold (tools/fs_sums.py) with
no unread line taken as blank, among the sums that take this side's line. Lines that
agree are true; every other line counts as read, or as settled once a pass settles it.
Passes repeat until none settles a side, at most PASSES.

Two figures that both make a sum hold settle nothing: a deduction counts with either sign,
so a deduction whose sign the filings differ on is never settled by a sum. A sum takes only figures a
filing printed; a side with no figure read in either filing is never settled.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # works under python -I too
import fs_sums as F  # noqa: E402

PASSES = 4


def width(kind: str) -> int:
    return 3 if kind == "B01" else 2


def holds_with(form: str, kind: str, values: dict, code: str, group: bool) -> bool:
    """Some sum of the statement over this code holds, no unread line taken as blank."""
    for total, tried, _ in F.ways(form, kind, values, group):
        for alt in tried:
            codes = {c for _, t in alt for c in F.expand(t, values, width(kind))} | {total}
            if code not in codes:
                continue
            r = F.check(values, total, alt, width(kind))
            if r[0] == "holds" and "blanks" not in r[1]:
                return True
    return False


def key_of(c: dict, side: str):
    """(sha256, statement, column, code) of a cell's side, or None where it has none."""
    s = c[side]
    code = s["code"] if "code" in s else c["code"]
    if s.get("sha256") is None or s.get("column") is None or code is None:
        return None
    return s["sha256"], c["statement"], s["column"], code


def settle(set_path: str, drafts: str, cells: list[dict]) -> dict:
    """(sha256, statement, column, code) -> the figure a sum settles that side to."""
    other = {}
    for c in cells:
        for side, o in (("base", "later"), ("later", "base")):
            k = key_of(c, side)
            if k is not None:
                other[k] = c[o].get("value") if c[o].get("sha256") else None
    out = {}
    for sha, form, kind, col, vals, _, group, _ in F.sides_of(set_path, drafts, None, cells):
        theirs = {code: other.get((sha, kind, col, code)) for code in vals}
        out.update({(sha, kind, col, code): x for code, x in settle_statement(form, kind, vals, theirs, group).items()})
    return out


def settle_statement(form: str, kind: str, vals: dict, theirs: dict, group: bool = False) -> dict:
    """code -> the figure a sum settles it to, in one filing's column of a statement: vals
    code -> (value, "true" | "read" | "missing"), theirs code -> the other filing's figure."""
    values = {c: v for c, (v, _) in vals.items()}
    done = {}
    for _ in range(PASSES):
        changed = False
        for code, (v, how) in vals.items():
            if how == "true" or code in done:
                continue
            figures = {x for x in (v, theirs.get(code)) if isinstance(x, int) and not isinstance(x, bool)}
            ok = [x for x in figures if holds_with(form, kind, {**values, code: x}, code, group)]
            if len(ok) == 1:
                done[code] = values[code] = ok[0]
                changed = True
        if not changed:
            break
    return done
