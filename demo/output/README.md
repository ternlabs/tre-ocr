# Example output

The pages and the company are invented. Every output file here is the tool's own, unedited.

## Disclosure

`sample-page.draft.json` is the draft `tools/read_pdf.py` wrote for the page in the README's
picture, which holds that page's image:

```bash
python -I tools/read_pdf.py sample-page.pdf --out cache/drafts
```

It is the draft a person reviews, not the output of `tools/read.py`. The PDF is not included.

Compared with what is printed on the page:

- All 29 numbers are right and on sure lines; none is `[?]`.
- "Cổ phần" came out once as "Cổ phân", on a sure line.
- "TỔNG GIÁM ĐỐC", beside the stamp, is missing.
- Six lines without a number are marked unsure, the company's name at the top among them.
- The company field is empty (no listing was used for this draft).

## Financial statement

> **Measured, not passed.** Check any figure you rely on against the page.

| File | What it is |
|---|---|
| `sample-statement-pages.svg` | The two pages read: a balance sheet and an income statement, drawn to look scanned |
| `meta.json` | What the reader was told about the filing |
| `sample-statement.json` | What `tools/read.py` wrote, renamed |
| `sample-statement.csv` | That JSON as CSV |

The listing used held only the invented company, since the reader refuses a symbol that is
not in the listing. To run it again, use a separate clone: the second command replaces
`cache/listing.json`.

```bash
mkdir -p cache
python -I -c 'import json; n = "Công ty Cổ phần Ví Dụ Tre Xanh"; json.dump({"symbols": {"VDTX": {"organName": n}}}, open("cache/listing.json", "w"))'
python -I demo/make_statement.py cache/statement.pdf demo/output/sample-statement-pages.svg
python -I tools/read.py cache/statement.pdf --meta demo/output/meta.json --out results
python -I tools/to_csv.py results/*.json
```

The reader names its output by the PDF's hash, which can differ with other versions of
Pillow or the fonts.

Compared with every figure the pages print:

- **Figures:** 66 of 66 right; none wrong, empty or missing. The codes and both statements'
  rows are all there.
- **Column headings are wrong.** None of the four printed headings ("Số cuối kỳ",
  "Số đầu năm", "Quý 3/2025", "Quý 3/2024") was read. In their place the first column has
  nothing on the balance sheet and the statement's title on the income statement, and the
  second column has the unit line. The output therefore does not say which period a column
  is.
- **One label and its note:** on the income statement's code 02, the note reference ran into
  the label as `VI.[?]`, and the note is empty (printed: VI.2).
- The statements' titles are given in lower case without tone marks.
