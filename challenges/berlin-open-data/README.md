# DataLint Open Data Audit Berlin — Challenge L2

Proof track (Credibility Acceleration, Rule 2) applied to the **Berlin Open Data
Ideenwettbewerb 2026/27** — deadline **2027-01-15 23:59**, submission by e-mail to
`opendata@senatskanzlei.berlin.de`.

**Contribution (data story / dashboard):**
[`dashboard.html`](dashboard.html) — self-contained HTML, no external assets.
Open it in any browser.

## Datasets audited (both from daten.berlin.de)

| Dataset | Link | License | SHA-256 (retrieved 2026-12-30) |
| --- | --- | --- | --- |
| Radzähldaten in Berlin (hourly bike counts 2012–2025, XLSX, 17.8 MB) | https://daten.berlin.de/datensaetze/radzahldaten-in-berlin | dl-de-zero-2.0 | `2c6e86af0f2d3b2d899ff4b03793a8a02ead03bc6fefd34232f00da8f59d89b5` |
| Suchbegriffe daten.berlin.de (portal search terms 2019–2026, JSON, 13.5 MB) | https://daten.berlin.de/datensaetze/suchbegriffe-daten-berlin-de | CC BY 3.0 DE | `53cc406325374723f13bc6b1d7a37322d147d2ac3945b63adf1f8bb3fbf76387` |

Raw data is downloaded into `challenges/.cache/berlin-open-data/` (git-ignored) and
**never committed**. Only aggregate findings are published.

## Reproduce

```bash
# from repo root, with the project environment (pandas, openpyxl, datalint 0.3.0)
python challenges/berlin-open-data/audit.py            # uses cache if present
python challenges/berlin-open-data/audit.py --refresh  # re-downloads both sources
```

Runtime on this machine: ~53 s (17.8 MB multi-sheet XLSX parsing + 5 DataLint CLI
runs). The script writes:

- `dashboard.html` — the contribution / data story
- `outputs/*.json` — raw DataLint CLI outputs (validate 2025, profile 2024,
  drift 2024→2025, direct workbook validate, search-terms validate)
- `artifacts/*.json` — compact audited summaries + `sources.json` hashes

`REPORT.md` is the challenge report (template `challenges/TEMPLATE.md`);
`SUBMISSION.md` holds the ready-to-paste answers for the official submission form.

## Licenses & disclosure

- Content / dashboard: **CC BY 4.0** (competition requirement §4.1).
- Code (`audit.py`): **MIT** (repo license, OSI-compliant per §4.2).
- Data: Radzähldaten in Berlin (dl-de-zero-2.0, attribution "Radzähldaten in Berlin");
  Suchbegriffe daten.berlin.de (CC BY 3.0 DE, attribution "Suchbegriffe daten.berlin.de",
  BerlinOnline).
- **Generative AI disclosure (§6):** an AI coding agent (OpenCode) was used for
  code scaffolding, analysis scripting and drafting text; every number is produced
  by `audit.py` and checked against the data.

## Status

- [x] Datasets selected, downloaded, hashed
- [x] DataLint audit + drift + semantic audit done
- [x] Dashboard (`dashboard.html`) built and visually verified
- [x] Product gaps filed: issues #14 (zero-inflated outliers), #15 (Excel multi-sheet)
- [x] Submission draft (`SUBMISSION.md`)
- [ ] Fill contact details, attach dashboard, send e-mail before 2027-01-15 23:59
- [ ] Merge PR #13 so the public GitHub link points to `main`
