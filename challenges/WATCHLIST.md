# Challenge Watchlist — DataLint

Scored with the [`SOURCING.md`](SOURCING.md) rubric (0–4 per criterion, /20).
Facts verified from public sources on **2026-12-30** — always re-check deadlines,
prizes and eligibility on the official page before registering. Raw data never
committed.

## Active / candidate scored list

| # | Candidate | Source / URL | Timeline | Why it fits DataLint | Score /20 | Status |
| ---: | --- | --- | --- | --- | ---: | --- |
| 1 | **Berlin Open Data Wettbewerb** | https://www.berlin.de/moderne-verwaltung/e-government/open-data-wettbewerb-1730431.php | Closes **2027-01-15** 23:59 | Uses daten.berlin.de open data; submission **requires a data-quality feedback section** (data-quality problems, missing fields/periods, wishes); reproducible methodology 20% of jury score; open to individuals/teams (age 16+); published on daten.berlin.de; prizes €750/450/300 (up to €2,500). **Audit done:** `challenges/berlin-open-data/` (dashboard + REPORT + SUBMISSION draft; issues #14/#15). | **17** | **ACTIVE — audit done, e-mail to send** |
| 2 | **Zindi — Green Rising Methane Innovation Challenge** | https://zindi.world/competitions/green-rising-methane-innovation-challenge | **Starts 2027-01-15 12:00 UTC** (launch moved), closes **2027-04-17 23:30 UTC** | Forecast daily methane 5 days ahead at 59 stations (ICOS/AGAGE/SNO/NOAA/JMA + NOAA weather). Missing readings, station anomalies/drift, multi-source alignment: DataLint can gate/validate profiles before modeling. $10k, open globally, teams ≤4, 931 registered as of 2026-12-29. Data details unlock at launch; Zindi rules → methodology + aggregate metrics only. | **16** | **CANDIDATE — register now** |
| 3 | **data-dz Challenge #1 (open theme)** | https://www.data-dz.com/challenges?lng=en | Opens **2027-01-10**, closes **2027-03-31** | Algeria open-data datasets, open theme, **open code required** (GitHub/GitLab/Kaggle/Colab), winners featured on site/social; tabular open datasets fit a DataLint data-quality audit + public report. No cash prize listed. | **15** | **CANDIDATE** |
| 4 | **Kaggle Playground Series — S7E1 (next episode)** | https://www.kaggle.com/competitions/playground-series-s6e12 (pattern) | S6E12 closes 2026-12-31; S7E1 expected early Jan 2027 | Monthly synthetic tabular Playground; public notebooks, visibility; good for a "DataLint audit" notebook and quick public artifact, but synthetic data = weaker data-quality proof (no medal/points, swag only). Scan monthly. | **15** | **CANDIDATE — watch launch** |
| 5 | **Kaggle — Binary Battle ML: Bank Customer Churn** | https://www.kaggle.com/competitions/binary-battle-ml-bank-customer-churn-challenge | Closes **2027-01-31** | Small tabular community competition (~113 entrants), public data, low prestige; fast low-stakes warm-up / notebook. | **14** | **CANDIDATE — low priority** |
| 6 | **European Big Data Hackathon 2027 (Eurostat)** | https://cros.ec.europa.eu/2027EuropeanBigDataHackathon | 2027-03-11 → 2027-03-15 (NTTS 2027) | Focus: Online Job Advertisements data for labour statistics; web-scraped data quality, dedup, missing values — strong data-quality fit. Verify eligibility (likely EU teams/countries) and prizes. | **14** | **WATCH — verify rules** |
| 7 | **Zindi — FarmEdge TinyML Challenge (Task 2)** | https://zindi.world/competitions/farmedge-tinyml-challenge/data | Closes **2027-03-01** | 2,012-row tabular sensor workbook: blank irrigation fields, sensor spikes and zero readings retained — real data-quality case. But TinyML/ESP32 firmware focus and $1k prize → DataLint is only a side audit. | **13** | **WATCH** |
| 8 | **DrivenData — AI & Social Science Prediction League** | https://www.drivendata.org/competitions/317/ai-social-science-prediction-league/ | Registration Dec 2026; submissions late Jan 2027; lock **2027-03-01**; winners 2028 | $500k, 300+ RCTs effect-size forecasting; data harmonization could use validation, but long horizon and research-modelling effort. | **13** | **WATCH** |
| 9 | **Open Data for Cities (Open Futures 2027)** | https://contestclerk.com/c/open-futures-challenges-2027/open-data-for-cities | Apply by **2027-02-23** | Build a tool on a city's open data; teams 2–4; fits open-data validation/audit; prize/eligibility details to verify on official source. | **13** | **WATCH** |
| 10 | **Hack4Hack ML Challenge 2027** | https://hack4hack.com/hackathons/ml-challenge-2027 | 2027-01-16 → 2027-01-18; register by 2027-01-15; dataset 2027-01-14 | 48h online tabular ML round, global (students + professionals), teams ≤4, ₹30k prizes, entry fee ₹300/$10. Dataset/data-quality unknown until Jan 14; small prize. | **12** | **WATCH** |
| 11 | **AI Innovation Marathon (INE Portugal)** | https://dspt-ine-hackathon.vercel.app/en | 2027-02-12 → 2027-02-20 | €3,000, free, teams 2–5, R/Python; theme "what does synthetic data give away?" — synthetic data privacy/utility, only adjacent to DataLint. | **12** | **WATCH** |
| 12 | **Edmonton Civic Signal 2027** | https://edmonton.dataforgood.ca/civic-signals-hackathon | Kickoff 2027-02-06; ~3 weeks | Open-data Edmonton hackathon (teams of 4, hybrid) — validation angle possible but no cash prize listed and local focus. | **11** | **WATCH** |
| 13 | **Own DataLint Challenge (injected-bug benchmark)** | `challenges/` | Evergreen | Fully controllable, reproducible public benchmark + leaderboard; best fallback when no live challenge scores ≥14. | **16** | **EVERGREEN** |

## Skipped (red flags / poor fit)

| Candidate | Source | Why skipped | Score /20 |
| --- | --- | --- | ---: |
| **Kaggle — Google: Agent Harness on Physical-Engineering's Last Exam (PLE)** | https://www.kaggle.com/competitions/physical-engineerings-last-exam | $400k ($250k/$100k/$50k), 10,210 entrants, closes **2027-01-05** — but it is an **agent-harness benchmark** on long-horizon engineering tasks (CAD/PDF drawings, solvers, LLM judge), dev set gated + **Competition Use Only**, 29 dev tasks × 6h runs, needs full harness + Docker + 2k-word writeup. DataLint (tabular validation) has no direct role; 6 days left. Great competition for an agent-harness project, not a DataLint proof. | **5** |
| DrivenData — Where the Wild Features Are | https://www.drivendata.org/competitions/search | $50k but speech/audio feature modeling; DataLint fit weak (non-tabular). | 8 |
| DrivenData — Speaking Fast and Slow | https://www.drivendata.org/competitions/search | $10k speech-rate conversion; non-tabular. | 5 |
| Zindi — TelcoRetrieve / AI Agents for RAN / AMD Physical AI | https://zindi.world/competitions | RAG / LLM agents / robotics; data validation not the bottleneck. | 5–7 |
| DataMania 2k27 (NIT Jamshedpur) | https://eventory.nullgp.com/opportunities/datamania-2k27 | Has a data-quality round but **students in India only** — eligibility red flag. | — |
| Data Storm Dashboard Analytics (WeBiz 2027) | https://hackloop.tech/hackathons/data-storm-dashboard-analytics-weschool-2027 | Raw dataset cleaning & dashboard — good topic but **college student teams** at WeSchool, Mumbai; eligibility red flag. | — |
| TXST Open Datathon / GW Data Viz / LEAP Urban Futures | search results | Student-only / local / data-viz-only; poor DataLint fit or eligibility. | — |

## Selection log

| Date | Picked | Rationale | Outcome |
| --- | --- | --- | --- |
| 2026-12-30 | _none yet_ | Watchlist seeded; L2 to pick top-scored candidate with ≥7 days | — |
| 2026-12-30 | _refresh_ | Scored PLE (5/20 SKIP); verified Green Rising (starts 15 Jan, closes 17 Apr), added Eurostat EBDFH 2027, Hack4Hack, INE marathon. Top: Berlin Open Data 17/20 → Zindi Green Rising 16/20 → data-dz 15/20. | Decision pending |
| 2026-12-30 | **Berlin Open Data** (L2) | Top-scored 17/20, closes 2027-01-15, mandatory data-quality feedback + open data publishable | Audit + dashboard + submission draft done (`challenges/berlin-open-data/`); product gaps #14/#15; **e-mail submission pending before 15 Jan 23:59** |

## Recommended pick order

1. **Berlin Open Data Wettbewerb** (17/20, closes Jan 15) — fastest, explicit data-quality
   mandate, open data publishable, direct DataLint proof. Check the submission language
   (page is German) and pick 1–2 tabular daten.berlin.de datasets.
2. **Zindi Green Rising Methane** (16/20, starts Jan 15, closes Apr 17) — register
   now; when data unlocks, publish a DataLint data-quality audit + enter with a
   validated pipeline (Zindi = methodology + aggregate metrics only).
3. **data-dz Challenge #1** (15/20, opens Jan 10, closes Mar 31) — open-data audit
   with mandatory open code, good second public artifact.
4. Fallback evergreens: **DataLint Challenge** (own benchmark) or open-data bug report.
