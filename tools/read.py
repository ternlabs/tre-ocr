"""Read disclosure PDFs for a caller with no person to review them (METHOD.md, "The read entry point").

The tool of v0.2 (tools/read_pdf.py) minus the review page. Each value says how it was
got; a value that would have gone to a person is given as unchecked, or left empty, and
empty is final.

- **Refused before any page is read** when the meta's title is of a kind the sets did not
  measure, or there is no title: the output is measured: false, its reason, no text.
  --unmeasured reads it all the same, still marked measured: false.
- **Financial statements** (profile "statements", schemas/fs-read.schema.json) are read
  as the statement sets were: the balance sheet, income statement and cash flow, each
  figure sure or empty. Refused without a symbol in the listing (a bank's, securities
  firm's, insurer's or fund manager's forms differ, and only the listing tells), for those
  firms, and for capital-adequacy reports; a file that reads mostly as English is not measured,
  unless a whole Vietnamese copy is bound with the English one: then that copy is read. No
  file is refused for its language unless English was found in it.
- **Columns:** per page, each value column's own heading (`headings`) and the text of a merged
  cell over it (`merged_headings`), as printed inside the table; either may be empty. "[?]" in
  `merged_headings` ("Quý [?]") is a number that was printed and not read, never a guess.
  Not as printed or read: "Quý 1V" is given as "Quý IV", and "Quý /" as "Quý I"
  where nothing else can be meant.
  `merged_how` says per value column how the merged heading was got: "read" (read where it
  stands, at first or on a second reading of its crop), "filing" (a number of it worked out from
  the rest of the filing: not a reading of that spot), "unread" (it has "[?]") or "" (none).
- **Company:** only when it matches the listing's name for the meta's symbol; else empty.
- **Number, place:** as the rule found them, "rule, unchecked".
- **Date:** checked against the meta's published day when given: a date after it (one
  day's grace) disagrees and is left empty. The check was never measured.

Nothing kept, nothing fetched: page images go to a temporary folder; the meta and the
PDF's path are never written or logged; the listing is read from its cache, never fetched.

Meta: {"title": ..., "symbol": ... (optional), "published": "YYYY-MM-DD..." (optional)}.
A batch is a JSON-lines file of {"pdf": path, "meta": {...}}: the models load once.

Writes <out>/<first 16 hex of the SHA-256>.json per PDF, valid against
schemas/read.schema.json (schemas/fs-read.schema.json for statements), and prints per PDF its batch line, output file and status. One
output per PDF: a later job for the same PDF replaces it.
Exit 0: all read; 2: some refused, none failed; 1: any failed.

Usage:
  .venv-paddle/bin/python -I tools/read.py some.pdf --meta meta.json --out folder
  .venv-paddle/bin/python -I tools/read.py --batch jobs.jsonl --out folder
"""
import argparse
import json
import os
import re
import sys
import tempfile
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)                                         # works under python -I too
from grow_set_b import wanted  # noqa: E402
from sort_kinds import PROFILE, fold, kind_of  # noqa: E402

VERSION = "0.5.0"                   # the tool's
SCHEMA = "urn:schema:pdf-read:1"    # schemas/read.schema.json's $id; its major number
FS_SCHEMA = "urn:schema:fs-read:2"  # schemas/fs-read.schema.json's
CAPITAL = re.compile(r"ty le an toan tai chinh")     # filed as a statement, a capital-adequacy report
# Insurers (Bao Viet, PVI, Bao Minh) and a fund manager (Dragon Capital Vietnam) that
# grow_set_h.financial cannot tell by the listed name. Kept here: that rule also decides the
# sets' draws.
UNNAMED_FIRMS = frozenset({"BVH", "PVI", "BMI", "DCV"})
FS_NOTES = [
    "Financial statements are not passed. They were tested on seven fresh sets, each scored once; "
    "the last met its minimum mark on five scores and missed one. METHOD.md gives the scores and limits.",
    "A figure is given only when the reader is sure of it. An empty one is final: no person checks it.",
    "A figure is a whole number with its sign, in the statement's unit, as printed; \"-\" is zero. "
    "Figures are never corrected, even where the filing disagrees with itself.",
    "Read: the balance sheet, income statement and cash flow. Not read: the notes, the auditor's report.",
]
FIELDS = ("company", "number", "place", "date")
GRACE = timedelta(days=1)           # a document dated the day after it was published: time zones
VI_DATE_RE = re.compile(r"ngày\s*(\d{1,2})\s*tháng\s*(\d{1,2})\s*năm\s*(\d{4})", re.I)
EN_DATE_RE = re.compile(r"([a-z]{3})[a-z]*\.?\s*(\d{1,2})\s*(?:st|nd|rd|th)?\s*,?\s*(\d{4})", re.I)
MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
NOTES_SWAP = {
    "Every number on an unsure line is left empty, [?], for a person.":
        "Every number on an unsure line is left empty, [?]. No person checks it: empty is final.",
}
WEAK = ("Weak spots: the heading's document number and dates, which no person checks here: "
        "\"how\" says how each value was got. The company is given only when it matches the listing.")


class Refused(Exception):
    pass


def day_of(text: str) -> date | None:
    """A heading date, Vietnamese or English, as a day; None when it is not one."""
    try:
        if m := VI_DATE_RE.search(text):
            return date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
        if (m := EN_DATE_RE.search(text)) and m.group(1).lower() in MONTHS:
            return date(int(m.group(3)), MONTHS.index(m.group(1).lower()) + 1, int(m.group(2)))
    except ValueError:
        pass
    return None


def published_of(meta: dict) -> date | None:
    v = meta.get("published")
    if v is None:
        return None
    try:
        return date.fromisoformat(str(v)[:10])
    except ValueError:
        raise ValueError("meta.published is not a date (YYYY-MM-DD)") from None


def profile_of(meta: dict) -> str:
    """"statements" for a financial statement's title, else "disclosures"."""
    title = meta.get("title")
    ok = isinstance(title, str) and title.strip()
    return "statements" if ok and PROFILE.get(kind_of(title)) == "financial_statements" else "disclosures"


def refusal(meta: dict, symbols: dict | None = None) -> str | None:
    """Why this filing is not read, from its meta alone; None to read it."""
    title = meta.get("title")
    if not isinstance(title, str) or not title.strip():
        return "no title in the meta: its kind cannot be told"
    if profile_of(meta) == "statements":
        if CAPITAL.search(fold(title)):
            return "a capital-adequacy report: not measured"
        symbol = meta.get("symbol")
        if not symbol:
            return "statements need a symbol in the meta: a financial firm's forms cannot be ruled out without it"
        if symbols is None:
            return "statements need the cached listing: a financial firm's forms cannot be ruled out without it"
        names = symbols.get(str(symbol).upper())
        if not names:
            return "symbol not in the listing: a financial firm's forms cannot be ruled out"
        from grow_set_h import financial
        if str(symbol).upper() in UNNAMED_FIRMS or financial(names):
            return ("a bank's, securities firm's, insurer's, fund manager's or finance company's statements: "
                    "their forms differ, not measured")
        return None
    kind = kind_of(title)
    if not wanted(kind):
        return f"a kind not measured: {kind}"
    return None


def figure(v: dict | None, k: int, row: dict, unchecked: set) -> dict:
    """One cell of a statement row: the value when sure, else null and why."""
    if k in row.get("blank", ()):
        return {"value": None, "how": "looked at, no ink"}
    if not v:
        return {"value": None, "how": "no figure found"}
    if k in unchecked:
        return {"value": None, "how": "its column's printed sums mostly fail"}
    if v.get("value") is None:
        return {"value": None, "how": "unsure"}
    return {"value": v["value"], "how": "read"}


def statements_out(found: list[dict], left_out: list[dict]) -> dict:
    """The statements as the output gives them: no boxes, every figure sure or empty."""
    from fs_codes import form_of
    out = []
    for s in found:
        heads = {c["page"]: (c["merged_headings"], c["headings"], c["merged_how"]) for c in s["columns"]}
        unchecked = set(s.get("sums_fail", ()))
        out.append({
            "statement": s["statement"], "title": s["title"], "form_printed": s["form"],
            "unit": s["unit"], "pages": s["pages"],
            "columns": [{"page": pg, "merged_headings": heads.get(pg, ([], [], []))[0],
                         "headings": heads.get(pg, ([], [], []))[1],
                         "merged_how": heads.get(pg, ([], [], []))[2]} for pg in s["pages"]],
            "rows": [{"code": r["code"], "code_sure": r["code_sure"], "label": r["label"],
                      "note": r["note"], "page": r["page"],
                      **({"printed": r["printed"]} if r.get("printed") else {}),
                      "values": [figure(v, k, r, unchecked) for k, v in enumerate(r["values"])]}
                     for r in s["rows"]],
        })
    return {"form": form_of(found), "statements": out,
            "left_out": [{"page": w["page"], "why": f"its heading ({w['title']}) and codes ({w['codes']}) disagree"}
                         for w in left_out]}


def read_statements(path: str, readers, why: str | None) -> dict:
    """A financial statement read as the statement sets were: drawn (text-layer pages
    rendered too), sideways pages turned, looked at again, then its rows placed. why: the
    refusal it is read in spite of (--unmeasured), or None."""
    from fs_rows import statements_of
    from fs_turn import upright
    from grow_set_h import bound_copy, few_marks, languages, mostly_english, shown_vietnamese
    from read_pdf import COARSE_PPI, draft, look_again
    from sample_pairs import sha256_of
    head = {"schema": FS_SCHEMA, "tool": VERSION, "profile": "statements", "sha256": sha256_of(path)}
    with tempfile.TemporaryDirectory() as tmp:
        d = draft(path, tmp, readers, None)
        images = os.path.join(tmp, "images")
        english = {**head, "measured": False,
                   "reason": "English pages, and no whole statements shown to be Vietnamese: "
                             "statements were measured in Vietnamese only",
                   "notes": FS_NOTES}
        # Few marks may be a poor reading: the language counts only where English is found.
        doubt = few_marks(d) and not {"en", "both"}.isdisjoint(languages(d).values())
        copy = bound_copy(d) if doubt else set()
        if copy:
            d["pages"] = [p for p in d["pages"] if p["page"] not in copy]
        elif doubt and mostly_english(d):
            return english
        upright(d, images, readers)
        look_again(d, images, path, readers)
        left_out = []
        found = statements_of(d, path, images=images, warnings=left_out)
        if copy and {s["statement"] for s in found} != {"B01", "B02", "B03"}:
            return english                  # the Vietnamese pages are no whole copy: a letter, a part
        used = {n for s in found for n in s["pages"]}
        if doubt and used and not shown_vietnamese(d, used):
            return english                  # English statements are found too, by their codes
        coarse = [p["page"] for p in d["pages"] if p.get("coarse") and (p["page"] in used or not found)]
    notes = list(FS_NOTES)
    if copy:
        notes.append(f"Pages {min(copy)} to {max(copy)} read as English, taken as a copy bound into the file: not read.")
    if coarse:
        which = (f"Page {coarse[0]} is" if len(coarse) == 1
                 else f"Pages {', '.join(map(str, coarse))} are")
        notes.append(f"{which} too coarse to read well (under {COARSE_PPI} "
                     "pixels an inch): the reader is unsure of almost every figure there and leaves it empty. "
                     "A finer copy of the filing may be read.")
    out = {**head, "measured": why is None}
    if why:
        out["reason"] = why + "; read on request (--unmeasured)"
    return {**out, "notes": notes, **statements_out(found, left_out)}


def fields_of(d: dict, kinds: dict, filer_state: str, published: date | None) -> dict:
    """One document's heading fields, each {value, how}, nothing left for a person."""
    out = {}
    found = any(d.get(f) for f in FIELDS)
    for f in FIELDS:
        g = d.get(f) or {"value": None}
        v = g["value"]
        if not found:
            out[f] = {"value": None, "how": "no heading found"}
        elif v is None:
            out[f] = {"value": None, "how": "not found by the rule, or on an unsure line"}
        elif f == "company":
            if filer_state != "listed":
                out[f] = {"value": None, "how": filer_state}
            elif not g.get("listing"):
                out[f] = {"value": None, "how": "does not match the listing"}
            elif kinds[g["page"]] == "read":
                out[f] = {"value": v, "how": "matches the listing (provisional)"}
            else:
                out[f] = {"value": v, "how": "matches the listing, on a text layer (untested)"}
        elif f == "date" and published is not None:
            day = day_of(v)
            if day is None:
                out[f] = {"value": v, "how": "rule, unchecked"}
            elif day > published + GRACE:
                out[f] = {"value": None, "how": "disagrees with meta"}
            else:
                out[f] = {"value": v, "how": "consistent with meta (untested)"}
        else:
            out[f] = {"value": v, "how": "rule, unchecked"}
    return out


def notes_of(notes: list[str]) -> list[str]:
    out = []
    for n in notes:
        if n.startswith("Weak spots:"):
            out.append(WEAK)
        elif n.startswith("The company is compared with the listing"):
            continue                                # the review page's note; "how" says it here
        else:
            out.append(NOTES_SWAP.get(n, n))
    return out


def head_of(meta: dict) -> dict:
    """An output's first fields, by the profile its meta asks for."""
    if profile_of(meta) == "statements":
        return {"schema": FS_SCHEMA, "tool": VERSION, "profile": "statements"}
    return {"schema": SCHEMA, "tool": VERSION, "profile": "disclosures"}


def read_one(path: str, meta: dict, readers, symbols: dict | None, unmeasured: bool) -> dict:
    from read_pdf import draft
    from sample_pairs import sha256_of
    sha = sha256_of(path)
    head = {"schema": SCHEMA, "tool": VERSION, "profile": "disclosures", "sha256": sha}
    published = published_of(meta)
    why = refusal(meta, symbols)
    if why and not unmeasured:
        raise Refused(why)
    if profile_of(meta) == "statements":
        return read_statements(path, readers, why)
    symbol = meta.get("symbol")
    filer, filer_state = None, "listed"
    if not symbol:
        filer_state = "no symbol in the meta"
    elif symbols is None:
        filer_state = "no cached listing here"
    elif not (filer := symbols.get(str(symbol).upper())):
        filer_state = "symbol not in the listing"
    with tempfile.TemporaryDirectory() as tmp:
        d = draft(path, tmp, readers, filer, show=False)
    kinds = {p["page"]: p["kind"] for p in d["pages"]}
    docs = [{"doc": x["doc"], "pages": x["pages"], "fields": fields_of(x, kinds, filer_state, published)}
            for x in d["documents"]]
    pages = []
    for p in d["pages"]:
        q = {"page": p["page"], "kind": p["kind"]}
        for k in ("why", "english", "seal"):
            if p.get(k):
                q[k] = p[k]
        q["lines"] = [{"text": ln["text"], "sure": ln["sure"]} for ln in p["lines"]]
        pages.append(q)
    out = {**head, "measured": why is None}
    if why:
        out["reason"] = why + "; read on request (--unmeasured)"
    return {**out, "notes": notes_of(d["notes"]), "documents": docs, "pages": pages}


def jobs_of(a) -> list[tuple[str, dict]]:
    if a.batch:
        jobs = []
        with open(a.batch, encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    j = json.loads(line)
                    jobs.append((j.get("pdf"), j.get("meta")))
        return jobs
    if not a.pdf or not a.meta:
        sys.exit("give a PDF and --meta, or --batch")
    with open(a.meta, encoding="utf-8") as fh:
        return [(a.pdf, json.load(fh))]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("pdf", nargs="?")
    ap.add_argument("--meta", help="a JSON file: title, symbol, published")
    ap.add_argument("--batch", help="a JSON-lines file of {pdf, meta}")
    ap.add_argument("--out", required=True, help="the folder for the outputs")
    ap.add_argument("--unmeasured", action="store_true", help="read kinds never measured, by hand only")
    ap.add_argument("--device", default="gpu:0")
    a = ap.parse_args()
    jobs = [(os.path.abspath(p) if isinstance(p, str) else p, m) for p, m in jobs_of(a)]
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    os.chdir(ROOT)                          # the weights and the listing's cache are found from here
    from listing import CACHE
    symbols = None
    if os.path.exists(CACHE):
        with open(CACHE, encoding="utf-8") as fh:
            symbols = json.load(fh)["symbols"]
    readers, failed, refused = None, 0, 0
    for i, (path, meta) in enumerate(jobs, 1):
        name, status = None, "read"
        try:
            if not isinstance(path, str) or not isinstance(meta, dict):
                raise ValueError("a job needs a pdf path and a meta object")
            if not os.path.isfile(path):
                raise ValueError("no such file")
            if readers is None and (a.unmeasured or not refusal(meta, symbols)):
                from read_pdf import ROUND1, Readers
                readers = Readers(ROUND1, a.device)
            r = read_one(path, meta, readers, symbols, a.unmeasured)
        except Refused as e:
            from sample_pairs import sha256_of
            r = {**head_of(meta), "sha256": sha256_of(path), "measured": False, "reason": str(e)}
            status, refused = "refused", refused + 1
        except Exception as e:                      # noqa: BLE001  one file's failure is its own
            r = {**head_of(meta if isinstance(meta, dict) else {}), "measured": False,
                 "reason": "failed: " + (type(e).__name__ + ": " + str(e).replace(str(path), "<pdf>"))[:200]}
            status, failed = "failed", failed + 1
            try:
                from sample_pairs import sha256_of
                r["sha256"] = sha256_of(path)
            except Exception:                        # noqa: BLE001
                pass
        name = (r["sha256"][:16] if r.get("sha256") else f"failed-{i}") + ".json"
        tmp = os.path.join(out, name + ".tmp")
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(r, fh, ensure_ascii=False, indent=1)
        os.replace(tmp, os.path.join(out, name))
        print(json.dumps({"job": i, "out": name, "status": status}), flush=True)
    sys.exit(1 if failed else 2 if refused else 0)


if __name__ == "__main__":
    main()
