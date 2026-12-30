# Challenge Report: <name>

| Field | Value |
| --- | --- |
| Status | DONE / IN PROGRESS / BLOCKED |
| Date | YYYY-MM-DD |
| Platform / source | URL |
| License / terms | |
| Dataset hash (SHA256) | |
| Shape | rows × columns |
| DataLint version | `pip show datalint` |
| Operator | |

## Why this challenge

One paragraph: what data-quality problem this dataset is known for and what the
challenge proves about DataLint.

## Protocol

Reproducible steps: how the data was obtained, splits, how the package was installed,
commands run, how clean holdout was built, which bugs were injected or already known.

```bash
# commands used (reproducible)
```

## Results

### Baseline — `datalint validate`

| Check | Status | Finding |
| --- | --- | --- |
| missing_values | | |
| data_types | | |
| outliers | | |
| correlations | | |
| constant_columns | | |

### Profile / drift — `profile --learn` then `profile --profile`

| Scenario | Expected | Result |
| --- | --- | --- |
| Clean holdout | PASS | |
| <injected/real bug 1> | FAIL | |
| <injected/real bug 2> | FAIL | |

**Score:** X/Y bugs detected, Z false positives on clean holdout.

### Performance

| Metric | Value |
| --- | --- |
| Runtime | |
| Peak memory | |
| Rows / columns | |

## Product gaps found

| Gap | Issue | Fix / test | Status |
| --- | --- | --- | --- |
| | | | |

## Public artifacts

- Report / notebook / blog post / issue links

## Verdict

- **Technical:** what is proven (or not).
- **Market / adoption:** what remains unproven (unless tracked elsewhere).
- **Next step:** next challenge or feature.
