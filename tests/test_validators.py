import numpy as np
import pandas as pd
import pytest

from datalint.engine.base import ValidationResult, ValidationRunner
from datalint.engine.validators import (
    ConstantColumnValidator,
    CorrelationValidator,
    DataTypeValidator,
    MissingValuesValidator,
    OutlierValidator,
    get_default_validators,
)


class TestMissingValues:
    def test_no_missing_values(self):
        df = pd.DataFrame({'a': [1, 2, 3], 'b': [4, 5, 6]})
        validator = MissingValuesValidator()
        result = validator.validate(df)
        assert result.passed is True
        assert len(result.issues) == 0

    def test_excessive_missing_values(self):
        df = pd.DataFrame({
            'good_col': [1, 2, 3, 4, 5],
            'bad_col': [1, None, None, None, None]  # 80% missing
        })
        validator = MissingValuesValidator(threshold=0.5)
        result = validator.validate(df)
        assert result.passed is False
        assert "found 1 columns" in result.message.lower()

    def test_empty_dataset_fails(self):
        df = pd.DataFrame({'a': pd.Series(dtype=float)})
        result = MissingValuesValidator().validate(df)
        assert result.status == "failed"
        assert "empty" in result.message.lower()


class TestDataTypes:
    def test_consistent_types(self):
        df = pd.DataFrame({
            'numeric': [1, 2, 3],
            'text': ['a', 'b', 'c']
        })
        result = DataTypeValidator().validate(df)
        assert result.passed is True

    def test_mixed_types(self):
        df = pd.DataFrame({'mixed': [1, 'text', 3.14, None]})
        result = DataTypeValidator().validate(df)
        assert result.passed is False
        assert result.status == "warning"
        assert len(result.issues) > 0


class TestOutliers:
    def test_normal_distribution(self):
        np.random.seed(42)
        df = pd.DataFrame({'values': np.random.normal(0, 1, 100)})
        result = OutlierValidator().validate(df)
        assert result.passed is True

    def test_with_outliers(self):
        df = pd.DataFrame({'values': [1, 2, 3, 4, 5, 100]})
        result = OutlierValidator().validate(df)
        assert result.status == 'warning'
        assert any('values' in issue for issue in result.issues)

    def test_all_nan_numeric_column_ignored(self):
        df = pd.DataFrame({'values': [np.nan, np.nan, np.nan]})
        result = OutlierValidator().validate(df)
        assert result.passed is True

    def test_nan_values_do_not_dilute_outlier_ratio(self):
        # 20 clean values plus 3 extreme values = 13% real outliers.
        values = list(range(20)) + [1000, 2000, 3000] + [np.nan] * 50
        df = pd.DataFrame({'values': values})
        result = OutlierValidator().validate(df)
        assert result.status == "warning"
        assert "values" in result.issues[0]


class TestCorrelations:
    def test_uncorrelated_data(self):
        np.random.seed(42)
        df = pd.DataFrame({
            'x': np.random.randn(100),
            'y': np.random.randn(100)
        })
        result = CorrelationValidator().validate(df)
        assert result.passed is True

    def test_highly_correlated(self):
        np.random.seed(42)
        x = np.random.randn(100)
        y = x + 0.01 * np.random.randn(100)
        df = pd.DataFrame({'x': x, 'y': y})
        result = CorrelationValidator(threshold=0.95).validate(df)
        assert result.status == 'warning'
        assert len(result.issues) > 0

    def test_single_numeric_column_passes(self):
        df = pd.DataFrame({'x': [1, 2, 3], 'label': ['a', 'b', 'c']})
        result = CorrelationValidator().validate(df)
        assert result.passed is True

    def test_constant_numeric_columns_skipped(self):
        df = pd.DataFrame({'a': [1, 1, 1], 'b': [2, 3, 4], 'c': [5, 5, 5]})
        result = CorrelationValidator().validate(df)
        assert result.passed is True


class TestConstantColumns:
    def test_detects_constant_column(self):
        df = pd.DataFrame({'a': [1, 2, 3], 'country': ['US', 'US', 'US']})
        result = ConstantColumnValidator().validate(df)
        assert result.status == "failed"
        assert "country" in result.issues[0]
        assert result.details["constant_columns"] == ["country"]

    def test_no_constant_columns(self):
        df = pd.DataFrame({'a': [1, 2, 3], 'b': ['x', 'y', 'z']})
        result = ConstantColumnValidator().validate(df)
        assert result.passed is True

    def test_all_missing_column_counts_as_constant(self):
        df = pd.DataFrame({'a': [1, 2, 3], 'b': [None, None, None]})
        result = ConstantColumnValidator().validate(df)
        assert result.status == "failed"
        assert "b" in result.details["constant_columns"]


class TestRunnerAndResult:
    def test_validation_result_to_dict(self):
        result = ValidationResult(name="x", status="warning", message="msg")
        payload = result.to_dict()
        assert payload["name"] == "x"
        assert payload["passed"] is False
        assert payload["status"] == "warning"

    def test_runner_run_and_run_dict(self):
        df = pd.DataFrame({'a': [1, 2, 3], 'b': [4, 5, 6]})
        runner = ValidationRunner(get_default_validators())
        results = runner.run(df)
        assert len(results) == 5
        by_name = runner.run_dict(df)
        assert set(by_name) == {
            "missing_values", "data_types", "outliers",
            "correlations", "constant_columns",
        }

    def test_runner_add_validator(self):
        runner = ValidationRunner()
        assert runner.run(pd.DataFrame()) == []
        runner.add_validator(ConstantColumnValidator())
        assert len(runner.validators) == 1
