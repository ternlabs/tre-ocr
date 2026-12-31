# Method

This document explains how OCR engines were evaluated on scanned Vietnamese documents,
how the pass marks were set, and how the tool built on the results uses the candidate
that passed. It is written for anyone who wants to know not only what the tool does, but
what testing has and has not established. Code comments refer to this document by step
number and section name.

What this repository provides:

1. **A method** for measuring OCR engines on Vietnamese stock-exchange disclosures, with
   the sets, the scoring code and the results.
2. **A tool** that reads disclosures with the candidate that passed, and leaves a number
   empty when it is not sure of it.
3. **A method for financial statements**, along the same lines, whose candidate has not
   passed. From v0.4.0 the tool reads statements all the same, marked as measured and not
   passed.

Every pass mark below was fixed before its test ran, and each test set was scored once.
A set that has been looked at while choosing a change is never used to confirm that
change; a newly drawn set must be used instead.

How it is laid out: **What is measured** and **Steps** give the method; **Results** gives
the scores for disclosures; **The tool** describes what was built on them; **Financial
statements** gives the second profile's method and scores; **Limits** and **The sets**
close.

## What is measured

The goal is to measure how accurately OCR engines read **scanned Vietnamese documents**,
one **profile** (use case) at a time; to fix pass marks in advance, and say plainly when a
profile's tool has not met them, as with financial statements; and to have the tool
**abstain** when it is not sure.

The first profile, and the only one that has passed, is **stock-exchange disclosures**:
resolutions, notices, explanations and similar filings by companies listed on HOSE and
HNX. The second, **financial statements** (mostly tables), is measured but has not
passed; see [Financial statements](#financial-statements-profile-2).

### Concepts

- **Truth.** The reference a reading is scored against (ground truth): a text layer, a
  twin's figures, or what a person typed from the scan.
- **Engine, reader, reading.** An engine is an OCR system under evaluation; a reader is
  one engine with its settings and weights; a reading is the output of a run.
- **Candidate.** The exact readers, settings and rules fixed before a test. Nothing in it
  changes between fixing it and scoring it.
- **Page, not file.** A PDF can join a scanned part and a typed part, so every label is
  per page: text layer, stamp, paper, skip.
- **Scan or text layer.** After the signature box is removed, fewer than 200 extracted
  characters on a page means a scan.
- **The signature box.** A digitally signed PDF carries a box of text (signer, time,
  "DN:" line, tax code). Left in, it makes a scan count as text and adds numbers that
  are not in the document. It is removed before a page is classified or truth is taken.
- **The heading.** A Vietnamese official document opens with two columns: company and
  document number ("Số: …") on the left; national title, motto and "place, ngày … tháng
  … năm …" on the right. Engines read these short lines in different orders. Company,
  document number, place and date are scored as **fields**, each right or wrong whole.
- **VI/EN twins.** Many disclosures are filed in Vietnamese and in English. When one is
  a scan and the other has a text layer, the text layer supplies the truth for the
  scan's **numbers** without anyone typing it, never for its tone marks.
- **Scores, never blended into one:**
  - **number recall:** the share of numbers in the truth (digit strings of 3+ digits,
    separators removed) found in the output;
  - **base-letter error rate:** character error rate with all tone marks removed;
  - **mark accuracy:** of words with the right base letters, the share with the right
    marks too;
  - **heading fields:** the share exactly right, scored without marks for the company.

  Before scoring, all runs of whitespace become one space; lines are matched in any
  order, then scored inside each match. A wrong tone mark can change a Vietnamese word,
  but the intended word can often be inferred from context; a wrong digit gives a
  different figure, and nothing around it shows the error. The two errors cost
  differently, so they are never reported as one accuracy.
- **Abstain.** Each line is marked sure or unsure, and every number on an unsure line is
  left empty. Measured by **wrong when sure** (the share of numbers on sure lines that
  are wrong) and **coverage** (the share of numbers on sure lines).
- **Random sampling.** Companies are drawn with a fixed seed from every stock on HOSE and
  HNX, with a cap per company, and filings are sorted by kind. Sets are never taken from
  someone's own collection: what someone collected shows what they follow.

## Steps

0. **Survey.** Seed 1, 30 companies, 2,087 PDF files. Of the disclosures filed in both
   languages, most pairs are scans on both sides; the signature box makes many scan
   pages look like text until it is removed.
1. **Page labeller** (`tools/label_pages.py`). Per page: remove the signature box, then
   text layer or not, stamp, national title, paper, and skip (member lists,
   signature-box-only pages, blank pages). Skipped pages keep their reason but are never
   scored.
2. **Sort filings by kind** (`tools/sort_kinds.py`). The title, lower-cased and without
   accents, is matched against phrases per kind; the earliest phrase wins, and when two
   phrases start at the same place, the longer one wins.
3. **Set A, numbers** (`tools/grow_set_a.py`). 100 scan pages with a text-layer English
   twin, at most 5 per company. Insider trades and personnel notices are left out.
4. **Number truth for A** (`tools/number_truth.py`, `tools/align_pages.py`). Digit
   strings from the English page, matched to the Vietnamese page they belong to. Spans
   were found with EasyOCR's help, so an engine close to EasyOCR may share its blind
   spots at page edges.
5. **Set B, tone marks** (`tools/grow_set_b.py`, `tools/truth_b.py`). 101 typed
   Vietnamese pages from 50 companies, rendered to images; the text layer is exact truth.
   A text layer that fails a syllable check (`tools/syllables.py`) is treated as broken
   and not used. B's images are cleaner than real scans.
6. **Set C, real scans checked by a person** (`tools/grow_set_c.py`, `tools/draft_c.py`,
   `tools/correct_c.py`). 30 scan pages drawn, 20 kept, at least 10 companies; drafted,
   then corrected by a person against the scan.
7. **Scoring** (`tools/score.py`). The four scores above, each on its own.
8. **Engines** (`tools/pages.py`, `tools/run_engine.py`). Tesseract (vie), VietOCR,
   PaddleOCR PP-OCRv6, PaddleOCR-VL 1.6, SenOCR-Vi and Qwen2.5-VL 7B, versions and
   settings recorded with each run.
9. **Decide.** Pass marks, fixed before step 8 ran: number recall at least 98% on A and
   C; wrong when sure at most 1% with coverage at least 85%; the company field right on
   at least 90% of pages. Heading number, date and place are reported, with no mark.

## Results

### Engines on sets A, C and B (step 8)

Number recall, % on A / C / B:

| Engine | A | C | B |
|---|---|---|---|
| Qwen2.5-VL 7B | 97.7 | 98.6 | 75.1 |
| PaddleOCR | 98.5 | 95.4 | 98.3 |
| VietOCR | 98.1 | 95.0 | 92.5 |
| PaddleOCR-VL 1.6 | 98.8 | 91.1 | 74.8 |
| SenOCR-Vi | 98.3 | 91.5 | 74.6 |
| Tesseract | 88.6 | 89.7 | 94.0 |

No engine reaches 98% on both A and C. The page-reading models share two failures: one
dense page of B makes each repeat until its output limit (without it they reach 98.6 to
98.8 on B), and their pipeline merges two table cells' figures into one token. Both are
scored as they came out.

### Fine-tuning

PaddleOCR's recogniser lacks many Vietnamese letters, so it was fine-tuned on typed pages
made to look scanned (`tools/train_lines.py`, `tools/train_rec.sh`). Any file in a set,
and any page naming a set's company, was left out of training. The fine-tuned reader
recognised tone marks more accurately but lost handwritten digits that the stock reader
got right. So the candidate is **two readers on one set of boxes**
(`tools/two_readers.py`): the fine-tuned and stock recognisers. When their digits differ,
the stock reader's line is used. A line is marked sure only when both readers produce
the same numbers and each reports a confidence of at least 0.95.

### The decision (step 9)

On C and a new draw D (seed 43, 20 kept pages, none seen in training), the candidate
**did not pass**: recall on C 97.9% (275 of 281), and wrong when sure on D 1.8% (5 of
284). D's five turned out to be numbers missing from its truth. With them added, D
passes, but the corrected truth was made after seeing the output, so the failed result
stands. Set E (seed 44) confirmed a heading rule change: company field 16 of 17, against
12 of 17 before.

A final test was fixed before it was drawn: **set F**, seed 45, 40 kept pages, at most 2
per company. The first reading of each page was made by a commercial vision-language
model (Claude), not one of the engines under test. Numbers where it and either engine
differed were typed by a person from the scan without seeing either value; 100 agreed
numbers and every company field were checked against the scan. The candidate was run
once.

| Mark | Needed | On F | 95% interval |
|---|---|---|---|
| Number recall | at least 98% | **98.7%** (607 of 615) | 97.5 to 99.3 |
| Wrong when sure | at most 1% | **0.19%** (1 of 535) | 0.0 to 1.1 |
| Coverage | at least 85% | **87.4%** | |
| Company field | at least 90% | **91.7%** (22 of 24) | 74.2 to 97.7 |

**Passed**, under the rule fixed in advance: each measured value meets its mark. That is
not 95% confidence that the true rates do: the intervals for number recall, wrong when
sure and the company field all reach past their marks. F shows the candidate is close
to the marks, not clear of them.

The one number wrong when sure is the date in a digital signature box; the truth
excludes the signature box by design (see Concepts). None of the 100 agreed numbers
checked was wrong. That bounds misreads shared by both readings below 3% of agreed
numbers (95% bound); it does not show there are none.

Reported with no pass mark: short numbers wrong when sure 2 of 761; whole dates 110 of
120; heading number 16 of 25, date 21 of 25, place 24 of 25; marks 98.8% of all words
and 98.3% of marked words. **Tone marks were scored against a reading that no person
checked**, so the marks figures are reported, never used as a pass.

## The tool

`tools/read_pdf.py` reads one disclosure PDF into a draft, using exactly the candidate
that passed on F, and nothing else. It is checked against F's scored run, byte for byte,
before use. The tuned recogniser's weights are published in their own repository,
fetched and checked by `tools/get_weights.sh`; `read_pdf.py` refuses any other weights.

- **Pages** are labelled as at step 1. Text-layer pages are taken as they are, unless
  the syllable check of step 5 finds the layer broken, the layer came from OCR, or the
  layer is Vietnamese that lost its tone marks: those are read as scans. A skipped page
  keeps its reason and no text.
- **Scan pages** are rendered at 300 dpi with the signature box painted white and read by
  the two readers. About 3.9 s per page (median) on an 8 GB RTX 2060 SUPER.
- **Unsure lines** keep their words, and every number on them is left empty (`[?]`).
- **English pages** (30+ words, under 40% of syllables marked) are read but flagged as
  unmeasured.
- **A layer that lost its marks** ("BANG CAN DOI KE TOAN") is not English, and its digits
  are no better than its letters. It is told by its words: at least 25% have the shape of
  a Vietnamese syllable without marks, and at least five times as many as are English
  function words ("the", "of"). Where one page of a file shows it, the file's pages of few
  words that read so are read from the picture too. A page that tells neither language
  (figures alone) goes with them only when the file has no page of 30 words or more with its
  marks; beside such a sound layer it is kept, since nothing shows its digits to be bad. The
  two limits were set on text layers of cached filings, and are not a scored test.
  Set G was scored before this rule existed. Main and this rule were then compared on the
  files of F and G whose page source it changes: 6 of G (16 pages) and 1 of F (29 pages).
  No company value changed. Two document numbers lost a wrong character, and four places
  and four dates were found. One right document number and a few single figures went from
  read to empty, and one page now reads as unsure throughout. The new figures were checked
  against the picture on a sample of pages only. G was not scored again.
- **Heading fields** (`tools/fields.py`) are filled only from sure lines, and only when
  the rule finds one value. The company field only just passed on F, then was wrong 2
  of 5 times in a spot check of other files, so a field found by the rule alone is never
  trusted.
- **A person** can fill what is empty, and confirm the fields, on a local review page
  (`tools/review.py`).

### The company check (set G)

`tools/listing.py` compares a heading's company with the official listing's names for
the filing's symbol. Set G (seed 46, 330 files from 165 companies, 80 of them with a
match) tested whether, when a company **read by OCR matches the listing**, the page
really prints that name. A person compared each image with the matched name, one item
per company: 60 test units, with 10 decoys mixed in, each changed by one letter. Item ids
gave no hint; "cannot tell" counted as wrong. The mark: at most 1 of 60 wrong; the check
is void if decoys are judged the same.

The first round was void (9 of 10 decoys passed). A second round with new decoys passed:
no decoy passed, and 1 of 60 test units was marked wrong (one-sided 95% bound 7.7%). That
one differs only by a missing space, which the match ignores.

The evidence is weaker than the count: the decoys in the second round were the only
items the person had not seen before, and several gave themselves away without being
read: their change made a syllable that does not exist in Vietnamese. One person
answered every round. So a listing match on an OCR page stands **provisionally**.
Further validation is required: new test units, decoys made only of real syllables and
shown as often as the test units, and a second person. A match on a text layer was not
tested.

### The read entry point

`tools/read.py` is the tool for a caller with no person to review. Its output format is
defined by `schemas/read.schema.json`.

- **Refused before reading** when the title's kind was never measured (insider trades,
  personnel, annual reports, prospectuses, unsorted titles), or when there is no title:
  the output says `measured: false` and why, with no text. Financial statements have
  their own output and refusals (see The statements output).
- **Each heading field says how it was obtained.** The company is given only when it
  matches the listing (provisional on OCR pages, untested on a text layer). The number
  and place are "rule, unchecked". A date after the publication day "disagrees with
  meta" and is left empty; that check was never measured. An empty value is final.
- **Nothing is kept or fetched:** images go to a temporary folder; the caller's meta and
  paths are never written or logged; no network, once PaddleOCR has downloaded its stock models.
- **The company follows the symbol passed in.** The listing match uses only the meta's
  symbol, so one PDF filed under two companies reads with a different company field
  under each symbol (or none, where the page does not print that company's listed name).
- **A text layer that holds only a signature box** is read as a scan, like a page with no
  layer: the box is a signing system's stamp, not the page's text.

## Financial statements (profile 2)

**Not passed.** Six fresh sets (I to N) were each scored once, and the candidate failed
each. On K, L and M it met the marks for wrong when sure, coverage and statements
found; each missed on figures filed under the wrong statement, on one to three pages each, and K
and M also on recall. N (70 companies) met coverage and statements found, and missed
on recall (97.88% against 98%), wrong when sure (0.72% against 0.5%) and figures under
the wrong statement (one page). Most of N's misses come from six statements that number
their lines otherwise than the standard form: the reader takes the printed code, while
the truth keys each line by the form's code for its name. O (70 companies) failed on
figures under the wrong statement alone (see Set O and the release).

**Released as not passed, from v0.4.** No set P is drawn: each of the seven sets failed
on a cause no earlier set held, most often one page in a layout not seen before. O's causes are fixed and the fixes checked on the
spent sets only. What use finds is fixed the same way. The marks stay, and a later
fresh set may still be drawn.

### What is measured

A statement's figures are read as **cells**: a figure at a statement (balance sheet B01,
income statement B02, cash flow statement B03), a row code and a column. The scored
column is the base period's.

- **Truth without typing every figure.** A period's figures are printed again as the
  comparative column of a later filing: the year-end balance sheet in later quarters, a
  period's income and cash flows a year on. That gives two readings of the same figures
  from different scans, which makes it less likely that both share an error; this was
  not measured. Each statement is paired with the later filing that repeats it. A cell
  both readings agree on is truth; every disagreement, and a random 100 agreed cells,
  are typed blind by a person from the scan.
- **A statement that could not be matched** across the pair is typed too: the person
  says on which pages it is printed and which columns hold the base period, without
  seeing the reading. So a statement the candidate misses counts against it.
- **No published score rests on a sum as truth,** or "wrong when sure" would be near zero
  by construction. For set O a rule was tried that let a printed sum settle a cell the two
  filings disagree on (`tools/fs_settle.py`), with 100 of those cells typed blind as an
  audit. The audit found 2 settled wrongly, more than the 1 allowed, so a person typed
  every such cell.
- **What a sum may do in a reading.** A
  column where at least three sums fail, and at least twice as many fail as hold, is left
  empty; one or two failing sums change nothing, since filers misprint a total now and
  then. A sum never supplies a figure: where a sum
  leaves exactly one cell open, that cell is read again on its own, and a figure a
  reader reads there is kept as sure only if the sum holds with it. So a sum can choose
  among the readers' figures, but never makes one up.

Scores, never blended:

| Score | Mark |
|---|---|
| Cell recall: right value, sign and place | at least 98% |
| Wrong when sure, of sure cells | at most 0.5% |
| Coverage, cells answered sure | at least 85% |
| Statements found | at least 95% |
| Figures under the wrong statement (from set K) | at most 0.5% |
| Figures under codes their statement does not use (from set K) | at most 0.5% |

0.5% is half the disclosures' mark: a wrong figure in a statement feeds calculations.
Cells on one page are not independent, so intervals are also given by resampling
statements.

### Sets H to M

Drawn by `tools/grow_set_h.py` at random from the whole listing, one statement per
company, non-financial forms, fiscal 2025 paired with 2026: 30 companies each for H to
J, 70 for K and L, 35 for M. Each set skips the companies drawn for earlier sets.

- **H** (seed 47) is the development set: looked at, tuned on.
- **I** (seed 48) tested the candidate fixed before its draw. Scored once, 2026-11-13:

  | | On I | Mark |
  |---|---|---|
  | Cell recall | 3245 of 3660 = 88.66% | **misses** |
  | Coverage | 88.77% | meets |
  | Wrong when sure | 4 of 3249 = 0.12% | meets |
  | Statements found | 85 of 100 | **misses** |

  The statements it found were read accurately (recall 2581 of 2592 on those matched
  across the pair); the loss came from statements it did not find. Of the 15 missed or
  only partly found, 7 were income statements whose title the rule did not cover.
- **J** (seed 49) tested the candidate fixed after I. Scored once, 2026-11-16:

  | | On J | Mark | 95% interval |
  |---|---|---|---|
  | Cell recall | 2784 of 3063 = 90.89% | **misses** | 89.82 to 91.86 |
  | Coverage | 91.54% | meets | |
  | Wrong when sure | 20 of 2804 = 0.71% | **misses** | 0.46 to 1.10 |
  | Statements found | 90 of 98 | **misses** | 84.71 to 95.81 |

  4 of the 20 wrong answers differ in sign only; none is a figure given where the page
  prints none. 9 came from one page where the reading filed one statement under another
  that shares its codes.
- **K** (seed 50) tested the candidate fixed after J, the first with the two marks on
  where figures are filed. Scored once, 2026-11-27:

  | | On K | Mark | 95% interval |
  |---|---|---|---|
  | Cell recall | 96.68% | **misses** | 96.28 to 97.04; by statement 94.53 to 98.41 |
  | Coverage | 96.83% | meets | |
  | Wrong when sure | 15 of 8397 = 0.18% | meets | 0.11 to 0.29 |
  | Statements found | 226 of 232 = 97.41% | meets | 94.47 to 98.81 |
  | Under the wrong statement | 32 of 2670 = 1.20%, one page | **misses** | 0 to 4.06 |
  | Under unused codes | 0.08% | meets | |

  Most of the loss came from three printings wrongly judged too coarse to read (161
  cells); the rest from dashes printed faint, a misprinted form and a title band on a
  page turned sideways.
- **L** (seed 51) tested the candidate fixed after K. Scored once, 2026-12-02:

  | | On L | Mark | 95% interval |
  |---|---|---|---|
  | Cell recall | 8239 of 8297 = 99.30% | meets | 99.10 to 99.46 |
  | Coverage | 99.42% | meets | |
  | Wrong when sure | 12 of 8251 = 0.15% | meets | 0.08 to 0.25 |
  | Statements found | 230 of 231 = 99.57% | meets | 97.59 to 99.92 |
  | Under the wrong statement | 58 of 1560 = 3.72% | **misses** | 0 to 12.58 |
  | Under unused codes | 0.28% | meets | |

  It failed on one page: an income statement printed under the notes' heading, filed
  under the balance sheet. Since then, a page whose heading and codes disagree is left
  out and warned of.
- **M** (seed 52) tested the candidate fixed after L. Scored once, 2026-12-07:

  | | On M | Mark | 95% interval |
  |---|---|---|---|
  | Cell recall | 3813 of 3931 = 97.00% | **misses** | 96.42 to 97.49 |
  | Coverage | 97.15% | meets | |
  | Wrong when sure | 9 of 3822 = 0.24% | meets | 0.12 to 0.45 |
  | Statements found | 110 of 112 = 98.21% | meets | 93.72 to 99.51 |
  | Under the wrong statement | 71 of 581 = 12.22%, 3 pages in 2 filings | **misses** | 0 to 30.97 |
  | Under unused codes | 0 of 16107 | meets | |

  Two cash-flow titles were missed (one worded without a word the rule required, one
  printed just below the band searched), so their pages joined the statement before;
  poor scans were left unsure.

  Changed since, to be judged on a fresh set N: a title is searched down to the table's
  start; dashes printed faint are found; the gray edge of a ruled line is not counted as
  ink; a code printed twice on a page with differing values is left unsure; an untitled
  page whose codes start again is left out and warned of.

**Faults found later, in the truth and the scorer, not the candidate.** The scorer looked
matched cells up in the reading the truth was built on, not the one being scored (fixed;
I's score was unchanged, and J's record was not affected). In one cell typed by the
person, the figure came from the column next to the one asked for.
58 of J's truth cells were filed under the statement the old reading named, not the one
the page's printed form label names; they were re-filed under the label, which a person
confirmed on each page, and the truth tool now asks a person whenever a page's own print
names another statement.

**Rescored with the current candidate, information only.** These sets have been looked
at and the candidate was changed after each, so this is not a pass, and the records above
stand:

| | H | I | J | K | L | M |
|---|---|---|---|---|---|---|
| Cell recall | 99.83% | 99.78% | 98.60% | 98.86% | 99.31% | 99.06% |
| Wrong when sure, cells | 4 | 4 of 3643 | 4 of 3024 | 7 of 8578 | 6 of 8246 | 5 of 3899 |
| Statements found | not rescored | 99 of 100 | 97 of 98 | 227 of 232 | 230 of 231 | 112 of 112 |
| Under the wrong statement | | 0 | 0 | 0 | 0 | 0 |

K's three printings wrongly judged coarse were read again from the start for this; the
other files' readings were given the current looks.

Set N was drawn only after its candidate and its marks were fixed, and failed (see
above). Set O was drawn the same way (see Set O and the release).

### Set O and the release

O was drawn after its candidate and both tiers of marks were fixed: the **ideal** marks
are those of the table above; the **minimum** is recall 96%, coverage 80%, statements
found 93%, and at most 1% for the other three. Scored once:

| Score | Measured | Interval (cells; statements) | Tier |
|---|---|---|---|
| Cell recall | 97.44%, 7,864 of 8,071 | 97.07–97.76; 95.48–99.00 | minimum |
| Coverage | 97.98% | 97.65–98.27; 96.04–99.47 | ideal |
| Wrong when sure | 0.62%, 49 of 7,913 | 0.47–0.82; 0.18–1.26 | minimum |
| Statements found | 96.79%, 211 of 218 | 93.52–98.44 | ideal |
| Figures under the wrong statement | 2.11%, 51 of 2,420, on 1 page | 0.00–7.25 | **fails** |
| Figures under codes their statement does not use | 0.29%, on 4 pages | 0.00–0.74 | ideal |

The failing page is a cash flow under a running header copied from the balance sheet's
pages; the reader took the header's name. 35 of the 49 wrong when sure are rows paired
with the next line's code on three printings.

**Two fixes, checked on the spent sets I to O** (H cannot be scored): a centred title
beats one printed to a side, and a column whose printed sums mostly fail (three or
more, and twice as many as hold, on every form) is left empty. I to N are unchanged.
O after them, which is O after looking at O and not its result: recall 97.63%,
coverage 97.87%, wrong when sure 0.28% (22), statements found 213 of 218, under the
wrong statement 0.00%, unused codes 0.14%.

### The statements output

`tools/read.py` reads a filing whose title is a financial statement as the sets were
read, and writes `schemas/fs-read.schema.json`: per statement (B01, B02, B03) its
title, printed form and unit as read, its pages, each page's column headings, and its
rows, each with its code, label, note and one value per column.

- **A value is a whole number with its sign, or null with why** ("unsure", "no figure
  found", "looked at, no ink", "its column's printed sums mostly fail"). Null is final.
- **As printed, never corrected.** Filings disagree with themselves: a quarter's
  columns headed with the last quarter, a total its own lines do not make, a profit
  printed as a loss in one filing of a pair. The output gives the page; a caller that
  checks sums or compares filings finds the filer's slips and the reader's alike.
- **Refused** without a symbol found in the cached listing, for banks, securities
  firms, insurers, fund managers and finance companies (their forms differ), and for
  capital-adequacy reports. The listed name tells such a firm; three insurers (BVH, PVI,
  BMI) and a fund manager (DCV) that the name rule does not find are a fixed list in
  `tools/read.py`, apart from the rule that drew the sets. A file that reads mostly as
  English is given as not measured. The check starts when most pages have few tone marks,
  and then goes by words: English is found by function words that no Vietnamese syllable
  resembles ("of", "and"). Where no page has them the file is read, however poorly its
  marks read; a page that shows neither language counts for neither.
- **An English copy bound in** is set aside, and the notes name its pages, when most pages
  of the file have few tone marks, as above, and the copy is one stretch of at least three English pages, four in five of them with almost no Vietnamese
  marks (under 10% of syllables), so notes that give each line in both languages are not
  taken for one. The rest is then read only if all three statements are found in it.
- **The statements found must be shown to be Vietnamese** in such a file: no page of them
  has English on it, and at least half of their pages read as Vietnamese; the others may be
  unsure (few words, a poor reading). Otherwise the file is refused. This check does not run
  in a file where most pages have their marks, so there a statement in English can be read.
  These language rules were made after set O, their limits set on drafts already seen, and
  they were not scored on a fresh set.
- **Too coarse to read:** when the pages of the statements found, or any page when none is
  found, come from an image under 90 pixels an inch, the notes name the pages and say
  that almost every figure there is left empty for that reason.
- **The columns are not named.** Which column is the period the filing reports is left
  to the caller, from the headings; only the base period's column was scored.
- **A column's heading has two levels:** its own lines (`headings`) and the text of a merged
  cell over it and its neighbours (`merged_headings`, "Quý 2" over "Năm nay" and "Năm
  trước"). Either may be empty; several merged levels are joined, top first. They are the
  lines printed over the figures above the first row. Left out: the circular, the statement's
  title and period line, the form number, the company and address lines, a lone figure and a
  column number.
- **Only text inside the table is taken.** Where the drawn lines of the page show the table's
  top (`tools/fs_lines.py` reads them from the page image), a line above it is no heading.
  The top is where the vertical rules beside and between the figure columns end highest, taken
  only where a horizontal line lies there and another of those rules ends with it; a box round
  the page or a frame beside the table is not the top. The page's tilt is followed. A top with
  no line below it over the columns, and headings of two columns side by side just above it, is
  the line under the headings and is not used. A page image that cannot be read is as no
  image.
  Where there is no top, a line wholly above the page's one unit line ("Đơn vị tính: ...") is
  outside, as is a bare unit beside it. A unit line with its label heads nothing wherever it
  is printed; a bare "VND" or "đồng" inside the table stays. With neither a drawn top nor a unit
  line, lines stacked with no clear space under a line naming the report ("Báo cáo tài chính
  ...") are the page's header, when a heading is printed under them.
  A rule is followed up past a row with no borders of its own (a section's name, the columns'
  numbers) where another piece of it stands above between two lines.
  Where the rules found among the first figure rows show no top, the upright pieces standing
  in the heading rows just over them are looked for at a lighter grey, and followed up in the
  same way: some tables print the rules over their figures too pale to be seen. A piece must
  be longer than a letter's stroke, end close over the figures and not have ink on both sides
  of it, as a shade's dots do. On the 862 filings this finds the top on 22 more pages; each
  was checked on the picture.
- **Which columns a line heads** is told by the drawn cell around it, where that cell's sides
  are shown: it may cover any number of columns. Two lines well apart or side by side in one
  row of a cell, or a line wholly within an outer column's figures, are one column's own
  heading, not one merged cell. Else a line is one column's when it ends at
  the figures' right edge or reaches past it, or is centred on them and not much wider.
- **A merged heading without a drawn cell** is told by place, not by its words, and covers two
  columns. Both must have a line of their own below it, over their figures. Its middle is
  halfway between those two lines or between the two columns' figures, or close to that.
  Nothing stands beside it over either column. It is close above, not much wider than the two
  columns, and does not cross another pair's line. A line that repeats its first word is taken
  as two headings read as one. A column's own line above its merged heading is left out.
- **A shared year or date is not given to an earlier period's column**, unless the drawn
  lines show the heading to be inside the table. Where one of the two
  columns says "trước", "cùng kỳ", "so sánh" or "last" ("trước kiểm toán" names no period),
  or else "đầu năm", "đầu kỳ" or "đầu quý" (not "từ đầu năm" or "lũy kế đầu năm"), or has
  the earlier date of the two, also written as "31.12.25" or "Q1/26", a shared line with a
  year or date, read or not, is left to the other one, with the lines it wraps over. The
  earlier column may then say only "Năm trước". This loses a correct "Quý 1" printed with
  its year. A title with an unread year, over two columns that have their own dates, is
  given to neither.
- **A page's running header does not head a column it may not be true of** (where no drawn
  top is found; else it is above the table). It is a line
  with a year or date that stands over every line of the other columns, unit lines aside,
  with clear space under it. It is taken off the last column, and off a column whose other
  lines say it is an earlier period, in words or by naming an earlier year. Where no other
  column has a line, it is taken off the last column only if it is that column's one line
  and nothing is printed close below it. A last column's own year or date, printed higher
  than the other columns' headings and clear of the lines below it, is lost the same way.
- **Two columns of a page with the same heading at both levels are both left empty**, as
  neither can be told from the other. Unit words are not compared. This also empties some headings that are
  printed twice and correct.
- **A year alone beside a merged heading is left empty.** Where a column of a page has a
  merged heading, another with none whose own text is only a year ("Năm 2026") lost its
  "Quý" or "Lũy kế" and would read as a full year. No such column is left on the 862 filings.
  "Năm nay", "Năm trước", "Kỳ này" and the like name no length of time and stay: 36 columns
  on 25 pages of 22 filings have one of these with no merged heading beside a column that has
  one. An empty `merged_headings` there does not say that no period is printed over the
  column: "Năm nay" alone must not be read as a full year's figure.
- **A heading that cannot be trusted is empty.** An unsure line whose words are not all
  heading words empties that level of its column (of every column it heads), except a misread
  unit line, which is only left out. A misread merged heading leaves the own heading, which may
  then not say which period it is ("Năm nay" without its quarter). A mark with no letter or digit, at most 1.6 times as wide as
  high, is a column number misread and is left out, unless the line above it waits for one
  (a lone "Quý" or "Năm", or "Quý II năm"). A wider mark stays, as it may be a year. A
  heading that starts with "này", the end of a line that wrapped, is empty.
  A masked year is taken, level by level, from another page of the statement that reads the
  same heading surely, else the heading is empty, but for the case below. Readable but misread headings are lost this way, and some title and page-header
  lines still get through (below): a caller should not take a heading's date on trust.
- **A quarter whose number was not read is shown as such.** A merged heading that is only
  "Quý [?]", alone or with its year, read ("Quý [?]/2026", "Quý [?] năm 2026") or not, is
  kept. `[?]` says that a number was printed there and not read. It is never a guess, and it
  fills no other heading. The word itself must be read as "Quý"; any other unsure text is
  treated as above. It must stand inside the table:
  below a drawn top, or else level with a surely read merged heading over other columns, so
  that a page's header or title standing alone does not become one. One left out for that
  takes with it a year standing alone under it, which would read as a full year. The columns' own
  headings under it stay, a year alone too. Every "Quý [?]" counts as the same heading when
  columns are compared, whatever its year, so two groups under it with the same own headings
  are left empty. In a column's own heading it is not kept.
- **"Quý 1V" is given as "Quý IV"**, the one place where a heading is not given as printed:
  a digit 1 typed for the letter I, which can mean no other quarter. On the 862 filings it is
  on one page of one filing.
- **"Quý /" is given as "Quý I"**, at both levels: both readers can take the letter I for a
  slash. Only where a space stands before the slash and nothing else can be meant: "Quý /" is
  the whole heading, or starts it with a year after it ("Quý / năm 2026", "Quý / năm nay"), or
  stands before "- Năm" ("Quý / - Năm nay"). Before a digit ("Quý /2026") it stays as read, as
  the number itself may be missing there, and so does a slash that can be an "or" ("Số cuối
  quý / năm"). On the 862 filings this is 44 columns on 21 pages of 12 filings; "Quý I" is
  printed over each. `merged_how` says "read" for both rules.
- **The number is looked for again** (`--look`). A line that is a quarter with its number not
  read, standing where a merged heading stands, is cropped, enlarged and read by both readers.
  It stands only if both give the same quarter 1 to 4, arabic in both or roman in both, and
  the same year and separator or neither; a year the line shows must be read by both.
- **Else it may be worked out from the rest of the filing.** First from another page of the
  statement, with as many value columns, whose merged heading over the same columns was read
  surely and differs only in the number, no other page saying otherwise, and no title or page
  header of the report naming another quarter or period end. Else from the report itself, the
  run of pages that hold primary statements one after another: the quarter named in the titles
  and page headers above the figures (with its year, or among a report title's words), and
  the last day of a period given there (31/03, 30/06, 30/09, 31/12). Both must be there,
  surely read, and agree on one quarter; one clue repeated on many pages is one clue. Not when
  the financial year is not the calendar year, a column of the statement names another quarter
  or "quý trước", a page has more than two columns under unread quarters, or the columns'
  latest year is not one the titles give. A year is never worked out this way. A file's name
  is not read. A quarter worked out passes the same test of its place as any other, so it does
  not let a page's header in.
- **`merged_how` says how each merged heading was got:** "read" (read where it stands, at
  first or on the second reading), "filing" (worked out as above: not a reading of that spot),
  "unread" (it has "[?]") or "" (none). "read" also covers a merged heading kept although
  unsure because all its words are heading words (a roman quarter, "Lũy kế" and the like).
  On the 862 filings the second reading took 25 lines in 23 filings and all 25 stood; each of
  the 44 columns that showed "Quý [?]" got the number printed there, and none shows it now.
  With the number of each of 226 surely read quarter lines hidden, working it out from the
  filing gave none wrong; on these filings no quarter in the output comes from that step.
- **What still gets through:** a group line that was not read at all leaves the columns
  with their own lines only. A group line printed well off the middle of its two columns is
  not taken as theirs, and can stay with one of them. Two columns' headings read as one
  line can give one column both, or the other's, and a merged heading's words can land in
  the column's own level. A title's period line over a column's figures is that column's.
  A merged heading read twice is given twice.
  A table's drawn top is not found where no vertical rules are drawn between the columns, or
  where they are not seen: pale also in the heading rows, under a printed shade, or in a
  heading cell so dark that it reads as ink. It can also be missed where the borders can be
  seen on the picture, on a shaded page or one scanned at a very large size. Such a page is read by the text rules alone, where a page header, an
  address or a title line can stay in a column's own heading. There, a unit line with its label
  printed in the label column and lower than the headings takes them as outside; no such case
  was found on sets H to O. A unit word printed alone above the table, with no label, can stay
  at the start of a heading. A line left over from a table above can join a column's own
  heading on a notes page. "Lũy kế" or another word printed just above the table's top
  border is outside the table and lost.
  Two columns with no word or date that tells which is earlier share a dated
  line. A signature or a name close above two columns can be taken as their group. A date
  printed wrongly by the filer is passed on as printed.
- **Pages left out** because their heading and codes disagree, or because an untitled
  page's codes start again, are listed, not read. An untitled page that cannot be told to
  be any statement is left out without being listed.

### Benchmark: v0.4.0 on 30 large companies

The released v0.4.0 read the audited 2025 consolidated statements of 30 large
non-financial companies on the Ho Chi Minh exchange, for ten headline figures each. Rules
and marks were fixed before any filing was read, and the score was computed once.

**Figures right: 86.33%, 259 of 300, mark at least 96%: MISSED.** 41 empty, 0 wrong. 40 of
the 41 are four filings (GVR, HVN, SAB, NVL) refused as English; the other is FPT's.
Statements found: 78 of 90. Column headings naming the right period: 61 of 78. The full
report, with how the companies were chosen and how the answers were made, is
[`sets/benchmark-30-score.md`](sets/benchmark-30-score.md); the filings are listed in
[`sets/benchmark-30.jsonl`](sets/benchmark-30.jsonl).

**v0.4.1 on the same filings is not a benchmark score:** the English fix was written after
these answers were known. It gives 287 of 300 figures right (95.67%), still under the mark,
with 13 empty and 0 wrong; statements found 89 of 90; headings naming the right period 67
of 89. All four refused filings are read: HVN and NVL give 10 of 10 figures, SAB 8 and GVR
none, since its pages are scanned under 90 pixels an inch and the output's notes say so.
Of the other 26 filings, the output of one (REE) changed, with the same ten figures. Column
headings were still weak in v0.4.1.

With v0.5.0's headings, 87 of the 89 statements found name the right period, by the
benchmark's own rule applied to the merged and own heading together; the other two, both
VHM's, are left empty. This is not a benchmark score either: the heading rules were written
with these answers known, and new filings have not been measured.

## Limits

- One profile has passed: scanned Vietnamese disclosures. Financial statements are
  measured but have not passed; they are released on O's scores and their fixes, as
  above. Other tables and English pages are not measured.
- The sets are small: 20 to 40 kept pages for disclosures, 30 to 70 companies for
  statements. The intervals above are wide, widest for figures under the wrong
  statement, where one page moves the score.
- A number can be missed without leaving anything the system can flag: a line the
  detector never boxes leaves no trace.
- Tone marks were never checked by a person on a test set.
- Processing time was measured on one machine.

## The sets

`sets/disclosures-*.jsonl` and `sets/statements-*.jsonl` hold each file's source URL,
SHA-256 and labels, never the PDFs: the filings are public, but the hosts' copies are not
ours to redistribute.

**Truth.** For the statement tests I and J, `sets/truth-statements-*.jsonl` holds the
whole truth the scores were made from: the cells and their figures, the person's typed
figures and page answers, and each matched cell's column place, so anyone with the PDFs,
the code and the weights can score a reading against it
(`tools/fs_truth_bundle.py unpack`, then `tools/score_fs.py`). H's truth, in an older
form made before the where round, is not published. K's, L's and M's truth bundles are
not published yet; their set files are. N's and O's set files and truth are not published
yet. The disclosures' person-corrected truth (C to F) is the documents'
text typed out, which comes too close to redistributing them, so it is not published;
A's and B's truth can be rebuilt from the PDFs by the steps above.

| Set | Seed | Pages | Scores |
|---|---|---|---|
| A | 7 | 100 | numbers, from English twins |
| B | 10 | 101 | tone marks, from text layers |
| C | 13 | 20 kept of 30 | everything, person-corrected |
| D | 43 | 20 kept of 30 | the step 9 test, again |
| E | 44 | 20 kept of 30 | a heading rule change |
| F | 45 | 40 kept of 60 | the final test |
| G | 46 | 330 files | the company check |
| H | 47 | 60 files | statements, development |
| I | 48 | 60 files | statements, test (failed) |
| J | 49 | 60 files | statements, test (failed) |
| K | 50 | 140 files | statements, test (failed) |
| L | 51 | 140 files | statements, test (failed) |
| M | 52 | 70 files | statements, test (failed) |

**A set is published after it is scored, never before.** A draw that is still a test
stays private, so that nothing can be tuned to it, ours or anyone's; its seed and size are
fixed before it is drawn, and published with it.
