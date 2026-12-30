"""
Real-world dogfooding evaluation for DataLint.

Downloads the public Titanic dataset (891 rows, a classic messy ML dataset),
then evaluates two things:

1. ``datalint validate`` default checks on the raw dataset (known data quality
   problems: heavy missing values, outliers, ...).
2. The learn-profile -> validate-batch workflow:
   - learn a profile on a clean training split;
   - verify a clean held-out split produces NO false alarms;
   - inject realistic production data bugs one at a time and check that
     DataLint flags every one of them.

Usage:
    python examples/dogfood_real_data.py
    python examples/dogfood_real_data.py --json

The dataset is cached in examples/.cache/titanic.csv (git-ignored).
"""

import argparse
import hashlib
import json
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

from datalint.engine.base import ValidationRunner
from datalint.engine.learner import RuleLearner
from datalint.engine.validators import get_default_validators

DATASET_URL = (
    "https://raw.githubusercontent.com/datasciencedojo/datasets/master/titanic.csv"
)
FEATURES = [
    "PassengerId", "Survived", "Pclass", "Sex", "Age",
    "SibSp", "Parch", "Fare", "Embarked",
]


def download_dataset(cache_dir: Path) -> Path:
    cache_dir.mkdir(parents=True, exist_ok=True)
    path = cache_dir / "titanic.csv"
    if not path.exists():
        if not DATASET_URL.startswith("https://"):
            raise ValueError("Dataset URL must use HTTPS")
        print(f"Downloading {DATASET_URL} ...")
        urllib.request.urlretrieve(DATASET_URL, path)  # nosec B310 - constant HTTPS URL
    return path


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def evaluate_raw_dataset(df: pd.DataFrame) -> dict:
    results = ValidationRunner(get_default_validators()).run(df)
    return {
        "rows": int(len(df)),
        "columns": int(len(df.columns)),
        "summary": {
            "passed": sum(1 for r in results if r.status == "passed"),
            "warnings": sum(1 for r in results if r.status == "warning"),
            "failed": sum(1 for r in results if r.status == "failed"),
        },
        "checks": {
            r.name: {
                "status": r.status,
                "message": r.message,
                "issues": r.issues,
            }
            for r in results
        },
    }


def make_corruptions(holdout: pd.DataFrame) -> list[tuple[str, pd.DataFrame]]:
    """Build realistic production batch failures (one injected bug each)."""
    cases: list[tuple[str, pd.DataFrame]] = []

    # 1. Missing values appeared in a numeric column (20% of rows)
    df = holdout.copy()
    df.loc[df.index[: max(1, len(df) // 5)], "Age"] = np.nan
    cases.append(("age_missing_20pct", df))

    # 2. A new unseen category appeared in a categorical column
    df = holdout.copy()
    df.loc[df.index[:3], "Sex"] = "unknown"
    cases.append(("sex_unseen_category", df))

    # 3. One extreme outlier in a numeric column
    df = holdout.copy()
    df.loc[df.index[0], "Fare"] = 5000.0
    cases.append(("fare_extreme_outlier", df))

    # 4. Mean shift while values stay inside the trained range
    df = holdout.copy()
    df["Age"] = df["Age"] + 12.0
    cases.append(("age_mean_shift_plus12", df))

    # 5. Schema drift: a required column disappeared
    df = holdout.drop(columns=["Embarked"])
    cases.append(("missing_column_embarked", df))

    # 6. Schema drift: unexpected new column
    df = holdout.copy()
    df["promo_code"] = "NEW"
    cases.append(("extra_column_promo_code", df))

    # 7. Type drift: numeric column arrives as text
    df = holdout.copy()
    df["Age"] = df["Age"].astype(str)
    cases.append(("age_wrong_type_text", df))

    return cases


def evaluate_profile_workflow(df: pd.DataFrame) -> dict:
    clean = df[FEATURES].dropna(subset=["Age", "Embarked"]).reset_index(drop=True)
    rng = np.random.default_rng(42)
    perm = rng.permutation(len(clean))
    split = int(len(clean) * 0.7)
    train = clean.iloc[perm[:split]].reset_index(drop=True)
    holdout = clean.iloc[perm[split:]].reset_index(drop=True)

    learner = RuleLearner()
    profile = learner.learn_from_clean_data(train)

    baseline = learner.validate_against_profile(holdout, profile)

    detections = []
    for name, corrupted in make_corruptions(holdout):
        result = learner.validate_against_profile(corrupted, profile)
        detections.append({
            "case": name,
            "detected": not result["passed"],
            "anomalies": result["anomalies"],
        })

    return {
        "clean_rows": int(len(clean)),
        "train_rows": int(len(train)),
        "holdout_rows": int(len(holdout)),
        "clean_holdout": {
            "passed": baseline["passed"],
            "overall_score": round(float(baseline["overall_score"]), 4),
            "anomalies": baseline["anomalies"],
        },
        "injected_cases": detections,
        "detected_count": sum(1 for d in detections if d["detected"]),
        "injected_count": len(detections),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true", help="print JSON only")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent
    dataset_path = download_dataset(root / ".cache")
    df = pd.read_csv(dataset_path)

    report = {
        "dataset": {
            "url": DATASET_URL,
            "sha256": sha256(dataset_path),
            "rows": int(len(df)),
            "columns": int(len(df.columns)),
        },
        "raw_validation": evaluate_raw_dataset(df),
        "profile_workflow": evaluate_profile_workflow(df),
    }

    if args.json:
        print(json.dumps(report, indent=2, default=str))
        return

    print("=" * 70)
    print("DataLint real-world dogfooding (Titanic dataset)")
    print("=" * 70)
    print(f"Dataset: {report['dataset']['rows']} rows x {report['dataset']['columns']} columns")
    print(f"SHA256: {report['dataset']['sha256'][:16]}...")

    raw = report["raw_validation"]
    print("\n[1] datalint validate on raw dataset")
    print(f"    {raw['summary']}")
    for name, check in raw["checks"].items():
        print(f"    {name}: {check['status']} - {check['message']}")
        for issue in check["issues"]:
            print(f"        - {issue}")

    pw = report["profile_workflow"]
    print("\n[2] profile workflow")
    print(
        f"    clean={pw['clean_rows']} train={pw['train_rows']} "
        f"holdout={pw['holdout_rows']}"
    )
    clean_res = pw["clean_holdout"]
    print(
        f"    clean holdout: passed={clean_res['passed']} "
        f"score={clean_res['overall_score']:.1%} anomalies={len(clean_res['anomalies'])}"
    )
    for case in pw["injected_cases"]:
        status = "DETECTED" if case["detected"] else "MISSED"
        print(f"    {status}: {case['case']} ({len(case['anomalies'])} anomalies)")
        for anomaly in case["anomalies"][:2]:
            print(f"        - {anomaly}")
    print(
        f"\nResult: {pw['detected_count']}/{pw['injected_count']} injected bugs detected"
    )


if __name__ == "__main__":
    main()
