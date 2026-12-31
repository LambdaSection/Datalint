<p align="center">
  <img src="logo_v1.png" alt="DataLint Logo" width="400">
</p>

<h1 align="center">DataLint</h1>

<p align="center">
  <strong>Automated data validation for ML teams</strong><br>
  Find data quality issues before they break your models.
</p>

<p align="center">
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/python-3.10+-blue.svg" alt="Python 3.10+"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-yellow.svg" alt="License: MIT"></a>
  <a href="#installation"><img src="https://img.shields.io/badge/pip-datalint-green.svg" alt="pip install datalint"></a>
</p>

---

## Overview

DataLint learns from clean datasets to automatically validate new data and prevent ML training failures. It catches data quality issues — missing values, drift, outliers, type and schema changes — before they break your models.

### Key Features

| Feature | Description |
|---------|-------------|
| **Zero Configuration** | Works out of the box with sensible defaults |
| **ML-Focused** | Optimized specifically for model training data quality |
| **Learn from Data** | Automatically generates validation rules from clean datasets |
| **Schema Drift Detection** | Catches missing/extra columns, type changes, unseen categories, missing-ratio increases, mean shifts and outlier excesses |
| **CI/CD Ready** | Exit code 1 on failed checks or detected drift; JSON and HTML reports |

---

## Installation

```bash
pip install datalint
```

**Requirements**: Python 3.10+

---

## Quick Start

### Validate a Dataset

```bash
datalint validate mydata.csv
```

**Output:**
```
Loaded dataset: 10 rows x 3 columns

[*] DataLint Validation Report
========================================
Summary: 4 passed, 1 warnings, 0 failed

[PASS] Missing Values

[PASS] Data Types

[PASS] Outliers

[WARN] Correlations
  • 'age' and 'income' correlation: 0.990
  -> Consider removing redundant features or using PCA

[PASS] Constant Columns

Tip: Review warnings before training ML models
```

`validate` exits with code **1** when a check fails (use `--fail-on-warning` to also
fail on warnings). Log lines go to stderr, so `--format json` keeps stdout machine-readable.

### Learn from Clean Data

```bash
# Create a validation profile from your training data
datalint profile examples/training_data.csv --learn --output training_profile.json

# Validate new data against the learned profile (exit code 1 on drift)
datalint profile new_data.csv --profile training_profile.json
```

The profile validation catches:
- missing or unexpected columns (schema drift)
- column type changes (e.g. numeric column arriving as text)
- missing-ratio increases
- values outside the learned range, mean shifts and excess outliers
- unseen categories in low-cardinality categorical columns

### Export for CI/CD

```bash
datalint validate data.csv --format json --output results.json
datalint validate data.csv --format html --output report.html
datalint profile batch.csv --profile training_profile.json --format json --output drift.json
```

### GitHub Actions

A ready-to-copy workflow is provided in
[`examples/github-actions-validate.yml`](examples/github-actions-validate.yml). It learns
a profile from your reference dataset, validates an incoming batch against it, and uploads
the JSON/HTML reports. Failed checks or drift fail the job with exit code 1.

---

## What It Checks

DataLint performs five core validation checks:

### 1. Missing Values
Identifies columns with excessive null values that will crash or degrade ML models.

```python
# Example: 43% missing values in 'age' column
# Recommendation: Impute or remove before training
```

### 2. Data Type Consistency
Detects mixed types (e.g., numbers and text in the same column) that cause parsing errors.

```python
# Example: price column has [10.99, 25.50, 'FREE', 15.00]
# Recommendation: Convert to consistent type
```

### 3. Outlier Detection
Uses the IQR (Interquartile Range) method to find statistical anomalies that can dominate model training.

```python
# Example: salary column has values [50k, 55k, 48k, 5M]
# Recommendation: Investigate or cap extreme values
```

### 4. High Correlations
Finds feature pairs with >95% correlation that provide redundant information.

```python
# Example: height_cm and height_inches are 100% correlated
# Recommendation: Remove one redundant feature
```

### 5. Constant Columns
Detects columns with zero variance that provide no predictive information.

```python
# Example: 'country' column is 'USA' for all rows
# Recommendation: Remove before training
```

---

## Comparison with Other Tools

| Feature | DataLint | Great Expectations | Pandera | Deequ |
|---------|----------|-------------------|---------|-------|
| Zero config | Yes | No (YAML required) | No (schema required) | No |
| Auto-learn rules | Yes | No | No | Partial |
| ML-focused | Yes | General | General | General |
| Setup time | 5 minutes | Hours/Days | Hours | Hours |
| Pricing | Free | Free | Free | Free (AWS) |

---

## Architecture

```
datalint/
├── cli.py              # Command-line interface
├── __main__.py         # python -m datalint entry point
├── engine/
│   ├── base.py         # ValidationResult, BaseValidator, ValidationRunner, Formatter
│   ├── validators.py   # Core validation checks
│   ├── learner.py      # Rule learning from clean data
│   ├── fixers.py       # Auto-fix helpers for the DataAgent
│   ├── agent.py        # Iterative validate/fix loop
│   └── profiler.py     # Statistical profiling compatibility exports
└── utils/
    ├── io.py           # File loading (CSV, Excel, Parquet)
    └── reporting.py    # Output formatter (text, JSON, HTML)
```

### Architecture Diagrams

#### Class Diagram
*Shows the class hierarchy and relationships*

```mermaid
classDiagram
    class BaseValidator {
        <<abstract>>
        +String name*
        +ValidationResult validate(DataFrame df)*
        +String __repr__()
    }

    class Formatter {
        <<abstract>>
        +String format(List~ValidationResult~ results)*
    }

    class ValidationResult {
        +String name
        +String status
        +String message
        +List issues
        +List recommendations
        +Dict details
        +Boolean passed
        +Dict to_dict()
    }

    class ValidationRunner {
        -List~BaseValidator~ validators
        +ValidationRunner(List~BaseValidator~ validators)
        +void add_validator(BaseValidator validator)
        +List~ValidationResult~ run(DataFrame df)
        +Dict~String,ValidationResult~ run_dict(DataFrame df)
    }

    class ConcreteValidator {
        +String name
        +ValidationResult validate(DataFrame df)
    }

    class ConcreteFormatter {
        +String format(List~ValidationResult~ results)
    }

    BaseValidator <|.. ConcreteValidator : implements
    Formatter <|.. ConcreteFormatter : implements
    ValidationRunner --> BaseValidator : uses
    BaseValidator --> ValidationResult : returns
    ConcreteValidator --> ValidationResult : returns

```

#### Interface Diagram
*Shows key interfaces and abstraction contracts*

```mermaid
classDiagram
    class BaseValidator {
        <<abstract>>
        +name: str*
        +validate(df: DataFrame): ValidationResult*
    }

    class Formatter {
        <<abstract>>
        +format(results: List[ValidationResult]): str*
    }

    class ValidationResult {
        +name: str
        +status: Literal['passed', 'warning', 'failed']
        +message: str
        +issues: List
        +recommendations: List
        +details: Dict
        +passed: bool
        +to_dict(): Dict
    }

    class ValidationRunner {
        -validators: List[BaseValidator]
        +__init__(validators=None)
        +add_validator(validator: BaseValidator)
        +run(df: DataFrame): List[ValidationResult]
        +run_dict(df: DataFrame): Dict[str, ValidationResult]
    }

    BaseValidator <|.. ConcreteValidator : implements
    Formatter <|.. ConcreteFormatter : implements
    ValidationRunner --> BaseValidator : uses
    BaseValidator --> ValidationResult : returns

```

#### Component Diagram
*Illustrates high-level software components*

```mermaid
graph TD
    CLI[Command Line Interface]
    ENG[Core Validation Engine] 
    UTI[Utility Functions]

    CLI --> ENG
    CLI --> UTI
    ENG --> UTI

```

#### Deployment Diagram
*Shows how the system is deployed*

```mermaid
graph TD
    subgraph Local[Local Machine]
        Python[Python Environment]
        DataLint[DataLint Package]
    end
    Data[Data Files]
    Reports[Output Reports]

    DataLint --> Data
    DataLint --> Reports
    Python --> DataLint

```

#### Sequence Diagram
*Displays the validation workflow sequence*

```mermaid
sequenceDiagram
    participant U as User
    participant C as CLI
    participant V as ValidationRunner
    participant B as BaseValidator
    participant D as DataFrame

    U->>C: datalint validate file.csv
    C->>V: run(df)
    loop for each validator
        V->>B: validate(df)
        B->>D: analyze data
        D-->>B: return analysis
        B-->>V: ValidationResult
    end
    V-->>C: results list
    C-->>U: formatted output

```

#### Activity Diagram
*Shows the validation pipeline activities*

```mermaid
flowchart TD
    Start([Start])
    Run[User runs datalint validate]
    Parse[Parse command line arguments]
    Load[Load data file]
    Check{File loaded successfully?}
    Init[Initialize ValidationRunner]
    Validate[Run all validators]
    CheckResult{Validation passed?}
    Success[Generate success report]
    Fail[Generate failure report]
    Recomm[Show recommendations]
    Error[Show error message]
    Exit([Exit])

    Start --> Run
    Run --> Parse
    Parse --> Load
    Load --> Check
    Check -->|Yes| Init
    Init --> Validate
    Validate --> CheckResult
    CheckResult -->|Yes| Success
    CheckResult -->|No| Fail
    Fail --> Recomm
    Success --> Exit
    Recomm --> Exit
    Check -->|No| Error
    Error --> Exit

```

#### Use Case Diagram
*Illustrates user interactions with the system*

```mermaid
flowchart LR
    DS([Data Scientist])
    MLE([ML Engineer])
    DevOps([DevOps Engineer])

    UC1[Validate Dataset]
    UC2[Learn from Clean Data]
    UC3[Profile Data Quality]
    UC4[Generate Reports]
    UC5[CI/CD Integration]

    DS --> UC1
    DS --> UC2
    MLE --> UC3
    DevOps --> UC5
    UC1 --> UC4
    UC2 --> UC4
    UC3 --> UC4

```


---

## Real-World Validation

DataLint is dogfooded on the public Titanic dataset (891 rows) with a reproducible script:

```bash
python examples/dogfood_real_data.py
```

Result (2026-12-30): **7/7 injected production data bugs detected** (missing values,
unseen category, extreme outlier, mean shift, missing column, extra column, wrong type)
with **0 false alarms** on a clean held-out batch. Full methodology and limitations:
[`docs/DOGFOOD_REPORT.md`](docs/DOGFOOD_REPORT.md).

## Proof Track: Challenges (Credibility Acceleration)

DataLint follows a **Credibility Acceleration** strategy: public, reproducible proof on
real datasets and challenges instead of interviews.

- Challenge framework, protocol and outputs: [`challenges/README.md`](challenges/README.md)
- Sourcing and scoring rubric: [`challenges/SOURCING.md`](challenges/SOURCING.md)
- Live candidate board: [`challenges/WATCHLIST.md`](challenges/WATCHLIST.md)
- Challenge report template: [`challenges/TEMPLATE.md`](challenges/TEMPLATE.md)
- Real-world dogfooding evidence: [`docs/DOGFOOD_REPORT.md`](docs/DOGFOOD_REPORT.md)
- Full documentation index: [`docs/README.md`](docs/README.md)

## Roadmap

- [x] **Phase 1**: Core validation engine with CLI
- [x] **Phase 2**: Learning system (profile command with `--learn` and `--profile`)
- [x] **Phase 3**: Validation — real-world dogfooding + Credibility Acceleration strategy (see `challenges/`)
- [x] **Phase 4**: HTML reports + JSON export + GitHub Actions example + CI-enforced test coverage
- [ ] **Phase 5**: Distribution & launch — automated releases via release-please (see [`CHANGELOG.md`](CHANGELOG.md)), PyPI trusted publishing live (OIDC), challenge proof track; adoption signals pending
- [ ] **Phase 6**: Web dashboard + team collaboration + API

---

## Contributing

DataLint is in active development. We welcome contributions:

- **Bug Reports**: Open an issue with reproduction steps
- **Feature Requests**: Describe your use case
- **Pull Requests**: Open a PR with tests and updated documentation
- **Feedback**: Share your experience using DataLint

---

## License

MIT License - see [LICENSE](LICENSE) for details.

---

<p align="center">
  <strong>DataLint</strong> - Because good models start with good data.
</p>

<!-- kuro-docs:start -->
## Project snapshot â€” auto-synced

- **Description** : Automated data validation for ML teams
- **Version** : `0.3.2` (`pyproject.toml`)
- **Stack** : Python
- **Commandes** : `pytest` Â· `pip install -e .`
- **Docs** : [docs/README.md](docs/README.md) Â· [CHANGELOG.md](CHANGELOG.md)
- **DerniÃ¨re release** : `v0.3.2` (2026-12-30)
- **Dernier changement** : docs: mark PyPI trusted publishing live in README and roadmap (2026-12-30)

<!-- kuro-docs:end -->
