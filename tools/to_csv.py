"""A statement output of tools/read.py as CSV, one file per JSON, for a spreadsheet.

Columns: statement, page, code, (printed,) code_sure, label, note, then merged_heading_N,
heading_N, merged_how_N, value_N, how_N for N = 1 up to the widest row in the file. One line per row of the
JSON, in its order. heading_N is that page's own heading of the column as read, and
merged_heading_N the text of a merged cell over it, each empty if none; the reporting period
is not named or guessed, and "[?]" in merged_heading_N ("Quý [?]") is a number that was
printed and not read. merged_how_N is "read", "filing" (a number of the merged heading worked
out from the rest of the filing, not read at that spot), "unread" or empty. "printed" is there only when a row of the file has it.

- A figure the reader did not give is an empty value_N, with the reason in how_N. A real
  zero is 0. A column a row does not have leaves all five cells empty.
- UTF-8 with a byte-order mark, so that Excel shows Vietnamese.
- A text cell (label, note, heading, code, printed) starting with =, +, -, @, a tab or a
  carriage return gets a leading apostrophe, because a spreadsheet would run it as a
  formula. Values are never changed, negative ones included.
- The JSON is the exact record; the CSV is a view of it. Excel drops the zero of a code such
  as "01" unless the column is imported as text.

Financial statements only: a disclosure output, a refusal or a file with no statements
writes nothing and exits non-zero. It reads the JSON alone, never the PDF.
A file of schema number 1, which has no merged headings, is converted too: its
merged_heading_N and merged_how_N are empty.
A CSV or --out folder that cannot be written is named on stderr with the reason, and the
exit is non-zero. A CSV is put in place only when whole.

Usage: python -I tools/to_csv.py results/<name>.json [...] [--out folder]
The CSV is <name>.csv, beside its JSON unless --out is given.
"""
import argparse
import contextlib
import csv
import errno
import json
import os
import sys

SCHEMA = "urn:schema:fs-read:2"       # schemas/fs-read.schema.json's $id
OLDER = "urn:schema:fs-read:1"        # one heading a column; converted, its merged cells empty
FORMULA = ("=", "+", "-", "@", "\t", "\r")


class NotConverted(Exception):
    pass


def text(value: str | None) -> str:
    """A text cell that a spreadsheet will not take for a formula."""
    s = "" if value is None else str(value)
    return "'" + s if s.startswith(FORMULA) else s


def statements_in(doc: dict) -> list[dict]:
    """The statements of a statement output; NotConverted, saying why, for anything else."""
    if not isinstance(doc, dict):
        raise NotConverted("not an output of tools/read.py")
    if doc.get("profile") == "disclosures":
        raise NotConverted("a disclosure output: CSV is for financial statements only")
    if doc.get("schema") not in (SCHEMA, OLDER):
        raise NotConverted(f"not a statement output (schema {SCHEMA})")
    found = doc.get("statements")
    if not found:
        why = doc.get("reason")
        raise NotConverted("no statements in this file" + (f": {why}" if why else ""))
    return found


def table(doc: dict) -> list[list]:
    """The CSV's lines, the header first."""
    found = statements_in(doc)
    rows = [(s, r) for s in found for r in s["rows"]]
    wide = max((len(r["values"]) for _, r in rows), default=0)
    printed = any("printed" in r for _, r in rows)
    head = ["statement", "page", "code", *(["printed"] if printed else []), "code_sure", "label", "note"]
    for n in range(1, wide + 1):
        head += [f"merged_heading_{n}", f"heading_{n}", f"merged_how_{n}", f"value_{n}", f"how_{n}"]
    out = [head]
    for s, r in rows:
        heads = next((c for c in s["columns"] if c["page"] == r["page"]), {})
        merged, headings = heads.get("merged_headings", []), heads.get("headings", [])
        how = heads.get("merged_how", [])
        line = [s["statement"], r["page"], text(r["code"]),
                *([text(r.get("printed"))] if printed else []),
                "true" if r["code_sure"] else "false", text(r["label"]), text(r["note"])]
        for k in range(wide):
            if k >= len(r["values"]):
                line += ["", "", "", "", ""]
                continue
            v = r["values"][k]
            line += [text(merged[k] if k < len(merged) else ""),
                     text(headings[k] if k < len(headings) else ""),
                     text(how[k] if k < len(how) else ""),
                     "" if v["value"] is None else v["value"], v["how"]]
        out.append(line)
    return out


def write(lines: list[list], out: str) -> None:
    """The CSV at out, whole or not at all: written beside it, then moved into place."""
    part = os.path.join(os.path.dirname(out), f".to_csv-{os.getpid()}.part")
    try:
        if os.path.isfile(out) and not os.access(out, os.W_OK):     # a move would replace it
            raise PermissionError(errno.EACCES, os.strerror(errno.EACCES))
        fh = open(part, "x", encoding="utf-8-sig", newline="")
        try:
            with fh:
                csv.writer(fh).writerows(lines)
            os.replace(part, out)
        except BaseException:
            with contextlib.suppress(OSError):
                os.remove(part)
            raise
    except OSError as e:
        raise NotConverted(f"cannot write {out} ({e.strerror})") from None
    except UnicodeError:
        raise NotConverted(f"cannot write {out} (a text in it is not valid Unicode)") from None


def convert(path: str, out: str) -> str | None:
    """Write path's CSV to out; the reason when the file says it was not measured."""
    try:
        with open(path, encoding="utf-8") as fh:
            doc = json.load(fh)
        lines = table(doc)
    except OSError as e:
        raise NotConverted(f"cannot be read ({e.strerror})") from None
    except ValueError:
        raise NotConverted("not a JSON file") from None
    except (KeyError, TypeError, AttributeError):
        raise NotConverted("not as schemas/fs-read.schema.json has it") from None
    write(lines, out)
    return None if doc.get("measured") else doc.get("reason", "not measured")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("json", nargs="+", help="statement outputs of tools/read.py")
    ap.add_argument("--out", help="the folder for the CSVs (default: beside each JSON)")
    a = ap.parse_args(argv)
    if a.out:
        try:
            os.makedirs(a.out, exist_ok=True)
        except OSError as e:                # no CSV has anywhere to go
            print(f"{a.out}: cannot make the output folder ({e.strerror})", file=sys.stderr)
            return 1
    written, failed = set(), 0
    for path in a.json:
        name = os.path.splitext(os.path.basename(path))[0] + ".csv"
        out = os.path.join(a.out if a.out else os.path.dirname(path), name)
        try:
            if os.path.abspath(out) in written:
                raise NotConverted(f"another input already wrote {name}")
            if os.path.abspath(out) == os.path.abspath(path):
                raise NotConverted("the CSV would overwrite its input")
            why = convert(path, out)
        except NotConverted as e:
            print(f"{path}: {e}", file=sys.stderr)
            failed += 1
            continue
        written.add(os.path.abspath(out))
        if why:
            print(f"{path}: not measured: {why}", file=sys.stderr)
        print(out)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
