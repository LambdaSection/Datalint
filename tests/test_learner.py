import json

import numpy as np
import pandas as pd
import pytest

from datalint.engine.learner import DataProfile, RuleLearner


@pytest.fixture
def clean_df():
    rng = np.random.default_rng(42)
    n = 120
    age = rng.normal(35, 8, n).round(1)
    income = age * 1500 + rng.normal(0, 3000, n)
    return pd.DataFrame({
        "age": age,
        "income": income,
        "category": rng.choice(["A", "B", "C"], n),
    })


@pytest.fixture
def profile(clean_df):
    return RuleLearner().learn_from_clean_data(clean_df)


class TestLearnProfile:
    def test_profile_structure(self, clean_df, profile):
        assert profile.sample_size == len(clean_df)
        assert profile.version == 1
        age = profile.column_profiles["age"]
        assert age["type"] == "numeric"
        assert age["missing_ratio"] == 0.0
        assert "outlier_bounds" in age
        assert age["std"] > 0

        cat = profile.column_profiles["category"]
        assert cat["type"] == "categorical"
        assert cat["categories"] == ["A", "B", "C"]
        assert set(cat["most_common"]) == {"A", "B", "C"}

    def test_correlations_detected(self, profile):
        assert len(profile.correlations) >= 1
        pairs = {frozenset(k) for k in profile.correlations}
        assert frozenset(("age", "income")) in pairs

    def test_constant_numeric_column_has_zero_std(self):
        df = pd.DataFrame({"x": [5, 5, 5, 5]})
        p = RuleLearner().learn_from_clean_data(df)
        assert p.column_profiles["x"]["std"] == 0.0

    def test_single_row_column_has_zero_std(self):
        df = pd.DataFrame({"x": [5.0]})
        p = RuleLearner().learn_from_clean_data(df)
        assert p.column_profiles["x"]["std"] == 0.0

    def test_empty_column_profile(self):
        df = pd.DataFrame({"x": [None, None, None], "y": [1, 2, 3]})
        p = RuleLearner().learn_from_clean_data(df)
        assert p.column_profiles["x"]["type"] == "empty"
        assert p.column_profiles["x"]["missing_ratio"] == 1.0

    def test_high_cardinality_categorical_not_fully_stored(self):
        df = pd.DataFrame({"id": [f"id-{i}" for i in range(60)]})
        p = RuleLearner().learn_from_clean_data(df)
        assert p.column_profiles["id"]["type"] == "categorical"
        assert p.column_profiles["id"]["categories"] is None

    def test_constant_numeric_correlation_skipped(self):
        df = pd.DataFrame({"a": [1, 1, 1], "b": [1.0, 2.0, 3.0]})
        p = RuleLearner().learn_from_clean_data(df)
        assert p.correlations == {}

    def test_bool_column_is_categorical(self):
        df = pd.DataFrame({"flag": [True, False, True]})
        p = RuleLearner().learn_from_clean_data(df)
        assert p.column_profiles["flag"]["type"] == "categorical"


class TestProfileSerialization:
    def test_roundtrip(self, profile):
        restored = DataProfile.from_dict(json.loads(json.dumps(profile.to_dict())))
        assert restored.sample_size == profile.sample_size
        assert restored.column_profiles == profile.column_profiles
        assert restored.correlations == profile.correlations

    def test_from_dict_rejects_invalid_payload(self):
        with pytest.raises(ValueError):
            DataProfile.from_dict({"foo": "bar"})


class TestValidateAgainstProfile:
    def test_clean_batch_passes(self, clean_df, profile):
        results = RuleLearner().validate_against_profile(clean_df, profile)
        assert results["passed"] is True
        assert results["overall_score"] == 1.0
        assert results["anomalies"] == []
        assert results["missing_columns"] == []
        assert results["extra_columns"] == []

    def test_small_holdout_passes(self, clean_df, profile):
        holdout = clean_df.sample(frac=0.25, random_state=7)
        results = RuleLearner().validate_against_profile(holdout, profile)
        assert results["passed"] is True
        assert results["anomalies"] == []

    def test_unknown_category_fails(self, clean_df, profile):
        drifted = clean_df.copy()
        drifted.loc[drifted.index[0], "category"] = "NEW"
        results = RuleLearner().validate_against_profile(drifted, profile)
        assert results["passed"] is False
        assert any("unknown categories" in a for a in results["anomalies"])

    def test_missing_ratio_drift_fails(self, clean_df, profile):
        drifted = clean_df.copy()
        drifted.loc[drifted.index[:30], "age"] = np.nan
        results = RuleLearner().validate_against_profile(drifted, profile)
        assert results["passed"] is False
        assert any("missing ratio increased" in a for a in results["anomalies"])

    def test_out_of_range_and_outliers_fail(self, clean_df, profile):
        drifted = clean_df.copy()
        drifted.loc[drifted.index[0], "income"] = 10_000_000
        results = RuleLearner().validate_against_profile(drifted, profile)
        assert results["passed"] is False
        issues = results["column_results"]["income"]["issues"]
        assert any("outside the learned range" in issue for issue in issues)
        assert any("mean shifted" in issue for issue in issues)

    def test_mean_shift_within_range_fails(self, clean_df, profile):
        drifted = clean_df.copy()
        drifted["age"] = drifted["age"] + 10
        results = RuleLearner().validate_against_profile(drifted, profile)
        issues = results["column_results"]["age"]["issues"]
        assert any("mean shifted" in issue for issue in issues)

    def test_missing_column_fails_schema(self, clean_df, profile):
        drifted = clean_df.drop(columns=["category"])
        results = RuleLearner().validate_against_profile(drifted, profile)
        assert results["passed"] is False
        assert results["missing_columns"] == ["category"]
        assert any("missing from new data" in a for a in results["anomalies"])

    def test_extra_column_reported(self, clean_df, profile):
        drifted = clean_df.copy()
        drifted["extra"] = 1
        results = RuleLearner().validate_against_profile(drifted, profile)
        assert results["extra_columns"] == ["extra"]
        assert results["passed"] is False
        assert any("unexpected column" in a for a in results["anomalies"])

    def test_numeric_type_mismatch_fails(self, clean_df, profile):
        drifted = clean_df.copy()
        drifted["age"] = drifted["age"].astype(str)
        results = RuleLearner().validate_against_profile(drifted, profile)
        assert results["passed"] is False
        issues = results["column_results"]["age"]["issues"]
        assert any("expected numeric type" in issue for issue in issues)

    def test_categorical_type_mismatch_fails(self, clean_df, profile):
        drifted = clean_df.copy()
        drifted["category"] = np.arange(len(drifted))
        results = RuleLearner().validate_against_profile(drifted, profile)
        assert results["passed"] is False
        issues = results["column_results"]["category"]["issues"]
        assert any("expected categorical type" in issue for issue in issues)

    def test_empty_column_profile_validation(self):
        train = pd.DataFrame({"x": [None, None], "y": [1, 2]})
        p = RuleLearner().learn_from_clean_data(train)
        same = RuleLearner().validate_against_profile(train, p)
        assert same["column_results"]["x"]["passed"] is True
        filled = pd.DataFrame({"x": [1.0, 2.0], "y": [1, 2]})
        results = RuleLearner().validate_against_profile(filled, p)
        issues = results["column_results"]["x"]["issues"]
        assert any("was empty in training data" in issue for issue in issues)

    def test_empty_new_dataset_fails(self, clean_df, profile):
        results = RuleLearner().validate_against_profile(
            clean_df.iloc[0:0], profile
        )
        assert results["passed"] is False
        assert any("0 rows" in a for a in results["anomalies"])

    def test_legacy_profile_without_categories(self, clean_df, profile):
        legacy = json.loads(json.dumps(profile.to_dict()))
        for col in legacy["column_profiles"].values():
            col.pop("categories", None)
            if col["type"] == "numeric":
                col.pop("missing_ratio", None)
        legacy_profile = DataProfile.from_dict(legacy)
        results = RuleLearner().validate_against_profile(clean_df, legacy_profile)
        assert results["passed"] is True

        drifted = clean_df.copy()
        drifted["category"] = "NEW"
        results = RuleLearner().validate_against_profile(drifted, legacy_profile)
        assert results["passed"] is False

    def test_high_cardinality_category_check_skipped(self):
        train = pd.DataFrame({"id": [f"id-{i}" for i in range(60)]})
        learner = RuleLearner()
        p = learner.learn_from_clean_data(train)
        new = pd.DataFrame({"id": ["totally-new"]})
        results = learner.validate_against_profile(new, p)
        assert results["column_results"]["id"]["passed"] is True

    def test_constant_numeric_profile_tolerance(self):
        train = pd.DataFrame({"x": [5.0, 5.0, 5.0]})
        learner = RuleLearner()
        p = learner.learn_from_clean_data(train)
        ok = learner.validate_against_profile(pd.DataFrame({"x": [5.0, 5.0]}), p)
        assert ok["passed"] is True
        bad = learner.validate_against_profile(pd.DataFrame({"x": [9.0, 9.0]}), p)
        assert bad["passed"] is False

    def test_unsupported_profile_type(self):
        learner = RuleLearner()
        profile = DataProfile(
            column_profiles={"x": {"type": "future"}},
            correlations={},
            sample_size=1,
        )
        results = learner.validate_against_profile(pd.DataFrame({"x": [1]}), profile)
        assert any("unsupported profile type" in a for a in results["anomalies"])

    def test_unknown_category_threshold(self, clean_df):
        learner = RuleLearner(unknown_category_threshold=0.5)
        p = learner.learn_from_clean_data(clean_df)
        drifted = clean_df.copy()
        drifted.loc[drifted.index[0], "category"] = "NEW"
        results = learner.validate_against_profile(drifted, p)
        assert results["column_results"]["category"]["passed"] is True

    def test_all_missing_numeric_in_new_batch(self, clean_df, profile):
        drifted = clean_df.copy()
        drifted["age"] = np.nan
        results = RuleLearner().validate_against_profile(drifted, profile)
        assert results["passed"] is False
        issues = results["column_results"]["age"]["issues"]
        assert any("missing ratio increased" in issue for issue in issues)

    def test_outlier_ratio_adapts_to_training_distribution(self):
        # Skewed column: ~10% natural outliers in training data.
        base = list(range(18)) * 5  # 90 values in [0, 17]
        train = pd.DataFrame({"x": base + [100] * 10})
        learner = RuleLearner()
        p = learner.learn_from_clean_data(train)
        assert p.column_profiles["x"]["outlier_ratio"] == pytest.approx(0.10)
        holdout = pd.DataFrame({"x": base[:45] + [100] * 5})
        results = learner.validate_against_profile(holdout, p)
        assert results["column_results"]["x"]["passed"] is True

        # Sudden excess of outliers is still caught.
        bad = pd.DataFrame({"x": [1.0] * 10 + [100.0] * 15})
        results = learner.validate_against_profile(bad, p)
        assert results["column_results"]["x"]["passed"] is False
        issues = results["column_results"]["x"]["issues"]
        assert any("high outlier ratio" in issue for issue in issues)

    def test_legacy_profile_uses_five_percent_outlier_threshold(self):
        base = list(range(18)) * 5
        train = pd.DataFrame({"x": base + [100] * 10})
        learner = RuleLearner()
        p = learner.learn_from_clean_data(train)
        p.column_profiles["x"].pop("outlier_ratio")
        holdout = pd.DataFrame({"x": base[:45] + [100] * 5})
        results = learner.validate_against_profile(holdout, p)
        issues = results["column_results"]["x"]["issues"]
        assert any("high outlier ratio" in issue for issue in issues)
