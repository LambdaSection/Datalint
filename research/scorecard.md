# Scorecard

Date: 2026-03-06
Project: datalint
Current validation stage: L0
Scale: 1 to 5
Weighted points formula: `weight * score / 5`

## Fixed axes

| Axis | Weight | Score | What is proven | What is still missing |
| --- | ---: | ---: | --- | --- |
| Urgence | 20 | 0 |  |  |
| Budget signal | 20 | 0 |  |  |
| Speed to first contract | 15 | 0 |  |  |
| Regulatory friction | 15 | 0 |  |  |
| Integration load | 10 | 0 |  |  |
| Platform dependency | 10 | 0 |  |  |
| Competitive intensity | 5 | 0 |  |  |
| Defensability | 5 | 0 |  |  |

## Stage gates

- L0 -> L1: at least 5 recent dated signals and no critical safety contradiction.
- L1 -> L2: one scored live challenge candidate (≥14/20 in `challenges/WATCHLIST.md`).
- L2 -> L3: one reproducible public credibility proof (report/benchmark/PR/challenge ranking) plus one credible usage hypothesis.
- L3 -> L4: public proof confirmed by external signal (ranking/prize, merged PR, benchmark adoption, usage) and one clear commercial ask with a measurable pilot KPI.

## Decision rule

- Do not move to marketing or code if any of these axes is still `1/5`: regulatory friction, integration load, or platform dependency.
- Do not claim willingness to pay from desk research alone.
- Do not claim utility without a public reproducible artifact (Rule 2).

