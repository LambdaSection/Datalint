# Research system

This folder tracks validation by stages. The idea must become more precise, better sourced, and less hypothetical at each step.

Validation strategy: **Credibility Acceleration** (Rule 2) — public, reproducible proof on real challenges/benchmarks/OSS replaces interviews.

## Validation ladder

1. `L0 - Problem hypothesis`
   You have a pain-point thesis, a target user, and a narrow wedge.
2. `L1 - Desk evidence + challenge sourcing`
   You have recent public evidence that the pain exists, and a scored challenge candidate in `challenges/WATCHLIST.md`.
3. `L2 - Public credibility proof`
   You have one reproducible public artifact proving the tool on a real problem: challenge report/notebook, benchmark/leaderboard result, merged PR, or real-dataset report with dataset hash and measured metrics.
4. `L3 - Pilot-ready offer / real usage`
   You have one narrow offer, one measurable outcome, a realistic approval path, and external usage signals.
5. `L4 - Willingness-to-pay / adoption proof`
   You have a paid pilot, signed LOI, or clear adoption evidence (downloads, users, retention).

## Files

- `evidence-matrix.csv`: dated claims and sources
- `scorecard.md`: go/no-go scoring against fixed axes
- `open-questions.md`: what still blocks the next stage

## Private data rule

Do not commit raw challenge data, shared competition data, private customer notes, or
private contact lists. Keep those only in ignored paths such as:

- `challenges/.cache/`
- `research/private/`
- `research/raw/`
- `research/contact-lists/`
