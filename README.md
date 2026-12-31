# tre-ocr

**OCR for scanned Vietnamese stock-exchange filings that leaves a doubtful figure empty
instead of guessing it.**

tre-ocr reads filings by listed Vietnamese companies, many of which are published only as
scans. From a disclosure it gives the text line by line and the heading fields. From a
financial statement it gives rows of codes, labels and figures, as JSON and, by one more
command, as CSV.

It is intended for people and programs that need figures from scanned filings as data. A
number it is not sure of is marked or left empty, so checking can start there. It is a
[Tern Labs](https://ternlabs.io) project.

- Numbers marked sure or left unsure; in the disclosures test, 1 of 535 sure numbers wrong
- Balance sheet, income statement and cash flow as rows (measured, not passed)
- Local processing, with or without a GPU; no document is sent anywhere
- Pass marks fixed before each test; scores published, failed ones included
- Code and weights under Apache-2.0, free also for commercial use

> **Status:** v0.5.0. Scanned stock-exchange disclosures have passed their test. Financial
> statements are **measured, not passed** (figures under the wrong statement: 2.11%, mark at
> most 1%). On 30 large companies, v0.4.0 got 86.33% of the headline figures right, mark at
> least 96%: **missed**. See [Limitations](#limitations).

![A scanned results notice on the left and what the tool read from it on the right, with every figure in the table read correctly](demo/media/sample-page.svg)

*An invented, cleanly scanned page (the company does not exist) and the tool's unedited
output for it. All numbers are read correctly and marked sure, the 18 figures of the table
included. The words are not perfect.*

## Contents

- [Features](#features)
- [Quick start](#quick-start)
- [Output](#output)
- [Disclosures](#disclosures)
- [Financial statements](#financial-statements)
- [Tools](#tools)
- [Verification](#verification)
- [Limitations](#limitations)
- [Questions](#questions)
- [Contributing](#contributing)
- [License](#license)

## Features

| Area | Provided |
|---|---|
| Disclosure text | Resolutions, notices and similar filings, line by line, each line marked sure or unsure; numbers on an unsure line are left empty (`[?]`) |
| Heading fields | Company, document number, place and date, each with how it was obtained; the company is compared with the exchange listing |
| Financial statements (not passed) | Balance sheet, income statement and cash flow as rows: code, label, note and one value per column, or empty with the reason |
| Output formats | JSON with published schemas; CSV for financial statements |
| Review | A local page on which a person fills in what a disclosure draft left empty |
| Automation | One command for one filing or a batch |
| Refusals | A filing of a kind not handled is refused, for example statements of banks, securities firms, insurers, fund managers and finance companies |

## Quick start

Requirements:

- Python 3.10 or later
- poppler-utils
- A GPU with CUDA 12, used by default, or `--device cpu`, which is slow

Run all commands from the repository root.

```bash
python3 -m venv .venv-paddle
source .venv-paddle/bin/activate

# GPU: paddlepaddle-gpu comes from Paddle's own package index
pip install -r requirements-reader.txt \
    --extra-index-url https://www.paddlepaddle.org.cn/packages/stable/cu126/
# CPU instead:
#   pip install paddlepaddle==3.2.1 paddleocr==3.7.0 paddlex==3.7.2 -r requirements.txt

bash tools/get_weights.sh        # the fine-tuned recogniser, hash-checked

python -I tools/read_pdf.py some.pdf --out cache/drafts
```

PaddleOCR downloads its stock models on the first run. The run writes
`cache/drafts/some.draft.json`, a draft of the disclosure for a person to review, and the
page images beside it.

## Output

The example is a real run of `tools/read.py` on
[two invented statement pages](demo/output/sample-statement-pages.svg).

> **Measured, not passed.** Check any figure relied on against the page.

An excerpt of the JSON, two of its rows, each joined onto one line:

```json
{
 "statement": "B01", "unit": "VND",
 "columns": [{"page": 1, "merged_headings": ["", ""], "headings": ["Số cuối kỳ", "Số đầu năm"], "merged_how": ["", ""]}],
 "rows": [
  {"code": "110", "code_sure": true, "label": "I. Tiền và các khoản tương đương tiền", "note": "V.1", "page": 1, "values": [{"value": 48215630274, "how": "read"}, {"value": 39874105662, "how": "read"}]},
  {"code": "223", "code_sure": true, "label": "- Giá trị hao mòn lũy kế", "note": "", "page": 1, "values": [{"value": -97356204813, "how": "read"}, {"value": -81629447502, "how": "read"}]}
 ]
}
```

The same rows in the CSV, some columns left out:

| code | label | note | heading_1 | value_1 | how_1 | heading_2 | value_2 | how_2 |
|---|---|---|---|---:|---|---|---:|---|
| 110 | I. Tiền và các khoản tương đương tiền | V.1 | Số cuối kỳ | 48215630274 | read | Số đầu năm | 39874105662 | read |
| 223 | '- Giá trị hao mòn lũy kế |  | Số cuối kỳ | -97356204813 | read | Số đầu năm | -81629447502 | read |

Result of this run and its known flaws:

- All 66 figures of the two pages are right.
- All four column headings were read: "Số cuối kỳ" and "Số đầu năm" on the balance sheet,
  "Quý 3/2025" and "Quý 3/2024" on the income statement. These pages have no merged heading.
- One note reference ran into its row's label.

Full files: [JSON](demo/output/sample-statement.json),
[CSV](demo/output/sample-statement.csv) and
[how they were made](demo/output/README.md). Schemas:
[`schemas/fs-read.schema.json`](schemas/fs-read.schema.json) for statements,
[`schemas/read.schema.json`](schemas/read.schema.json) for disclosures.

For the page in the picture, see its
[draft](demo/output/sample-page.draft.json). In it, "Cổ phần" came out once as "Cổ phân",
"TỔNG GIÁM ĐỐC" beside the stamp is missing, and six lines without a number, among them
the company's name at the top, are marked unsure.

## Disclosures

For a person, `tools/read_pdf.py` writes a draft (see [Quick start](#quick-start)) and
`tools/review.py` opens a local page to review it:

```bash
python -I tools/review.py cache/drafts/some.draft.json --open
```

For a program, with no person to check, `tools/read.py` takes the PDF and what is known
about the filing:

```bash
echo '{"title": "Nghị quyết Hội đồng quản trị", "symbol": "XYZ"}' > meta.json
python -I tools/read.py some.pdf --meta meta.json --out results
```

- The draft holds each page's lines, marked sure or unsure, and the heading fields. A field
  found by rule is left for a person to confirm; a company that matches the exchange listing
  on a scanned page stands. `--symbol` gives `read_pdf.py` the symbol to compare with.
- `read.py` writes JSON that follows [`schemas/read.schema.json`](schemas/read.schema.json).
  Every heading field says how it was obtained, and an empty value is final.
- `read.py` gives the company only when it matches the listing's name for the symbol. This
  needs the cached listing (see [Financial statements](#financial-statements)); without it
  the field is left empty.
- `meta.json` takes `title`, `symbol` and `published` (`YYYY-MM-DD`). A filing with no
  title, or of a kind not measured, is refused.
- `--batch jobs.jsonl` reads many filings, one `{"pdf": ..., "meta": ...}` per line.

## Financial statements

**Measured, not passed.** Check any figure relied on against the page. On the last test
set, five of six scores met at least their minimum marks. Figures filed under the wrong
statement missed: 2.11%, mark at most 1%. Statements are released with their scores by
decision, not by a pass.

`tools/read.py` reads a filing as a statement when its title says it is one. It needs the
stock symbol and a cached copy of the exchange listing, which is how it tells a bank or an
insurer from other companies (three insurers and a fund manager that the name rule does
not find are listed by symbol in `tools/read.py`). Fetch the listing once, from Vietcap's
public symbol list. Then run with the filing's own title and symbol:

```bash
python -I -c "import sys; sys.path.insert(0, 'tools'); from listing import listing; listing()"
echo '{"title": "Báo cáo tài chính quý 1 năm 2026", "symbol": "XYZ"}' > meta.json
python -I tools/read.py some.pdf --meta meta.json --out results
python -I tools/to_csv.py results/<name>.json
```

`read.py` prints the output's file name. The output follows
[`schemas/fs-read.schema.json`](schemas/fs-read.schema.json).

- Without the listing or the symbol, a statement is refused.
- A filing that reads mostly as English is not read. Where most pages have few tone
  marks because a long English copy is bound in, the whole Vietnamese copy is read and the
  notes name the pages set aside.
- A value is a whole number with its sign, or `null` with the reason. `null` is final.
- Figures are given as printed and never corrected, even where the filing disagrees with
  itself.
- The columns are not named. The caller tells the reporting period from the column
  headings. Only that period's column was scored.
- **A column heading can be missed or read from another line.**
  Each column has two: `headings`, its own, and `merged_headings`, the text of a merged cell
  over it. Check both on the page. `[?]` in `merged_headings` ("Quý [?]") means that a
  number was printed there and not read; it is never a guess.
  Two spellings are corrected: "Quý 1V" is given as "Quý IV", and "Quý /", a misread letter I,
  as "Quý I" where nothing else can be meant.
  `merged_how` says for each column how its merged heading was got: `read` (read where it
  stands, at first or on a second reading of that spot), `filing` (a number of it was not
  read there and is worked out from the rest of the filing: it is not a reading of that
  spot), `unread` (it has `[?]`), or empty (no merged heading). In CSV it is `merged_how_N`.
- The notes and the auditor's report are not read.

CSV rules:

- `to_csv.py` writes `<name>.csv` beside the JSON; `--out` picks another folder.
- One line per row, with the merged heading, own heading, value and reason for each column. An empty value stays
  empty.
- A text that starts like a formula (`- Nguyên giá`) gets a leading apostrophe.
- Excel drops the zero of a code such as `01` unless that column is imported as text.
- The JSON stays the exact record.
- CSV is for financial statements only. Other filings come out line by line, so a table in
  one, like the table in the picture, is not rebuilt as rows and columns.

## Tools

| Entry point | Purpose |
|---|---|
| `tools/get_weights.sh` | Fetches the fine-tuned recogniser and checks its hash |
| `tools/read_pdf.py` | Reads a disclosure PDF into a draft for review |
| `tools/review.py` | Serves the review page for a draft, on this machine only |
| `tools/read.py` | Reads disclosures and financial statements into JSON, for a program |
| `tools/to_csv.py` | Converts statement JSON to CSV |
| `tools/score.py` | Scores a reading of a disclosure set, A to F, against its truth |
| `tools/score_fs.py` | Scores a reading of a statement set against its truth |
| `tools/fs_truth_bundle.py` | Unpacks a published statement truth for scoring |

## Verification

Marks were fixed before each test, and each test set was scored once. The figures below
are those runs; [METHOD.md](METHOD.md) has the intervals and how truth was made.

| Capability | Result | Backed by |
|---|---|---|
| Disclosures: numbers found | 98.7% (607 of 615), mark at least 98% | [METHOD.md](METHOD.md#results), [`sets/disclosures-f.jsonl`](sets/disclosures-f.jsonl) |
| Disclosures: numbers wrong when sure | 0.19% (1 of 535), mark at most 1% | as above |
| Disclosures: numbers answered | 87.4%, mark at least 85% | as above |
| Disclosures: company field | 91.7% (22 of 24), mark at least 90% | as above |
| Statements: cells found | 97.44%, met the minimum mark (96%), not the ideal (98%) | [METHOD.md, "Set O and the release"](METHOD.md#set-o-and-the-release) |
| Statements: cells answered | 97.98%, met the ideal mark (85%) | as above |
| Statements: cells wrong when sure | 0.62%, met the minimum mark (1%), not the ideal (0.5%) | as above |
| Statements: statements found | 96.79%, met the ideal mark (95%) | as above |
| Statements: figures under the wrong statement | **2.11%, failed** (mark at most 1%) | as above |
| Statements: figures under unused codes | 0.29%, met the ideal mark (0.5%) | as above |
| Statements, 30 large companies (v0.4.0): headline figures right | **86.33% (259 of 300), missed** (mark at least 96%); 0 wrong | [report](sets/benchmark-30-score.md), [`sets/benchmark-30.jsonl`](sets/benchmark-30.jsonl) |
| Scoring and reading rules | Unit tests | [`tests/`](tests) |

Financial statements are **measured, not passed**. For disclosures, the 95% intervals for
numbers found, numbers wrong when sure and the company field reach past their marks: the
result is close to the marks, not clear of them.

What can be reproduced from this repository:

- The sets list each file's source address, hash and labels, never the PDFs.
- For two earlier statement tests the whole truth is published:
  [`sets/truth-statements-i.jsonl`](sets/truth-statements-i.jsonl) and
  [`sets/truth-statements-j.jsonl`](sets/truth-statements-j.jsonl). Unpack it with
  `tools/fs_truth_bundle.py unpack` and score with `tools/score_fs.py`.
- The set of the last statement test is not published yet, so its scores cannot be
  reproduced from this repository.
- The person-corrected truth of the disclosure sets C to F is not published.
- The full set of answers and the scoring code of the 30-company benchmark are not published.

To run the tests:

```bash
pip install -r requirements.txt jsonschema
python -I -m unittest discover tests
```

## Limitations

- **Financial statements have not passed.** The failure on the last test set came from one
  page, a cash flow printed under a running header copied from the balance sheet. Separately, most
  of that set's wrong-but-sure cells were rows paired with the next line's code on three printings.
- **The 30-company benchmark was missed.** v0.4.0 got 259 of 300 headline figures right
  (86.33%, mark at least 96%), left 41 empty and gave none wrong; 40 of the empty ones were
  in four filings it refused as English. v0.4.1 reads those four, though one, scanned under
  90 pixels an inch, still gives none of its ten figures; the fix was written after the
  answers were known, so the score stands.
- **Fixes made after the last test are not a new result.** Both causes found there were
  fixed (a centred title now outranks a running header, and a column whose printed sums
  mostly fail is left empty), and were checked only on test sets already looked at.
- **Column headings can be missed or misread**, at either level. The caller tells the period
  from the headings, so they must be checked on the page. In the benchmark of v0.4.0, 61 of 78
  statements found had headings naming the right period. On the same 30 filings v0.5.0 gets 87
  of 89, which is not a benchmark score: its heading rules were written with these answers
  known. They have not been measured on new filings.
- **A number can be missed without a trace.** A line that is never detected is neither
  marked nor listed.
- **"Sure" covers numbers, not tone marks.** Tone marks were never checked by a person on
  a test set.
- **The company field is weak.** It only just passed, and a value found by rule alone is
  never trusted. A match with the listing stands provisionally on a scan and is untested on
  a text layer.
- **One disclosure profile.** Insider trades, personnel notices, annual reports,
  prospectuses, other tables and English pages were not measured.
- **Small test sets.** 20 to 40 pages for disclosures, 30 to 70 companies for statements.

## Questions

**How does it compare with other OCR engines?**
Tesseract, VietOCR, PaddleOCR, PaddleOCR-VL, SenOCR-Vi and Qwen2.5-VL 7B were measured on
the same sets; none reached 98% number recall on both disclosure sets
([METHOD.md](METHOD.md#results)).

**How does it decide that a number is sure?**
Two recognisers read each scanned line, and a number counts as sure only when both read it
the same way with high confidence. In statements, a printed sum can also settle a figure
they left unsure, and a dash can be told by its ink. [METHOD.md](METHOD.md) has the details.

**Where do the weights come from?**
The fine-tuned recogniser (PaddleOCR PP-OCRv6 medium) is kept in its own repository, so a
clone stays small. It was trained only on typed public filings made to look scanned, with
every test-set file and every test-set company left out.

**How fast is it?**
About 3.9 s per scanned disclosure page (median) on an 8 GB RTX 2060 SUPER. Time was
measured on one machine only, and not for statements.

## Contributing

The repository is published one way, and contributions are not taken yet. Issues are
closed for now, and no support or schedule is promised. See
[CONTRIBUTING.md](CONTRIBUTING.md).

## License

Copyright © Tern Labs.

- Code and weights: [Apache License 2.0](LICENSE).
- Label sets in `sets/`: [CC-BY-4.0](sets/LICENSE).
- The filings the sets point to belong to their publishers and are not covered.

The tool and its checks are open and stay open. Tern Labs may offer paid versions later,
such as a hosted service, more statement forms or support; what is released here keeps its
license.
