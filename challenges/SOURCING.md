# Challenge Sourcing Strategy — how DataLint finds challenges

Goal: find, score and pick real data problems where **DataLint's data validation is
actually useful** — not generic leaderboard grinding. The strategy is a repeatable
weekly routine that feeds [`WATCHLIST.md`](WATCHLIST.md) and picks one active
challenge at a time.

## 1. What counts as a challenge

Five proof types (aligned with Rule 2 — Credibility Acceleration):

| Type | Example | Why it proves DataLint |
| --- | --- | --- |
| Competition with prize/ranking | Zindi, Kaggle, DrivenData, open-data hackathon | Deadline, real messy data, public ranking/prize. |
| Public benchmark / leaderboard | Own DataLint injected-bug benchmark | Reproducible metric others can compare to. |
| Real open dataset with known issues | data.gouv.fr, data.europa.eu, Berlin open data, UCI, OpenML | Full data + report can be published; data-quality feedback is direct value. |
| Upstream OSS bug/PR | Issue/PR on pandas, scikit-learn, Great Expectations, Pandera, Kedro… | Merged fix = undeniable external validation. |
| Adoption signal | PyPI downloads, stars, forks, issues, users | Proves someone else gets value (complements, never replaces, public proof). |

## 2. Where to look (scan sources)

### Competition platforms
- **Zindi** — https://zindi.world/competitions (real-world African challenges; check
  open + practice challenges; tabular/time-series preferred; data sharing forbidden
  by default → publish methodology + aggregate metrics only).
- **Kaggle** — https://www.kaggle.com/competitions (Playground Series each month,
  tabular community competitions; sort by deadline; check dataset file types).
- **DrivenData** — https://www.drivendata.org/competitions (prize contests + benchmarks;
  social impact; check eligibility restrictions).
- **AIcrowd** — https://www.aicrowd.com/challenges ; **DataCastle**, **Tianchi**,
  **Bitgrit**, **Omdena** as secondary.
- **Aggregators** — https://aicontest.info/ (tracks Zindi/DrivenData/Kaggle deadlines
  and prize pools), AI Bounty Radar, competition newsletters.

### Open-data / civic hackathons
- **Berlin Open Data Wettbewerb** — https://www.berlin.de/moderne-verwaltung/e-government/open-data-wettbewerb-1730431.php
  (requires data from daten.berlin.de + mandatory report of data-quality problems).
- **data-dz** — https://www.data-dz.com/challenges (Algeria open data, open theme,
  open code, winners featured).
- **Open Data for Cities / Open Futures Challenges** — https://contestclerk.com/c/open-futures-challenges-2027/open-data-for-cities
- **DataFest (ASA)**, **EU Datathon**, **data.gouv.fr / data.europa.eu hackathons**,
  **MAD Open Data Challenge**.
- Local/regional open-data portals: data.gouv.fr, data.europa.eu, daten.berlin.de,
  data-dz, World Bank, UCI, OpenML.

### Real-world bug hunting (always available, no deadline)
- Report real data-quality defects found in public datasets (open-data portals, UCI,
  scikit-learn built-in datasets, sample datasets from popular libraries).
- Open issues / good-first-issues in data-validation & ML data tooling repos
  (pandas, scikit-learn, Great Expectations, Pandera, Kedro, MLflow…).

### Own benchmark (L6)
- `DataLint Challenge`: reproducible suite of datasets + injected production bugs
  (missing ratio, unseen category, extreme outliers, mean shift, schema/type drift,
  leakage) with a public leaderboard.

## 3. Scoring rubric (0–4 each, total /20)

Score every candidate in `WATCHLIST.md` before spending time:

| Criterion | 0 | 2 | 4 |
| --- | --- | --- | --- |
| **Data-quality intensity** | clean toy data, model-only | some messiness | genuinely messy (missing, drift, mixed types, high cardinality, leakage) — validation is the bottleneck |
| **Access & reproducibility** | closed data / heavy restrictions | registration required, data downloadable | open download, clear license, publishable artifact |
| **Deadline fit** | < 3 days left or ends before we can report | 1–2 weeks | ≥ 2 weeks or evergreen |
| **Proof value** | no prize, no visibility | community points/visibility | cash prize, ranking, public showcase, explicit data-quality mandate |
| **Effort fit** | requires GPU/model training or unrelated skills | moderate setup | DataLint directly applicable; runs locally in hours; tabular/text tabular |

**Decision rule**
- **≥ 14/20 → active candidate** (can be picked now).
- **10–13 → watch** (keep in watchlist, re-score if deadline/conditions change).
- **< 10 → skip** (record why, do not revisit unless something changes).

**Hard red flags (skip regardless of score):**
- Data-sharing rules forbid publishing the artifact AND no aggregate-only report is possible.
- Closed/ended competition (unless its dataset is public — then it becomes a real-dataset proof).
- Student-only / country-restricted eligibility we don't meet.
- Pure LLM/RAG/computer-vision challenge where data validation is irrelevant.

## 4. Selection & time-box

- **One active challenge at a time** (Rule 127: one problem at a time).
- Pick the top-scored candidate with **≥ 7 days before deadline**; if none, run an
  evergreen proof (open-data bug report / own benchmark / real dataset) instead of
  forcing a bad-fit competition.
- Time-box: L2–L4 = 1 week max (research + run + report + artifact).
- Always run against the **published PyPI package** when available.
- Publish: `challenges/<name>/REPORT.md` + public notebook/issue + `credibility_results.md`
  entry (per Rule 2).

## 5. Weekly cadence (30 min, Mondays)

1. **Scan** (15 min): Zindi open, Kaggle Playground/community (sort by deadline),
   DrivenData, aicontest.info, one open-data hackathon source, GitHub good-first-issues.
2. **Score** (10 min): score new candidates /20; move expired entries to Archive.
3. **Pick** (5 min): choose top ≥ 14 candidate with ≥ 7 days left; update
   `WATCHLIST.md` status (`ACTIVE`) and create/link the challenge report folder.
4. **Friday**: publish report/artifact, update ladder in `README.md`, and log the
   product gap.

## 6. Watchlist format (`WATCHLIST.md`)

| Candidate | Source / URL | Deadline | Why it fits | Score /20 | Status |
| --- | --- | --- | --- | ---: | --- |

Statuses: `ACTIVE` (being worked), `CANDIDATE` (≥14), `WATCH` (10–13),
`SKIP` (<10 or red flag), `DONE`, `ARCHIVED`.

## 7. Current snapshot (2026-12-30, refreshed)

Seeded and refreshed from desk research on 2026-12-30 — see [`WATCHLIST.md`](WATCHLIST.md)
for the full scored list and verify every deadline/eligibility on the official page
before entering. Key observations:
- **Berlin Open Data Wettbewerb** (17/20, closes 2027-01-15) was picked as L2 — audit,
  dashboard and submission draft are in `challenges/berlin-open-data/`; data-quality
  feedback is mandatory in the submission and datasets are open.
- **Zindi — Green Rising Methane** (16/20): launch moved to **2027-01-15**, closes
  **2027-04-17**; register now, data unlocks at launch (methane station time series,
  missing readings/station anomalies = real validation work). Zindi remains mostly
  AI/RAG/TinyML otherwise (FarmEdge Task 2 has tabular sensor data but TinyML focus).
- **data-dz Challenge #1** (15/20): opens 2027-01-10, closes 2027-03-31, open code,
  no cash but public showcase.
- **Kaggle Playground S6E12** closes 2026-12-31 (too soon); next monthly episode
  S7E1 expected early Jan 2027. **PLE / Agent Harness** is high-prestige ($400k,
  closes 2027-01-05) but scored 5/20 SKIP for DataLint: agent-harness benchmark,
  gated Competition-Use-Only data, non-tabular, no DataLint role.
- Added watches: Eurostat **European Big Data Hackathon 2027** (job ads data,
  11–15 Mar 2027), Hack4Hack ML Challenge 2027 (tabular, 16–18 Jan), INE synthetic
  data marathon (Feb 2027).
- DrivenData's large prizes are mostly speech/meta-science right now — watch, don't force.

