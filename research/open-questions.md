# Open questions and blockers

Date: 2026-03-06 (updated 2026-12-30)
Project: datalint
Current validation stage: L0

## Gate rule

A thesis is only considered validated for the next stage when:

1. There is recent evidence from 2025 or 2026, or an official structural 2024 source.
2. There is at least one signal of urgency, usage or budget, not just a macro digitization story.
3. The wedge is feasible in a narrow v1.
4. A public, reproducible credibility proof exists (challenge report, benchmark, merged PR, real-dataset report) — see Rule 2.

## Open questions

| ID | Question | Why it matters | How to close it | Blocks which stage |
| --- | --- | --- | --- | --- |
| Q1 | Which challenge first proves DataLint on a real messy dataset? | The wedge is unproven until the tool catches real bugs in public | Score candidates in `challenges/WATCHLIST.md` with `challenges/SOURCING.md`; pick top ≥14/20 with ≥7 days left | L0 -> L1 |
| Q2 | What adoption signal proves utility? | A public proof without users is incomplete | Publish artifact + track PyPI downloads, stars, issues, feedback | L1 -> L2 |
| Q3 | Can the first pilot avoid heavy integration or compliance work? | Pilot friction determines speed to first contract | Map current workflow and minimum required controls | L2 -> L3 |

## Credibility proof cap

- Minimum: 1 reproducible public proof (L2); default gate: 3 proofs (Rule 2).
- Time-box: 1 week per challenge (L2-L4).
- Trigger: whenever there is no public artifact or the best candidate scores <14/20.
