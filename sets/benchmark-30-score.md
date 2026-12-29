# Benchmark: v0.4.0 on 30 companies

**Figures right: 86.33%, 259 of 300, against a mark of at least 96%: MISSED.** 41 figures
were left empty and none was wrong. 40 of the 41 are four filings (GVR, HVN, SAB, NVL)
that v0.4.0 refused as English; the other is FPT's.

This is the score of the released tool, v0.4.0, with its published weights. It is not a
score of any later version. The rules and marks were fixed before any filing was read, by
the tool or by a person, and the score was computed once.

## What was measured

- **Filings:** the audited consolidated statements for fiscal 2025, in Vietnamese, one per
  company. [`benchmark-30.jsonl`](benchmark-30.jsonl) lists each with its address and
  SHA-256.
- **Fields of that list:** `set` is the earlier statement test set that drew the company, and
  `full_year_2025` whether that set drew its 2025 annual filing; neither describes the
  filing listed. `in_earlier_set` says whether this very file was in an earlier set.
  `says_audited` is only whether the filing's title or file name says it is audited.
- **Companies:** the 30 largest non-financial companies on the Ho Chi Minh exchange by
  market value, from one [public ranking](https://stockanalysis.com/list/ho-chi-minh-stock-exchange/)
  read on one day. Banks, securities firms, insurers and finance companies were passed
  over; BVH, an insurer that v0.4.0's name rule does not catch, was passed over by hand.
- **Ten figures per company:** cash and cash equivalents, total assets, liabilities and
  owners' equity (B01 110, 270, 300, 400); net revenue, gross profit, profit before and
  after tax (B02 10, 20, 50, 60); net cash from operating activities and net change in
  cash (B03 20, 50).
- **Answers:** typed from the page by a person who did not see the tool's reading. In a
  second, blind round, the figures where the typed answer and the tool's reading differed,
  mixed with as many where they agreed, were typed again. No model typed or corrected an
  answer. The full set of answers and the scoring code are not published.
- **Right** is equal in value and sign, at the column of the reporting period. **Empty** is
  no value given; a file not read is ten empty. **Wrong** is any other value.
- **Marks** are judged on all 30 companies. The groups below are not judged. "Never drawn"
  and "drawn before" say whether a company was in one of the earlier statement test sets.
- Each score has a Wilson 95% interval, taking every figure alone, and an interval from
  drawing whole companies. With no error seen the second has no width; read the first.
- 30 large companies say nothing about small filers. This result does not decide whether
  financial statements pass.

## Changes to the set

- **SBT takes the place of DMX,** for which no filing of audited consolidated statements
  for 2025 was found in the feed searched. SBT was the next in the ranking; its financial
  year 2025 ends on 30 June.
- **POW's file was replaced.** The company filed one report as two PDFs, and the rule that
  takes the longest file took the one with only the rest of the notes. The person typing
  the answers saw it, and the other PDF replaced it before any reading was compared with
  anything. The rules named another scope, period or language as reasons to pass a file
  over, not half a report.

## All: 30 companies

| Score | Count | Share | Wilson 95% | By company 95% | Mark |
|---|---|---|---|---|---|
| Figures right | 259 of 300 | 86.33% | 82.0 to 89.8 | 73.0 to 96.7 | at least 96%: MISSED |
| Wrong, of the figures given | 0 of 259 | 0.00% | 0.0 to 1.5 | 0.0 to 0.0 | at most 1%: met |
| Companies with no wrong figure | 30 of 30 | 100.00% | 88.6 to 100.0 | 100.0 to 100.0 | at least 28 of 30: met |
| Companies with every figure right and none wrong | 25 of 30 | 83.33% | 66.4 to 92.7 | 70.0 to 96.7 |  |
| Statements found | 78 of 90 | 86.67% | 78.1 to 92.2 | 73.3 to 96.7 |  |
| Headings naming the right period | 61 of 78 | 78.21% | 67.8 to 85.9 | 64.1 to 91.0 |  |

## Never drawn: 10 companies

| Score | Count | Share | Wilson 95% | By company 95% | Mark |
|---|---|---|---|---|---|
| Figures right | 80 of 100 | 80.00% | 71.1 to 86.7 | 50.0 to 100.0 |  |
| Wrong, of the figures given | 0 of 80 | 0.00% | 0.0 to 4.6 | 0.0 to 0.0 |  |
| Companies with no wrong figure | 10 of 10 | 100.00% | 72.2 to 100.0 | 100.0 to 100.0 |  |
| Companies with every figure right and none wrong | 8 of 10 | 80.00% | 49.0 to 94.3 | 50.0 to 100.0 |  |
| Statements found | 24 of 30 | 80.00% | 62.7 to 90.5 | 50.0 to 100.0 |  |
| Headings naming the right period | 20 of 24 | 83.33% | 64.1 to 93.3 | 58.3 to 100.0 |  |

## Drawn before: 20 companies

| Score | Count | Share | Wilson 95% | By company 95% | Mark |
|---|---|---|---|---|---|
| Figures right | 179 of 200 | 89.50% | 84.5 to 93.0 | 74.5 to 100.0 |  |
| Wrong, of the figures given | 0 of 179 | 0.00% | 0.0 to 2.1 | 0.0 to 0.0 |  |
| Companies with no wrong figure | 20 of 20 | 100.00% | 83.9 to 100.0 | 100.0 to 100.0 |  |
| Companies with every figure right and none wrong | 17 of 20 | 85.00% | 64.0 to 94.8 | 70.0 to 100.0 |  |
| Statements found | 54 of 60 | 90.00% | 79.9 to 95.3 | 75.0 to 100.0 |  |
| Headings naming the right period | 41 of 54 | 75.93% | 63.1 to 85.4 | 59.3 to 90.7 |  |

## Text layer: 5 companies

| Score | Count | Share | Wilson 95% | By company 95% | Mark |
|---|---|---|---|---|---|
| Figures right | 20 of 50 | 40.00% | 27.6 to 53.8 | 0.0 to 80.0 |  |
| Wrong, of the figures given | 0 of 20 | 0.00% | 0.0 to 16.1 | 0.0 to 0.0 |  |
| Companies with no wrong figure | 5 of 5 | 100.00% | 56.6 to 100.0 | 100.0 to 100.0 |  |
| Companies with every figure right and none wrong | 2 of 5 | 40.00% | 11.8 to 76.9 | 0.0 to 80.0 |  |
| Statements found | 6 of 15 | 40.00% | 19.8 to 64.3 | 0.0 to 80.0 |  |
| Headings naming the right period | 6 of 6 | 100.00% | 61.0 to 100.0 | 100.0 to 100.0 |  |

## Scan: 25 companies

| Score | Count | Share | Wilson 95% | By company 95% | Mark |
|---|---|---|---|---|---|
| Figures right | 239 of 250 | 95.60% | 92.3 to 97.5 | 86.8 to 100.0 |  |
| Wrong, of the figures given | 0 of 239 | 0.00% | 0.0 to 1.6 | 0.0 to 0.0 |  |
| Companies with no wrong figure | 25 of 25 | 100.00% | 86.7 to 100.0 | 100.0 to 100.0 |  |
| Companies with every figure right and none wrong | 23 of 25 | 92.00% | 75.0 to 97.8 | 80.0 to 100.0 |  |
| Statements found | 72 of 75 | 96.00% | 88.9 to 98.6 | 88.0 to 100.0 |  |
| Headings naming the right period | 55 of 72 | 76.39% | 65.4 to 84.7 | 61.1 to 91.7 |  |

## Counts

- Figures: 259 right, 41 empty, 0 wrong (0 of them for a figure not printed)
- Left out: 0 not printed, 0 cannot be read
- Compared as printed, the tool naming no unit: 14
- Second round: 84 asked, 83 answered the same, 1 otherwise; settled as typed 1
- Marked as the filer's own mistake: 0
- Not read by the tool: GVR (most pages read as English: statements were measured in Vietnamese only)
- Not read by the tool: HVN (most pages read as English: statements were measured in Vietnamese only)
- Not read by the tool: SAB (most pages read as English: statements were measured in Vietnamese only)
- Not read by the tool: NVL (most pages read as English: statements were measured in Vietnamese only)
- Read as on the 2026 form, where total assets has another code: VNM
- SBT takes the place of DMX

## The readings

- Read by v0.4.0, the public release
- Runs of the tool: 2. Files read again after a failure or a stop: 0
- Runs that read no file, no try for any: 0
- Failures a person judged by their reason: 0
- Read, but no longer in the set: POW (file 1b1848b4a0eeaa8f)

## Wrong figures

None.

## Empty figures

| Company | Figure | Page says | Tool says | What can be told |
|---|---|---|---|---|
| GVR | B01/110 Cash and cash equivalents | 8.237.433.366.831 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| GVR | B01/270 Total assets | 86.282.461.490.860 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| GVR | B01/300 Liabilities | 24.080.878.789.838 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| GVR | B01/400 Owners' equity | 62.201.582.701.022 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| GVR | B02/10 Net revenue | 29.078.055.684.320 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| GVR | B02/20 Gross profit | 8.652.656.645.922 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| GVR | B02/50 Profit before tax | 7.107.654.649.440 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| GVR | B02/60 Profit after tax | 5.998.560.895.564 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| GVR | B03/20 Net cash from operating activities | 6.954.349.275.352 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| GVR | B03/50 Net change in cash | 2.278.968.550.866 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| FPT | B02/50 Profit before tax | 13.043.632.833.797 VND | - | no figure found; the right value stands at B03 row 01 |
| HVN | B01/110 Cash and cash equivalents | 9.895.757.265.015 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| HVN | B01/270 Total assets | 73.174.881.280.887 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| HVN | B01/300 Liabilities | 66.445.216.324.312 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| HVN | B01/400 Owners' equity | 6.729.664.956.575 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| HVN | B02/10 Net revenue | 121.206.881.775.022 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| HVN | B02/20 Gross profit | 17.896.733.863.576 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| HVN | B02/50 Profit before tax | 8.168.224.103.941 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| HVN | B02/60 Profit after tax | 7.607.322.697.905 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| HVN | B03/20 Net cash from operating activities | 12.277.545.003.076 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| HVN | B03/50 Net change in cash | 5.267.695.454.866 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| SAB | B01/110 Cash and cash equivalents | 4.016.881.626.734 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| SAB | B01/270 Total assets | 32.597.353.623.714 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| SAB | B01/300 Liabilities | 9.597.538.547.160 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| SAB | B01/400 Owners' equity | 22.999.815.076.554 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| SAB | B02/10 Net revenue | 25.888.192.228.121 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| SAB | B02/20 Gross profit | 9.300.560.824.792 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| SAB | B02/50 Profit before tax | 5.651.965.788.427 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| SAB | B02/60 Profit after tax | 4.573.125.077.058 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| SAB | B03/20 Net cash from operating activities | 3.898.884.563.124 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| SAB | B03/50 Net change in cash | −460.598.281.148 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| NVL | B01/110 Cash and cash equivalents | 4.395.471.320.099 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| NVL | B01/270 Total assets | 249.907.848.818.804 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| NVL | B01/300 Liabilities | 191.014.858.442.941 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| NVL | B01/400 Owners' equity | 58.892.990.375.863 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| NVL | B02/10 Net revenue | 6.965.748.286.065 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| NVL | B02/20 Gross profit | 4.425.221.004.230 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| NVL | B02/50 Profit before tax | 3.027.165.577.662 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| NVL | B02/60 Profit after tax | 1.861.407.508.211 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| NVL | B03/20 Net cash from operating activities | −6.145.392.029.996 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
| NVL | B03/50 Net change in cash | −212.126.953.178 VND | - | the file was not read: most pages read as English: statements were measured in Vietnamese only |
