# Challenge Report: Berlin Open Data Audit (L2)

| Field | Value |
| --- | --- |
| Status | **IN PROGRESS** — audit + dashboard done, submission draft ready, e-mail not sent yet |
| Date | 2026-12-30 |
| Platform / source | Berlin Open Data Ideenwettbewerb 2026/27 — https://www.berlin.de/moderne-verwaltung/e-government/open-data-wettbewerb-1730431.php |
| Deadline | 2027-01-15 23:59, by e-mail to opendata@senatskanzlei.berlin.de |
| License / terms | Datasets: dl-de-zero-2.0 + CC BY 3.0 DE; contribution content CC BY 4.0; code MIT |
| Dataset hashes (SHA-256) | Radzähldaten `2c6e86af...f59d89b5`; Suchbegriffe `53cc4063...bf76387` (see `artifacts/sources.json`) |
| Shape | Radzähldaten: 14 year sheets, 26→35 stations/year, 3.70M hourly cells; Suchbegriffe: 94 months, 80,931 month–term rows |
| DataLint version | 0.3.0 (local repo package; PyPI still 0.1.0 — publishing blocked, issue #12) |
| Operator | DataLint team (OpenCode agent + founder) |

## Why this challenge

The Berlin Open Data prize explicitly requires **data-quality feedback** from
participants and scores applied open-data use (20%), insight for Berlin (25%),
reproducibility and reuse (15%). It is the best-fit live challenge from our
`challenges/WATCHLIST.md` (17/20): open data from daten.berlin.de can be audited
and published legally, and the contribution doubles as a public proof of DataLint.

## Protocol

1. Download the two source files from daten.berlin.de / berlinonline GitHub into
   `challenges/.cache/berlin-open-data/` (git-ignored), record URL + SHA-256 + license.
2. Parse every year sheet of the Radzähldaten workbook read-only (station headers
   with commissioning dates, newlines, trailing blank columns); compute missing/zero
   shares, schema changes, station churn, duplicate-period check.
3. Write tidy CSV for 2024 and 2025 (timestamp + station codes) and run DataLint:
   - `datalint validate radzaehldaten_2025.csv --format json`
   - `datalint profile radzaehldaten_2024.csv --learn`
   - `datalint profile radzaehldaten_2025.csv --profile ... --format json`
   - `datalint validate radzahldaten_stundenwerte.xlsx` (direct, to test Excel support)
4. Flatten Suchbegriffe JSON to long CSV (month, term, impressions, visits,
   page_duration_avg, exit_rate) and run `datalint validate`.
5. Audit semantic issues manually / with script checks (placeholder terms,
   percent-encoding, whitespace/case variants, missing markers).
6. Build `dashboard.html` and draft `SUBMISSION.md` for the official form.

```bash
python challenges/berlin-open-data/audit.py   # full pipeline, ~53 s
```

## Results

### Radzähldaten in Berlin

**Baseline — `datalint validate` on 2025 (8,760 × 36):** failed (exit 1), 2 passed /
2 warnings / 1 failed:

| Check | Status | Finding |
| --- | --- | --- |
| missing_values | **failed** | 2 columns >5% missing: `04-MI-NO` 22.6%, `19-TS-MON` 25.4% |
| data_types | passed | all columns consistent |
| outliers | **warning** | `04-MI-NO` 13.6% outliers (IQR bounds [-33, 55], pulled down by 42.8% zeros) |
| correlations | **warning** | 21 station pairs >0.95 |
| constant_columns | passed | none |

**Drift — profile learned on 2024, validated on 2025:** overall score **0.930**,
**7 of 36 columns failed** (exit 1): `02-MI-JAN-S` (mean shift, 14.0% outliers),
`04-MI-NO` (missing 0%→22.6%, mean shift), `10-PA-BER-S`, `15-SP-KLO-S`,
`16-SP-NO-W`, `18-TS-YOR-W` (outside learned range/outlier ratio), `19-TS-MON`
(missing 0%→25.4%).

**Workbook-level data-quality findings (real, verified):**

| Finding | Evidence |
| --- | --- |
| Duplicate year | `Jahresdatei 2012` has 17,544 rows: all 2012 + all 2013; 8,760 non-empty 2013 cells are **identical** to `Jahresdatei 2013` (0 differences) |
| Schema drift | 26 stations (2012–2020) → 29 (2021) → 30 (2022) → 33 (2023) → 35 (2024–2025); 39 unique stations; column count 27→38→36; headers gain a newline in 2022; trailing blank columns (2021: 2, 2023: 4) |
| Missing markers change | `None` only (2012–13, 2020–25), `''` only (2014–19), mixed (2019, 2025); header embeds commissioning date (`STATION 01.04.2015`) |
| Zero sentinel ambiguity | Legend: 0 = "keine (0) oder unplausible Zähldaten"; 2025 has 13,492 zeros (4.4%; 2019: 10.5%) — indistinguishable from real zero counts |
| Hidden reconstruction flags | Legend encodes reconstructed values via Excel cell fill colours (e.g. 2025: 3,415 reconstructed-fill cells in the first 2,000 rows) — lost in CSV export |
| Calendar gaps | e.g. 2019 has 8,759 unique hours vs 8,760 expected; 2017 has 8,760 (ok) |
| Early-year missingness | 2012–2014 ~96% missing (stations not installed yet), 2015 63%, 2016 16%; 2021 14.1%, 2022 15.8%, 2023 7.8%, 2024 1.9%, 2025 1.4% (station columns only) |

### Suchbegriffe daten.berlin.de

`datalint validate` on 80,931 rows × 6 columns: **passed** (exit 0), 3 passed /
2 warnings / 0 failed (outliers in 4 metrics; `impressions`↔`visits` correlation
0.996). No missing values, no duplicates.

Semantic issues found by the audit (not caught by statistical validators):
placeholder term `0000000000` (28 months, 144,614 impressions, would rank #1),
3,722 percent-encoded terms (4,242 rows with `%20`), 3,600 case/whitespace variant
groups (17 whitespace rows), 57.6% single-impression rows, 81.6% terms appear in one
month only, monthly term counts 309–2,190 (median 679), latest month 2026-11.

### Detection summary

| Known issue | Detected by DataLint? |
| --- | --- |
| 2 stations >20% missing in 2025 | ✅ `missing_values` failed |
| 21 station pairs >0.95 correlation | ✅ `correlations` warning |
| 7 drifting station columns 2024→2025 | ✅ profile drift (score 0.930, exit 1) |
| Zero-inflated outliers distorting IQR | ⚠️ flagged 13.6% outliers — false-positive pattern → issue #14 |
| Multi-sheet Excel: direct validate | ❌ loads `Hinweise` (40×2) instead of data sheet → issue #15 |
| Duplicate 2013, zero sentinel, hidden reconstruction flags | ❌ semantic — not covered by default validators (backlog: explicit expectations/domain rules) |
| URL-encoded / placeholder search terms | ❌ semantic — requires normalisation/custom rules |

### Performance

Audit pipeline runtime **52.6 s** end-to-end on Windows (parsing 17.8 MB workbook,
5 DataLint CLI runs across 8,760×36 and 80,931×6 files, JSON/HTML generation).
DataLint validated the 2025 CSV (8,760×36) in a few seconds; no GPU.

## Product gaps found

| Gap | Issue | Fix / test | Status |
| --- | --- | --- | --- |
| Excel multi-sheet selection (`--sheet` / `load_dataset(sheet_name=…)`) | [#15](https://github.com/LambdaSection/Datalint/issues/15) | to add + regression test with two-sheet workbook | Open (backlog) |
| Zero-inflated columns distort IQR outlier bounds | [#14](https://github.com/LambdaSection/Datalint/issues/14) | detect zero inflation / compute bounds on non-zero values + test | Open (backlog) |
| No way to declare sentinel values / semantic expectations (0 = no data, duplicate period) | backlog (report only) | custom expectations / quality-flag conventions | Idea |

## Public artifacts

- `challenges/berlin-open-data/dashboard.html` — self-contained data story /
  dashboard (the competition contribution, attachable file)
- `challenges/berlin-open-data/audit.py` — reproducible pipeline
- `challenges/berlin-open-data/SUBMISSION.md` — ready-to-paste form answers
- GitHub: https://github.com/LambdaSection/Datalint/tree/main/challenges/berlin-open-data
  (pending merge of PR #13 into main)
- Challenging the watchlist: `challenges/WATCHLIST.md` row #1 → ACTIVE

## Verdict

- **Technical:** ✅ DataLint finds real, reproducible defects on a real civic
  dataset (missing/drift/correlations/outliers) and exposes two concrete product
  gaps (#14, #15); the semantic audit adds findings the tool does not yet cover.
- **Competition:** strong fit — mandatory data-quality feedback is the core of the
  contribution; content and code licenses comply (§4); AI use disclosed (§6).
  Formal submission still to send (fill contact details, attach `dashboard.html`,
  e-mail by 2027-01-15 23:59).
- **Market / adoption:** not proven by this challenge alone; the public dashboard
  and GitHub artifacts are the credibility proof, adoption signals still tracked
  separately in `ROADMAP.md`.
- **Next step:** finalize `SUBMISSION.md` contact fields → send submission → await
  jury (results by 2027-02-22); then pick next challenge (Zindi Green Rising, starts
  2027-01-15) from `challenges/WATCHLIST.md`.
