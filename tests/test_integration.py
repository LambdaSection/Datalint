"""
Integration tests for CLI commands (Click CliRunner, hermetic).
"""

import json

import pandas as pd
import pytest
from click.testing import CliRunner

from datalint import __version__
from datalint.cli import cli


@pytest.fixture
def runner():
    return CliRunner()


def write_csv(tmp_path, name, frame):
    path = tmp_path / name
    frame.to_csv(path, index=False)
    return str(path)


@pytest.fixture
def clean_csv(tmp_path):
    return write_csv(
        tmp_path,
        "clean.csv",
        pd.DataFrame({"a": range(1, 11), "b": range(11, 21)}),
    )


@pytest.fixture
def correlation_csv(tmp_path):
    return write_csv(
        tmp_path,
        "correlated.csv",
        pd.DataFrame({"x": range(1, 11), "y": [i * 2 for i in range(1, 11)]}),
    )


class TestValidateCommand:
    def test_validate_text_output(self, runner, clean_csv):
        result = runner.invoke(cli, ["validate", clean_csv])
        assert result.exit_code == 0
        assert "DataLint Validation Report" in result.stdout
        assert "Loaded dataset: 10 rows x 2 columns" in result.stderr
        assert "[PASS]" in result.stdout

    def test_validate_json_stdout_is_pure_json(self, runner, clean_csv):
        result = runner.invoke(cli, ["validate", clean_csv, "--format", "json"])
        assert result.exit_code == 0
        payload = json.loads(result.stdout)
        assert payload["summary"]["total"] == 5
        assert "results" in payload
        assert payload["passed"] is True
        assert "Loaded dataset" in result.stderr

    def test_validate_output_file(self, runner, clean_csv, tmp_path):
        out = tmp_path / "report.json"
        result = runner.invoke(
            cli,
            ["validate", clean_csv, "--format", "json", "--output", str(out)],
        )
        assert result.exit_code == 0
        assert out.exists()
        payload = json.loads(out.read_text(encoding="utf-8"))
        assert payload["summary"]["total"] == 5
        assert "Report saved" in result.stderr

    def test_validate_html_format(self, runner, clean_csv, tmp_path):
        out = tmp_path / "report.html"
        result = runner.invoke(
            cli,
            ["validate", clean_csv, "--format", "html", "--output", str(out)],
        )
        assert result.exit_code == 0
        assert "<!DOCTYPE html>" in out.read_text(encoding="utf-8")

    def test_validate_failed_check_exits_1(self, runner, tmp_path):
        path = write_csv(
            tmp_path,
            "bad.csv",
            pd.DataFrame({"a": [1, 2, 3, 4, 5], "const": ["x"] * 5}),
        )
        result = runner.invoke(cli, ["validate", path])
        assert result.exit_code == 1
        assert "[FAIL]" in result.stdout
        assert "Validation failed." in result.stderr

    def test_validate_warning_exit_codes(self, runner, correlation_csv):
        ok = runner.invoke(cli, ["validate", correlation_csv])
        assert ok.exit_code == 0
        assert "[WARN]" in ok.stdout

        strict = runner.invoke(
            cli, ["validate", correlation_csv, "--fail-on-warning"]
        )
        assert strict.exit_code == 1
        assert "Validation failed." in strict.stderr

    def test_validate_unsupported_extension(self, runner, tmp_path):
        path = tmp_path / "data.txt"
        path.write_text("hello", encoding="utf-8")
        result = runner.invoke(cli, ["validate", str(path)])
        assert result.exit_code != 0
        assert "Error:" in result.stderr

    def test_validate_missing_file(self, runner, tmp_path):
        result = runner.invoke(cli, ["validate", str(tmp_path / "nope.csv")])
        assert result.exit_code != 0


class TestProfileCommand:
    def test_profile_learn_then_validate_roundtrip(self, runner, tmp_path):
        train = write_csv(
            tmp_path,
            "train.csv",
            pd.DataFrame({
                "value": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0],
                "category": ["A", "B", "A", "B", "A", "B", "A", "B"],
            }),
        )
        profile_path = tmp_path / "profile.json"
        learn = runner.invoke(
            cli, ["profile", train, "--learn", "--output", str(profile_path)]
        )
        assert learn.exit_code == 0
        assert profile_path.exists()
        profile_data = json.loads(profile_path.read_text(encoding="utf-8"))
        assert "column_profiles" in profile_data
        assert profile_data["column_profiles"]["category"]["categories"] == ["A", "B"]

        good = write_csv(
            tmp_path,
            "good.csv",
            pd.DataFrame({
                "value": [2.0, 3.0, 4.0, 5.0],
                "category": ["A", "B", "A", "B"],
            }),
        )
        valid = runner.invoke(
            cli, ["profile", good, "--profile", str(profile_path)]
        )
        assert valid.exit_code == 0
        assert "Validation PASSED" in valid.stdout

        bad = write_csv(
            tmp_path,
            "bad.csv",
            pd.DataFrame({
                "value": [1.0, 2.0, 3.0, 9999.0],
                "category": ["A", "B", "A", "NEW"],
            }),
        )
        invalid = runner.invoke(
            cli, ["profile", bad, "--profile", str(profile_path)]
        )
        assert invalid.exit_code == 1
        assert "Validation FAILED" in invalid.stdout
        assert "Anomalies detected:" in invalid.stdout
        assert "NEW" in invalid.stdout

    def test_profile_validate_json_output(self, runner, tmp_path):
        train = write_csv(
            tmp_path,
            "train.csv",
            pd.DataFrame({"value": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0]}),
        )
        profile_path = tmp_path / "profile.json"
        assert runner.invoke(
            cli, ["profile", train, "--learn", "--output", str(profile_path)]
        ).exit_code == 0

        report_path = tmp_path / "report.json"
        result = runner.invoke(
            cli,
            [
                "profile", train, "--profile", str(profile_path),
                "--format", "json", "--output", str(report_path),
            ],
        )
        assert result.exit_code == 0
        payload = json.loads(report_path.read_text(encoding="utf-8"))
        assert payload["passed"] is True
        assert "column_results" in payload
        assert "Report saved" in result.stderr
        assert payload["overall_score"] == 1.0

    def test_profile_validate_json_to_stdout(self, runner, tmp_path):
        train = write_csv(
            tmp_path,
            "train.csv",
            pd.DataFrame({"value": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0]}),
        )
        profile_path = tmp_path / "profile.json"
        runner.invoke(cli, ["profile", train, "--learn", "--output", str(profile_path)])
        result = runner.invoke(
            cli, ["profile", train, "--profile", str(profile_path), "--format", "json"]
        )
        assert result.exit_code == 0
        assert json.loads(result.stdout)["passed"] is True

    def test_profile_default_output_path(self, runner, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        train = write_csv(
            tmp_path,
            "train.csv",
            pd.DataFrame({"value": [1.0, 2.0, 3.0, 4.0]}),
        )
        result = runner.invoke(cli, ["profile", train, "--learn"])
        assert result.exit_code == 0
        assert (tmp_path / "train_profile.json").exists()
        assert "Profile saved" in result.stderr

    def test_profile_requires_a_mode(self, runner, clean_csv):
        result = runner.invoke(cli, ["profile", clean_csv])
        assert result.exit_code == 2
        assert "Please specify --learn or --profile" in result.stderr

    def test_profile_rejects_both_modes(self, runner, clean_csv):
        result = runner.invoke(
            cli, ["profile", clean_csv, "--learn", "--profile", "x.json"]
        )
        assert result.exit_code == 2
        assert "only one of --learn or --profile" in result.stderr

    def test_profile_invalid_profile_file(self, runner, clean_csv, tmp_path):
        bad_profile = tmp_path / "bad_profile.json"
        bad_profile.write_text('{"foo": "bar"}', encoding="utf-8")
        result = runner.invoke(
            cli, ["profile", clean_csv, "--profile", str(bad_profile)]
        )
        assert result.exit_code != 0
        assert "Error:" in result.stderr


class TestCliMeta:
    def test_version(self, runner):
        result = runner.invoke(cli, ["--version"])
        assert result.exit_code == 0
        assert __version__ in result.stdout
