# DataLint Challenges — Challenge-Driven Validation

This folder is the proof track for DataLint. The goal is to validate the tool while
building it, on known, complex, real-world data problems — not only on synthetic
examples — and to turn every challenge into three outputs:

1. **Evidence** — a reproducible report (`challenges/<name>/REPORT.md`) using
   `TEMPLATE.md`.
2. **Product gap** — every limitation found becomes a GitHub issue, a feature and a
   regression test.
3. **Public artifact** — notebook, blog post, issue/PR or benchmark submission that
   proves the result in public.

Competitions are a credibility and robustness engine. They do **not** prove
willingness-to-pay on their own; adoption signals (PyPI downloads, stars, issues,
feedback) remain tracked separately in `ROADMAP.md`.

## Protocol

1. **Pick** a challenge from the ladder below (or any live platform challenge).
2. **Snapshot** the data: source URL, license/terms, retrieval date, SHA256, shape.
   Never commit raw competition data — put it under `challenges/.cache/` (ignored).
   When a platform forbids data sharing (e.g. Zindi rules), publish only the
   methodology, code and aggregate metrics.
3. **Run against the released package** (`pip install datalint`), not only the repo
   checkout — this validates distribution too.
4. **Baseline**: `datalint validate` on the raw data; record failed/warning checks.
5. **Stress**:
   - learn a profile on a clean reference split (`profile --learn`),
   - validate a clean holdout → target **0 false positives**,
   - inject known production bugs or rely on documented real bugs → measure
     **detection rate**,
   - record runtime and memory on the dataset size.
6. **Close the loop**: any miss or false positive becomes an issue + regression test;
   ship the fix in a release; re-run the challenge.
7. **Publish** the report (English recommended for international reach), link the
   artifact, and update the status table below.

### Definition of done for one challenge

- [ ] Report merged in `challenges/<name>/REPORT.md` using `TEMPLATE.md`
- [ ] Detection rate + false-positive rate measured and reproducible
- [ ] At least one of: product issue/feature/test, public artifact, or explicit
      no-gap verdict
- [ ] `challenges/README.md` status table updated

## Challenge ladder

| Level | Challenge | Status | What it proves / forces | Report |
| --- | --- | --- | --- | --- |
| L1 | Titanic (891 rows, public) | **DONE** | Real data bugs caught: 7/7 injected bugs, 0 FP on clean holdout | [DOGFOOD_REPORT](../docs/DOGFOOD_REPORT.md) |
| L2 | Kaggle Spaceship Titanic | **NEXT** | Missing values, mixed categorical traps, outliers; public notebook | — |
| L3 | IEEE-CIS Fraud / Home Credit (1M+ rows, high cardinality) | Planned | Scale, memory/runtime, complex schema | — |
| L4 | Rossmann / temporal split + train-val-test leakage | Planned | Temporal drift, anti-leakage checks (issue #3) | — |
| L5 | Live competition (Kaggle Playground, Zindi, DrivenData, DataFest, EU Datathon) | Recurring | Deadline pressure, real messy data, public ranking/prizes | — |
| L6 | DataLint Challenge (own open benchmark) | Backlog | Reproducible injected-bug benchmark + public leaderboard | — |

## Platforms & targeting

| Platform | Angle | Notes |
| --- | --- | --- |
| **Kaggle** | Public notebooks "DataLint audit" on Playground Series / Spaceship Titanic | Do not chase model medals; target visibility, robustness, best-insight style writeups. |
| **Zindi** | Real-world African challenges (finance, agriculture, health, climate) | Target messy tabular challenges. Respect data-sharing rules: never publish raw or shared data; only methodology + aggregate metrics unless the organiser allows more. Side prizes ("Best Documentation", "Best Bias Discovery") reward reproducible methodology — a good fit. Practice challenges for quick runs. |
| **DrivenData** | Social-impact messy datasets | Strong fit for drift/validation reports. |
| **DataFest / EU Datathon / Data-Centric AI** | Dated competitions with prizes | Focus on data quality / data-centric awards rather than model leaderboards. |
| **Open-data bug reports** | Report real defects found in public datasets (open data portals, UCI, scikit-learn) | Public issue/PR is direct, undeniable evidence. |
| **DataLint Challenge** | Our own benchmark: injected bug suite + leaderboard | If others use it to compare, utility is proven by adoption. |

## Metrics tracked per challenge

- **Detection rate** — known/injected issues detected / total issues
- **False-positive rate** — anomalies on clean holdout (target 0)
- **Drift coverage** — schema, type, missing ratio, range/mean, outliers, unseen categories
- **Robustness** — rows/columns handled, runtime, memory, unusual formats
- **Product outcome** — issues opened, features shipped, tests added
- **Reach** — public artifact published (notebook, post, issue/PR)

## Guardrails

- Time-box each challenge (e.g. one week for L2–L4) so it does not turn into a
  Kaggle modelling career.
- Run what is published; repo-internal runs are debug only.
- Never overfit to a benchmark — the point is to expose real gaps.
- Every challenge must produce a feature, a public artifact, or a go/no-go decision;
  otherwise close it and move on.
- Competitions do not replace adoption/willingness-to-pay signals.
