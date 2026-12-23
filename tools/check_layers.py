"""How often does the reader trust a text layer that is not the page's text?

The test was fixed before the draw. Three steps:

  walk     The HOSE + HNX listing in the seed's order. Per filing (the disclosures
           profile less insider trades and personnel filings, set B's privacy
           filters, files in no other set), the pages the reader would return as
           "text layer": an own layer, not skipped, not text_from_paper, not
           layer_broken. One drawn at random per filing, at most PER_COMPANY filings
           per company, TRIES_PER_COMPANY opened at most. Stops at --pages or the
           listing's end. Each page is sorted by set B's text rule on its layer.
  --twins  Pages that fail the text rule are printed at DPI to one-page PDFs, with a
           batch file for tools/read.py (the GPU step, these pages only).
  --report Reads the OCR back: a failing page is a wrong layer when the OCR reads
           Vietnamese, an English page otherwise. Scores rules R1 and R2.

Writes, under <work> (gitignored): companies.jsonl (resume), filings.jsonl, pages.jsonl
(labels), files.jsonl (where each drawn file is cached), twins/, jobs.jsonl. The draw goes to <out>, committed: per page the symbol,
kind, PDF URL, SHA-256, page, page_image, paper and the text checks; no text. It sits in
sets/ so later sets stay apart from its files; it is never scored or tuned on.

--from-cache draws from <cache> instead of the listing: the cache files in the seed's
order, files in no other set, one trusted page per file (symbol, kind and URL unknown,
left out). The draw that was run; the listing walk was stopped as too slow.

Usage:
  python -I tools/check_layers.py --seed 74 --from-cache --work data/layers --out sets/disclosures-layers-74.jsonl
  python -I tools/check_layers.py --twins --work data/layers --out sets/disclosures-layers-74.jsonl
  .venv-paddle/bin/python -I tools/read.py --batch data/layers/jobs.jsonl --out data/layers/read --device gpu:0 --unmeasured
  python -I tools/check_layers.py --report --work data/layers --out sets/disclosures-layers-74.jsonl
"""
import argparse
import hashlib
import json
import os
import random
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # works under python -I too
from grow_set_a import Labels, raw_chars  # noqa: E402
from grow_set_b import BROKEN_SHARE, MARKED_SHARE, MIN_WORDS, SYLLABLE_SHARE, other_sets, wanted  # noqa: E402,F401
from label_pages import kept_text, read_pages, signature_boxes  # noqa: E402
from privacy import court_ruling, named_file  # noqa: E402
from read_pdf import layer_broken  # noqa: E402
from records import write_jsonl  # noqa: E402
from sample_pairs import Client, article_items, disclosures, log, sha256_of  # noqa: E402
from sort_kinds import kind_of  # noqa: E402
from syllables import normal, page_check  # noqa: E402

PER_COMPANY = 3
TRIES_PER_COMPANY = 20
DPI = 200
CATCH, COST = 0.90, 0.05        # the decision's marks, fixed before the draw


def text_rule(c: dict) -> str:
    """Set B's text rule on a layer: pass, few words or fail."""
    if c["words"] < MIN_WORDS:
        return "few words"
    if c["syllables"] < SYLLABLE_SHARE or c["marked"] < MARKED_SHARE:
        return "fail"
    return "pass"


def trusted(path: str, rows: list[dict]) -> list[dict]:
    """The pages the reader would return as "text layer", with their checks."""
    text = read_pages(path)
    if not text:
        return []
    kept = [kept_text(pg["blocks"], signature_boxes(pg["blocks"])) for pg in text]
    if court_ruling([normal(t) for t in kept]):
        return []
    out = []
    for r in rows:
        if r.get("skip") or r.get("error") or not r["text_layer"] or r.get("text_from_paper"):
            continue
        t = kept[r["page"] - 1]
        if layer_broken(t):
            continue
        c = page_check(normal(t))
        out.append({"page": r["page"], "page_image": bool(r.get("page_image")),
                    "paper": r.get("paper"), **c, "rule": text_rule(c)})
    return out


def try_filing(c, sym, item, cache, labels, used) -> tuple[dict, dict | None]:
    files = [it for it in article_items(c, sym, item) if it["lang"] != "en"]
    if not files:
        return {"result": "no Vietnamese file"}, None
    f = files[0]
    if named_file(f["file"]):
        return {"result": "file name names a person"}, None
    path, why = c.download(f["pdf"], cache)
    if not path:
        return {"result": why}, None
    sha = sha256_of(path)
    if sha in used:
        return {"result": "file in a set"}, None
    if not sum(raw_chars(path)):
        return {"result": "no text layer"}, None
    pages = trusted(path, labels.of(path))
    if not pages:
        return {"result": "no trusted page"}, None
    p = random.Random(sha).choice(pages)
    with open(os.path.join(os.path.dirname(labels.path), "files.jsonl"), "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"sha256": sha, "path": os.path.abspath(path)}) + "\n")
    return {"result": f"{len(pages)} trusted pages"}, {
        "symbol": sym, "kind": f["kind"], "pdf": f["pdf"], "sha256": sha, **p}


def walk(a):
    os.makedirs(a.work, exist_ok=True)
    os.makedirs(a.cache, exist_ok=True)
    walked_path = os.path.join(a.work, "companies.jsonl")
    filings_path = os.path.join(a.work, "filings.jsonl")
    walked = {}
    if os.path.exists(walked_path):
        with open(walked_path, encoding="utf-8") as fh:
            for line in fh:
                r = json.loads(line)
                walked[r["symbol"]] = r
    chosen = [p for r in walked.values() for p in r.get("chosen", [])]
    used = other_sets(a.out) | {p["sha256"] for p in chosen}
    labels = Labels(os.path.join(a.work, "pages.jsonl"))
    c = Client()
    universe = c.listing()
    order = random.Random(a.seed).sample(universe, len(universe))
    log(f"listing: {len(universe)} stocks; {len(walked)} walked before, {len(chosen)} pages")
    for n, sym in enumerate(order, 1):
        if len(chosen) >= a.pages:
            break
        if sym in walked:
            continue
        rec = {"symbol": sym, "order": n, "chosen": []}
        try:
            disc = disclosures(c.feed(sym, a.feed_pages))
        except Exception as e:
            log(f"[{n}/{len(order)}] {sym}: feed failed ({type(e).__name__})")
            continue
        rng = random.Random(f"{a.seed}:{sym}")
        todo = [i for i in disc if wanted(kind_of((i.get("Title") or "").strip()))]
        rec["filings"] = len(todo)
        for tries, item in enumerate(rng.sample(todo, len(todo)), 1):
            if len(rec["chosen"]) >= PER_COMPANY or tries > TRIES_PER_COMPANY:
                break
            try:
                what, page = try_filing(c, sym, item, a.cache, labels, used)
            except Exception as e:
                what, page = {"result": f"failed ({type(e).__name__})"}, None
            with open(filings_path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"symbol": sym, "article": item.get("URL"), **what},
                                    ensure_ascii=False) + "\n")
            if page:
                rec["chosen"].append(page)
                used.add(page["sha256"])
        chosen += rec["chosen"]
        log(f"[{n}/{len(order)}] {sym}: {len(rec['chosen'])} pages; draw holds {len(chosen)}")
        walked[sym] = rec
        with open(walked_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        write_jsonl(a.out, sorted(chosen, key=lambda p: (p["symbol"], p["pdf"], p["page"])))
    write_jsonl(a.out, sorted(chosen, key=lambda p: (p["symbol"], p["pdf"], p["page"])))
    print(json.dumps({"companies_walked": len(walked), "pages": len(chosen)}))


def from_cache(a):
    """The draw from our own cache (changed before any result was read)."""
    os.makedirs(a.work, exist_ok=True)
    seen_path = os.path.join(a.work, "seen.jsonl")
    seen = {}
    if os.path.exists(seen_path):
        with open(seen_path, encoding="utf-8") as fh:
            for line in fh:
                r = json.loads(line)
                seen[r["file"]] = r
    chosen = [r["page"] for r in seen.values() if r.get("page")]
    used = other_sets(a.out) | {p["sha256"] for p in chosen}
    labels = Labels(os.path.join(a.work, "pages.jsonl"))
    names = sorted(n for n in os.listdir(a.cache) if n.endswith(".pdf"))
    order = random.Random(a.seed).sample(names, len(names))
    log(f"cache: {len(names)} files; {len(seen)} seen before, {len(chosen)} pages")
    for n, name in enumerate(order, 1):
        if len(chosen) >= a.pages:
            break
        if name in seen:
            continue
        path = os.path.join(a.cache, name)
        rec, page = {"file": name}, None
        try:
            sha = sha256_of(path)
            if sha in used:
                rec["result"] = "file in a set"
            elif not sum(raw_chars(path)):
                rec["result"] = "no text layer"
            else:
                pages = trusted(path, labels.of(path))
                if not pages:
                    rec["result"] = "no trusted page"
                else:
                    page = {"sha256": sha, **random.Random(sha).choice(pages)}
                    rec["result"] = f"{len(pages)} trusted pages"
        except Exception as e:
            rec["result"] = f"failed ({type(e).__name__})"
        if page:
            rec["page"] = page
            chosen.append(page)
            used.add(page["sha256"])
            with open(os.path.join(a.work, "files.jsonl"), "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"sha256": page["sha256"], "path": os.path.abspath(path)}) + "\n")
            write_jsonl(a.out, sorted(chosen, key=lambda p: (p["sha256"], p["page"])))
        seen[name] = rec
        with open(seen_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec) + "\n")
        if n % 25 == 0:
            log(f"[{n}/{len(order)}] draw holds {len(chosen)}")
    write_jsonl(a.out, sorted(chosen, key=lambda p: (p["sha256"], p["page"])))
    print(json.dumps({"files_seen": len(seen), "pages": len(chosen)}))


def load(out: str) -> list[dict]:
    with open(out, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh]


def twins(a):
    """One-page printed PDFs of the pages that fail the text rule, and their batch."""
    from PIL import Image
    tw = os.path.join(a.work, "twins")
    os.makedirs(tw, exist_ok=True)
    with open(os.path.join(a.work, "files.jsonl"), encoding="utf-8") as fh:
        by_sha = {r["sha256"]: r["path"] for r in map(json.loads, fh)}
    jobs = []
    for p in load(a.out):
        if p["rule"] != "fail":
            continue
        src = by_sha.get(p["sha256"])
        if not src:
            log(f"{p['sha256'][:12]}: not in the cache")
            continue
        dst = os.path.join(tw, f"{p['sha256'][:16]}-{p['page']}.pdf")
        if not os.path.exists(dst):
            with tempfile.TemporaryDirectory() as tmp:
                subprocess.run(["pdftoppm", "-r", str(DPI), "-f", str(p["page"]), "-l", str(p["page"]),
                                "-png", src, os.path.join(tmp, "p")], check=True, timeout=300)
                png = os.path.join(tmp, sorted(os.listdir(tmp))[0])
                Image.open(png).convert("RGB").save(dst, resolution=DPI)
        jobs.append({"pdf": os.path.abspath(dst), "meta": {"sha256": p["sha256"], "page": p["page"]}})
    write_jsonl(os.path.join(a.work, "jobs.jsonl"), jobs)
    print(json.dumps({"twins": len(jobs)}))


def ocr_reads_vietnamese(reading: dict) -> bool | None:
    lines = [ln["text"] for pg in reading.get("pages", []) for ln in pg.get("lines", [])]
    if not lines:
        return None
    c = page_check(normal("\n".join(lines)))
    return c["syllables"] >= SYLLABLE_SHARE and c["marked"] >= MARKED_SHARE


def report(a):
    pages = load(a.out)
    rd = os.path.join(a.work, "read")
    verdict = {}
    for name in sorted(os.listdir(os.path.join(a.work, "twins"))):
        twin = os.path.join(a.work, "twins", name)
        key = hashlib.sha256(open(twin, "rb").read()).hexdigest()[:16]
        rp = os.path.join(rd, key + ".json")
        if os.path.exists(rp):
            with open(rp, encoding="utf-8") as fh:
                verdict[name[:-4]] = ocr_reads_vietnamese(json.load(fh))
    for p in pages:
        if p["rule"] == "fail":
            v = verdict.get(f"{p['sha256'][:16]}-{p['page']}")
            p["sort"] = "not read" if v is None else "wrong layer" if v else "English page"
        else:
            p["sort"] = p["rule"]
    n = len(pages)
    wrong = [p for p in pages if p["sort"] == "wrong layer"]
    good = [p for p in pages if p["sort"] in ("pass", "English page")]
    rules = {"R1": lambda p: p["page_image"], "R2": lambda p: p["rule"] == "fail"}
    rules["R1+R2"] = lambda p: rules["R1"](p) or rules["R2"](p)
    out = {"pages": n, "files": len({p["sha256"] for p in pages}),
           "sorted": {s: sum(p["sort"] == s for p in pages) for s in
                      ("pass", "few words", "wrong layer", "English page", "not read")},
           "wrong layer on a full-page image": sum(p["page_image"] for p in wrong),
           "rules": {}}
    for name, f in rules.items():
        caught = sum(map(f, wrong))
        cost = sum(map(f, good))
        vi = [p for p in good if p["sort"] != "English page"]
        n_vi = n - (len(good) - len(vi))
        cost_vi = sum(map(f, vi))
        out["rules"][name] = {"caught": caught, "of_wrong": len(wrong),
                              "good sent to OCR": cost, "share of trusted": round(cost / n, 4) if n else None,
                              "meets marks": bool(wrong) and caught >= CATCH * len(wrong) and cost <= COST * n,
                              # English pages left out of both counts
                              "share without English": round(cost_vi / n_vi, 4) if n_vi else None,
                              "meets marks without English": bool(wrong) and caught >= CATCH * len(wrong)
                              and cost_vi <= COST * n_vi}
    print(json.dumps(out, indent=2, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--seed", type=int)
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--pages", type=int, default=300)
    ap.add_argument("--feed-pages", type=int, default=3, help="20 items per page")
    ap.add_argument("--cache", default="cache/pdfs")
    ap.add_argument("--from-cache", action="store_true", help="draw from --cache, not the listing")
    ap.add_argument("--twins", action="store_true")
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args()
    if a.twins:
        twins(a)
    elif a.report:
        report(a)
    else:
        if a.seed is None:
            ap.error("--seed is needed for the draw")
        (from_cache if a.from_cache else walk)(a)


if __name__ == "__main__":
    main()
