"""Rule learning: build a statistical profile from clean data and validate new batches against it."""

import json
import math
from dataclasses import dataclass
from typing import Dict, List, Optional

import numpy as np
import pandas as pd


@dataclass
class DataProfile:
    """Statistical profile of a clean dataset."""

    column_profiles: Dict[str, dict]
    correlations: Dict[tuple, float]
    sample_size: int
    version: int = 1

    def to_dict(self) -> dict:
        return {
            "version": self.version,
            "column_profiles": self.column_profiles,
            "correlations": {
                json.dumps([k[0], k[1]]): v for k, v in self.correlations.items()
            },
            "sample_size": self.sample_size,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "DataProfile":
        """Deserialize from dictionary."""
        if not isinstance(d, dict) or "column_profiles" not in d:
            raise ValueError("Invalid profile: missing 'column_profiles'")
        correlations = {
            tuple(json.loads(k)): v for k, v in d.get("correlations", {}).items()
        }
        return cls(
            column_profiles=d["column_profiles"],
            correlations=correlations,
            sample_size=int(d.get("sample_size", 0)),
            version=int(d.get("version", 1)),
        )


class RuleLearner:
    """Learns validation rules from clean datasets."""

    MAX_STORED_CATEGORIES = 50

    def __init__(self, unknown_category_threshold: float = 0.0):
        """
        Args:
            unknown_category_threshold: Fraction of unseen categories tolerated
                in categorical columns (default 0.0: any unseen value fails).
        """
        self.unknown_category_threshold = unknown_category_threshold

    def learn_from_clean_data(self, df: pd.DataFrame) -> DataProfile:
        """
        Analyze clean dataset to create statistical profile.

        Reference: Automated data profiling techniques
        "Data Profiling" by Olson (2003)
        """
        profiles = {}

        for col in df.columns:
            series = df[col]
            clean_series = series.dropna()
            if clean_series.empty:
                profiles[col] = {
                    "type": "empty",
                    "missing_ratio": float(series.isnull().mean()) if len(series) else 0.0,
                }
            elif pd.api.types.is_numeric_dtype(series) and not pd.api.types.is_bool_dtype(series):
                profiles[col] = self._learn_numeric_profile(series)
            else:
                profiles[col] = self._learn_categorical_profile(series)

        # Learn correlation patterns
        numeric_df = df.select_dtypes(include=[np.number])
        numeric_df = numeric_df.loc[:, ~numeric_df.columns.duplicated()]
        correlations = {}
        if len(numeric_df.columns) > 1:
            corr_matrix = numeric_df.corr()
            for i in range(len(corr_matrix.columns)):
                for j in range(i + 1, len(corr_matrix.columns)):
                    corr_val = corr_matrix.iloc[i, j]
                    if pd.notna(corr_val) and abs(float(corr_val)) > 0.3:
                        correlations[
                            (corr_matrix.columns[i], corr_matrix.columns[j])
                        ] = float(corr_val)

        return DataProfile(
            column_profiles=profiles, correlations=correlations, sample_size=len(df)
        )

    def _learn_numeric_profile(self, series: pd.Series) -> dict:
        """Learn statistical profile for numeric column."""
        clean_series = series.dropna()
        std = float(clean_series.std()) if len(clean_series) > 1 else 0.0
        if not math.isfinite(std):
            std = 0.0
        quartiles = clean_series.quantile([0.25, 0.5, 0.75]).to_dict()
        outlier_bounds = [
            float(b) for b in self._calculate_outlier_bounds(clean_series)
        ]
        return {
            "type": "numeric",
            "missing_ratio": float(series.isnull().mean()),
            "mean": float(clean_series.mean()),
            "std": std,
            "min": float(clean_series.min()),
            "max": float(clean_series.max()),
            "quartiles": {str(k): float(v) for k, v in quartiles.items()},
            "outlier_bounds": outlier_bounds,
            "outlier_ratio": self._calculate_outlier_ratio(
                clean_series, {"outlier_bounds": outlier_bounds}
            ),
        }

    def _learn_categorical_profile(self, series: pd.Series) -> dict:
        """Learn profile for categorical column."""
        clean_series = series.dropna()
        value_counts = clean_series.value_counts()
        unique_count = int(clean_series.nunique())
        categories = None
        if unique_count <= self.MAX_STORED_CATEGORIES:
            categories = sorted(str(v) for v in clean_series.unique())
        return {
            "type": "categorical",
            "missing_ratio": float(series.isnull().mean()),
            "unique_count": unique_count,
            "most_common": {str(k): int(v) for k, v in value_counts.head(5).items()},
            "categories": categories,
        }

    def _calculate_outlier_bounds(self, series: pd.Series) -> tuple:
        """Calculate outlier bounds using IQR method."""
        Q1 = series.quantile(0.25)
        Q3 = series.quantile(0.75)
        IQR = Q3 - Q1
        return (Q1 - 1.5 * IQR, Q3 + 1.5 * IQR)

    def validate_against_profile(self, df: pd.DataFrame, profile: DataProfile) -> dict:
        """
        Validate new data against learned statistical profile.

        Reference: Statistical process control methods
        "Introduction to Statistical Quality Control" by Montgomery (2009)
        """
        results = {
            "overall_score": 0.0,
            "passed": False,
            "column_results": {},
            "anomalies": [],
            "missing_columns": [],
            "extra_columns": [],
            "record_count": int(len(df)),
        }

        total_checks = 0
        passed_checks = 0

        profile_cols = list(profile.column_profiles.keys())
        data_cols = list(df.columns)

        missing_columns = [col for col in profile_cols if col not in df.columns]
        extra_columns = [col for col in data_cols if col not in profile.column_profiles]
        results["missing_columns"] = missing_columns
        results["extra_columns"] = extra_columns

        for col in missing_columns:
            issue = f"Column '{col}': missing from new data (present in training profile)"
            results["column_results"][col] = {
                "checks_run": 1,
                "checks_passed": 0,
                "issues": [issue],
                "passed": False,
            }
            results["anomalies"].append(issue)
            total_checks += 1

        for col in extra_columns:
            issue = f"Column '{col}': unexpected column not present in training profile"
            results["column_results"][col] = {
                "checks_run": 1,
                "checks_passed": 0,
                "issues": [issue],
                "passed": False,
            }
            results["anomalies"].append(issue)
            total_checks += 1

        for col in data_cols:
            if col not in profile.column_profiles:
                continue
            col_profile = profile.column_profiles[col]
            col_result = self._validate_column(df[col], col_profile, col_name=col)
            results["column_results"][col] = col_result

            total_checks += col_result["checks_run"]
            passed_checks += col_result["checks_passed"]

            if not col_result["passed"]:
                results["anomalies"].extend(col_result["issues"])

        if len(df) == 0:
            results["anomalies"].append("New dataset has 0 rows")

        results["overall_score"] = (
            passed_checks / total_checks if total_checks > 0 else 0.0
        )
        # Strict drift gate: any anomaly (schema, type, range, distribution,
        # category or missing-ratio) fails validation. overall_score remains
        # available for reporting how many checks passed.
        results["passed"] = len(df) > 0 and len(results["anomalies"]) == 0

        return results

    def _validate_column(
        self, series: pd.Series, profile: dict, col_name: Optional[str] = None
    ) -> dict:
        """Validate single column against its profile."""
        prefix = f"Column '{col_name}': " if col_name else ""
        result = {"checks_run": 0, "checks_passed": 0, "issues": [], "passed": False}
        profile_type = profile.get("type")

        if profile_type == "empty":
            result["checks_run"] += 1
            non_null = int(series.notna().sum())
            if non_null > 0:
                result["issues"].append(
                    f"{prefix}column was empty in training data but now has "
                    f"{non_null} non-null values"
                )
            else:
                result["checks_passed"] += 1
            result["passed"] = result["checks_passed"] == result["checks_run"]
            return result

        if profile_type == "numeric":
            if not pd.api.types.is_numeric_dtype(series) or pd.api.types.is_bool_dtype(series):
                result["checks_run"] += 1
                result["issues"].append(
                    f"{prefix}expected numeric type, found {series.dtype}"
                )
                return result

            if "missing_ratio" in profile:
                result["checks_run"] += 1
                trained_missing = float(profile.get("missing_ratio", 0.0))
                actual_missing = float(series.isnull().mean()) if len(series) else 1.0
                allowed_missing = min(max(trained_missing + 0.05, 0.05), 1.0)
                if actual_missing <= allowed_missing:
                    result["checks_passed"] += 1
                else:
                    result["issues"].append(
                        f"{prefix}missing ratio increased from "
                        f"{trained_missing:.1%} to {actual_missing:.1%}"
                    )

            # Check distribution range
            result["checks_run"] += 1
            if self._check_distribution_similarity(series, profile):
                result["checks_passed"] += 1
            else:
                result["issues"].append(
                    f"{prefix}values fall outside the learned range "
                    f"[{profile['min']}, {profile['max']}]"
                )

            # Check mean shift (sample-size aware)
            result["checks_run"] += 1
            if self._check_mean_similarity(series, profile):
                result["checks_passed"] += 1
            else:
                result["issues"].append(
                    f"{prefix}mean shifted significantly from training data "
                    f"(expected ~{profile['mean']:.4g})"
                )

            # Check for outliers (threshold adapts to the training ratio)
            result["checks_run"] += 1
            if self._check_outlier_ratio(series, profile):
                result["checks_passed"] += 1
            else:
                outlier_ratio = self._calculate_outlier_ratio(series, profile)
                result["issues"].append(
                    f"{prefix}high outlier ratio: {outlier_ratio:.1%}"
                )

        elif profile_type == "categorical":
            if pd.api.types.is_numeric_dtype(series) and not pd.api.types.is_bool_dtype(series):
                result["checks_run"] += 1
                result["issues"].append(
                    f"{prefix}expected categorical type, found numeric {series.dtype}"
                )
                return result

            if "missing_ratio" in profile:
                result["checks_run"] += 1
                trained_missing = float(profile.get("missing_ratio", 0.0))
                actual_missing = float(series.isnull().mean()) if len(series) else 1.0
                allowed_missing = min(max(trained_missing + 0.05, 0.05), 1.0)
                if actual_missing <= allowed_missing:
                    result["checks_passed"] += 1
                else:
                    result["issues"].append(
                        f"{prefix}missing ratio increased from "
                        f"{trained_missing:.1%} to {actual_missing:.1%}"
                    )

            result["checks_run"] += 1
            category_issue = self._categorical_issue(series, profile)
            if category_issue is None:
                result["checks_passed"] += 1
            else:
                result["issues"].append(f"{prefix}{category_issue}")

        else:
            result["checks_run"] += 1
            result["issues"].append(
                f"{prefix}unsupported profile type '{profile_type}'"
            )

        result["passed"] = result["checks_passed"] == result["checks_run"]
        return result

    def _check_distribution_similarity(self, series: pd.Series, profile: dict) -> bool:
        """
        Check if numeric distribution is similar to training data.
        Uses a simple range check with tolerance.
        """
        clean_series = series.dropna()
        if len(clean_series) == 0:
            return False

        # Check if values are within expected range (with 20% tolerance)
        tolerance = 0.2
        expected_min = profile["min"]
        expected_max = profile["max"]
        range_size = expected_max - expected_min if expected_max != expected_min else 1

        actual_min = clean_series.min()
        actual_max = clean_series.max()

        lower_ok = actual_min >= expected_min - (range_size * tolerance)
        upper_ok = actual_max <= expected_max + (range_size * tolerance)

        return bool(lower_ok and upper_ok)

    def _check_mean_similarity(self, series: pd.Series, profile: dict) -> bool:
        """Check whether the batch mean is statistically close to training mean."""
        clean_series = series.dropna()
        if len(clean_series) == 0:
            return False

        trained_mean = float(profile["mean"])
        trained_std = float(profile.get("std", 0.0) or 0.0)
        actual_mean = float(clean_series.mean())

        if trained_std <= 0.0:
            expected_range = float(profile["max"]) - float(profile["min"])
            tolerance = max(expected_range * 0.2, abs(trained_mean) * 0.05, 1e-9)
            return abs(actual_mean - trained_mean) <= tolerance

        sample_tolerance = 3.0 * trained_std / math.sqrt(len(clean_series))
        tolerance = max(0.5 * trained_std, sample_tolerance)
        return abs(actual_mean - trained_mean) <= tolerance

    def _calculate_outlier_ratio(self, series: pd.Series, profile: dict) -> float:
        """
        Calculate ratio of values outside the learned outlier bounds.
        """
        clean_series = series.dropna()
        if len(clean_series) == 0:
            return 0.0

        lower_bound, upper_bound = profile["outlier_bounds"]
        outliers = clean_series[
            (clean_series < lower_bound) | (clean_series > upper_bound)
        ]
        return len(outliers) / len(clean_series)

    def _check_outlier_ratio(self, series: pd.Series, profile: dict) -> bool:
        """
        Check whether the batch outlier ratio is compatible with the ratio
        observed on the training data.

        Skewed real-world columns (e.g. fares, incomes) naturally have a
        non-zero outlier ratio; a hard-coded 5% threshold causes false alarms
        on legitimate holdout batches. For profiles without a learned ratio
        (legacy profiles) we fall back to the historical 5% threshold.
        """
        clean_series = series.dropna()
        if len(clean_series) == 0:
            return True

        actual_ratio = self._calculate_outlier_ratio(series, profile)
        if "outlier_ratio" in profile:
            expected = float(profile["outlier_ratio"])
            n = len(clean_series)
            variance = max(expected * (1.0 - expected), 1e-9)
            margin = max(0.02, 3.0 * math.sqrt(variance / n))
            allowed_ratio = expected + margin
        else:
            allowed_ratio = 0.05

        return actual_ratio <= allowed_ratio

    def _categorical_issue(self, series: pd.Series, profile: dict) -> Optional[str]:
        """Return an issue string if categorical values drift from the profile."""
        clean_series = series.dropna()
        if len(clean_series) == 0:
            return None

        if "categories" in profile and profile["categories"] is None:
            # High-cardinality column: storing every category is not practical,
            # skip the category-set check (missing ratio is still validated).
            return None

        if "categories" in profile:
            known_categories = set(profile["categories"])
            threshold = self.unknown_category_threshold
        else:
            # Legacy profiles only stored the top 5 categories.
            known_categories = set(profile.get("most_common", {}).keys())
            threshold = 0.1

        as_text = clean_series.astype(str)
        unknown_mask = ~as_text.isin(known_categories)
        unknown_ratio = float(unknown_mask.sum()) / len(clean_series)

        if unknown_ratio > threshold:
            examples = sorted(as_text[unknown_mask].unique().tolist())[:5]
            return (
                f"unknown categories in {unknown_ratio:.1%} of rows: {examples}"
            )
        return None

    def _check_categorical_similarity(self, series: pd.Series, profile: dict) -> bool:
        """
        Check if categorical values match expected categories.
        Returns False if >10% of values are new categories (or any unseen value
        for profiles that store the full category set).
        """
        return self._categorical_issue(series, profile) is None
