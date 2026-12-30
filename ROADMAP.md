# DataLint Roadmap - Version 1.0

## Project Overview
- **Project Name**: DataLint
- **Type**: Python CLI tool for ML data validation
- **Core Value**: Automated data validation that learns from clean datasets to prevent ML training failures
- **Target Users**: Data Scientists, ML Engineers, DevOps

---

## Current Status (December 2026)

| Phase | Status | Notes |
|-------|--------|-------|
| Phase 1: Core Validation Engine | DONE | 5 validators + CLI + text/JSON/HTML reports |
| Phase 2: Learning System | DONE | `profile --learn` / `--profile` with drift detection |
| Phase 3: Validation | DONE | Credibility Acceleration adopted by founder on 2026-12-30 (public reproducible proof replaces interviews): real-world dogfooding on the Titanic dataset: **7/7 injected bugs detected, 0 false positives** — see `docs/DOGFOOD_REPORT.md` |
| Phase 4: Core Features Expansion | DONE | Strict drift gate, CI exit codes, HTML/JSON export, GitHub Actions example, **94 tests / 95% coverage** |
| Phase 5: Distribution & Launch | IN PROGRESS | v0.2.0 GitHub tag/release via release-please; next release pending merge; PyPI publish workflow ready |
| Phase 6: Enterprise Features | NOT STARTED | Dashboard / API / team features |

**Current progress**: technically validated; market/adoption validation remains open.

---

## Roadmap (Minimum 4 Months)

### Phase 3: Validation (Weeks 1-4) — DONE
**Duration**: March 2026
**Objective**: Validate the problem

| Week | Milestone | Deliverables |
|------|-----------|--------------|
| 1 | Credibility Acceleration plan | Adopted by founder on 2026-12-30: public reproducible proof on real challenges/benchmarks/OSS (Rule 2) — see `challenges/SOURCING.md` |
| 2 | Technical validation | Reproducible dogfooding script on a real dataset (`examples/dogfood_real_data.py`) |
| 3 | Evidence report | `docs/DOGFOOD_REPORT.md` — 7/7 injected bugs detected, 0 false alarms on clean holdout |
| 4 | Product fixes from dogfooding | Adaptive outlier threshold learned from training data, strict schema/type/category/mean drift checks, CI exit codes |

**Outcome**:
- Technical problem-solution fit demonstrated on real data.
- One real false positive found and fixed (hard-coded 5% outlier threshold on skewed `Fare` column).
- Market validation (willingness to pay / adoption) NOT proven; to be measured through distribution signals (PyPI downloads, GitHub issues/stars, user feedback) rather than interviews.

---

### Phase 4: Core Features Expansion (Weeks 5-8) — DONE
**Duration**: April 2026
**Objective**: Complete MVP with all core features

| Week | Feature | Deliverables | Status |
|------|---------|--------------|--------|
| 5 | HTML Reports | Report generation in HTML format | DONE |
| 6 | JSON Export | Full JSON output for CI/CD | DONE (stdout clean, numpy-safe serialization) |
| 7 | GitHub Actions | GitHub Actions integration | DONE (`examples/github-actions-validate.yml` + CI workflow) |
| 8 | Testing & Polish | 60%+ coverage, all tests passing | DONE (95% coverage, 94 tests) |

**Success Criteria**:
- [x] HTML report generation working
- [x] JSON output validated
- [x] GitHub Actions workflow example
- [x] 60% test coverage minimum (95% reached)

---

### Phase 5: Distribution & Launch (Weeks 9-12) — IN PROGRESS
**Duration**: May 2026
**Objective**: Launch to market and gather feedback

| Week | Activity | Deliverables | Status |
|------|----------|--------------|--------|
| 9 | PyPI Release | Package published on PyPI | PENDING (v0.2.0 tagged on GitHub via release-please; next release after merge) |
| 10 | Documentation | Full API docs, README improvements | DONE (README, dogfood report, CI usage) |
| 11 | Community | Reddit/HackerNews posts, feedback collection | NOT STARTED |
| 12 | Launch | v1.0.0 release, release notes | NOT STARTED |

**Success Criteria**:
- 100+ PyPI downloads
- 3+ blog posts or social mentions
- 10+ GitHub stars

---

### Phase 6: Enterprise Features (Weeks 13-16) — NOT STARTED
**Duration**: June 2026
**Objective**: Add enterprise-grade features

| Week | Feature | Deliverables |
|------|---------|--------------|
| 13 | Web Dashboard | Basic web UI for report viewing |
| 14 | Team Collaboration | Multi-user support, sharing |
| 15 | API Server | REST API for integration |
| 16 | Security | Authentication, encryption |

**Success Criteria**:
- Web dashboard running
- API with authentication
- Enterprise pricing defined

---

## Anti-Goals (What NOT to Build)
- No cloud hosting (keep it local-first)
- No database requirement (file-based only)
- No enterprise SSO for v1.0
- No real-time streaming validation

---

## Risks & Mitigations

| Risk | Probability | Impact | Mitigation |
|------|------------|--------|------------|
| Low user interest | Medium | High | Measure adoption signals (downloads, issues, stars); pivot if needed |
| Competition | High | Medium | Focus on ML-specific features |
| Technical debt | High | Medium | 60% test coverage enforced in CI (currently 95%) |
| Scope creep | High | High | Strict phase gates |

---

## Resources Required
- Python 3.10+
- pytest, pytest-cov
- GitHub Actions (free tier)
- PyPI account (free)

---

## Next Step
**Immediate**: Phase 5 distribution
- Merge the current branch (cleanup + drift upgrades + CI) into `main`
- Let release-please publish the next version, verify the PyPI workflow
- Gather real adoption signals (downloads, GitHub issues/stars, user feedback)
- Prepare community launch once the release is live

### Challenge-driven validation track
See [`challenges/README.md`](challenges/README.md) — prove DataLint on known complex
data problems while building it, and turn each challenge into evidence, a product
gap, and a public artifact.
- L1 Titanic: DONE (7/7 injected bugs, 0 false positives)
- L2 Berlin Open Data: audit + dashboard done (`challenges/berlin-open-data/`),
  submission draft ready — send before 2027-01-15; gaps #14/#15 filed
- Sourcing: [`challenges/SOURCING.md`](challenges/SOURCING.md) + live board
  [`challenges/WATCHLIST.md`](challenges/WATCHLIST.md) — pick the top-scored
  candidate (≥14/20, ≥7 days left), not a fixed dataset
- L5 live competitions: Zindi, Kaggle (Playground/community), DrivenData, open-data
  hackathons (Berlin Open Data, data-dz, Open Data for Cities)
- L6 DataLint Challenge: own reproducible injected-bug benchmark + leaderboard

