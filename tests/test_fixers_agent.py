import numpy as np
import pandas as pd

from datalint.engine.agent import DataAgent
from datalint.engine.base import ValidationResult, ValidationRunner
from datalint.engine.fixers import (
    DropMissingRowsFixer,
    FillMissingMeanFixer,
    RemoveOutliersFixer,
)
from datalint.engine.profiler import DataProfile, RuleLearner
from datalint.engine.validators import (
    ConstantColumnValidator,
    MissingValuesValidator,
    OutlierValidator,
)


def test_profiler_module_reexports():
    assert DataProfile is not None
    assert RuleLearner is not None


def test_drop_missing_rows_fixer():
    df = pd.DataFrame({"a": [1, None, 3], "b": ["x", "y", None]})
    result = MissingValuesValidator(threshold=0.1).validate(df)
    fixer = DropMissingRowsFixer()
    assert fixer.can_fix(result) is True
    cleaned = fixer.apply(df, result)
    assert len(cleaned) == 1
    assert cleaned.iloc[0]["a"] == 1


def test_drop_missing_rows_fixer_without_details():
    df = pd.DataFrame({"a": [1, None]})
    result = ValidationResult(name="missing_values", status="failed")
    cleaned = DropMissingRowsFixer().apply(df, result)
    assert len(cleaned) == 1


def test_fill_missing_mean_fixer_handles_numeric_and_categorical():
    df = pd.DataFrame({
        "age": [10.0, np.nan, 30.0],
        "cat": ["A", None, "A"],
        "other": [1.0, 2.0, 3.0],
    })
    result = ValidationResult(
        name="missing_values",
        status="failed",
        details={"missing_ratios": {"age": 1 / 3, "cat": 1 / 3, "missing_col": 1.0}},
    )
    fixer = FillMissingMeanFixer()
    assert fixer.can_fix(result) is True
    cleaned = fixer.apply(df, result)
    assert cleaned["age"].iloc[1] == 20.0
    assert cleaned["cat"].iloc[1] == "A"
    assert "missing_col" not in cleaned.columns


def test_fill_missing_mean_fixer_skips_all_nan_numeric():
    df = pd.DataFrame({"age": [np.nan, np.nan]})
    result = ValidationResult(
        name="missing_values",
        status="failed",
        details={"missing_ratios": {"age": 1.0}},
    )
    cleaned = FillMissingMeanFixer().apply(df, result)
    assert cleaned["age"].isna().all()


def test_fill_missing_mean_fixer_skips_all_nan_categorical():
    df = pd.DataFrame({"cat": pd.Series([None, None], dtype=object)})
    result = ValidationResult(
        name="missing_values",
        status="failed",
        details={"missing_ratios": {"cat": 1.0}},
    )
    cleaned = FillMissingMeanFixer().apply(df, result)
    assert cleaned["cat"].isna().all()


def test_remove_outliers_fixer():
    df = pd.DataFrame({"salary": [50_000, 55_000, 1_000_000, np.nan]})
    result = ValidationResult(
        name="outliers",
        status="warning",
        details={"outlier_info": {"salary": {"bounds": (0, 200_000), "ratio": 0.25}}},
    )
    fixer = RemoveOutliersFixer()
    assert fixer.can_fix(result) is True
    cleaned = fixer.apply(df, result)
    assert len(cleaned) == 3  # two valid values + NaN kept, outlier dropped
    assert cleaned["salary"].max() == 55_000


def test_fixers_do_not_claim_unrelated_results():
    result = ValidationResult(name="constant_columns", status="failed")
    assert DropMissingRowsFixer().can_fix(result) is False
    assert FillMissingMeanFixer().can_fix(result) is False
    assert RemoveOutliersFixer().can_fix(result) is False


def test_data_agent_cleans_missing_and_outliers(capsys):
    df = pd.DataFrame({
        "age": [25, 30, np.nan, 28, 35, np.nan],
        "salary": [50_000, 60_000, 55_000, 1_000_000, 52_000, 58_000],
        "category": ["A", "B", "A", "B", "B", "A"],
    })
    runner = ValidationRunner([MissingValuesValidator(), OutlierValidator()])
    agent = DataAgent(runner, [DropMissingRowsFixer(), RemoveOutliersFixer()])
    cleaned, audit_log = agent.clean(df)
    assert len(cleaned) == 3
    assert len(audit_log) == 2
    assert {entry.action for entry in audit_log} == {
        "drop_missing_rows", "remove_outliers",
    }
    assert "Data is clean!" in capsys.readouterr().out


def test_data_agent_stops_when_no_fixer_applies(capsys):
    df = pd.DataFrame({"country": ["US", "US", "US"]})
    runner = ValidationRunner([ConstantColumnValidator()])
    agent = DataAgent(runner, [DropMissingRowsFixer()])
    cleaned, audit_log = agent.clean(df)
    assert len(cleaned) == 3
    assert audit_log == []
    assert "No applicable fixers" in capsys.readouterr().out
