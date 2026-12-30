import json

import numpy as np
import pytest

from datalint.engine.base import ValidationResult
from datalint.utils.reporting import (
    FormatterFactory,
    HtmlFormatter,
    JsonFormatter,
    TextFormatter,
)


@pytest.fixture
def mixed_results():
    return [
        ValidationResult(
            name="missing_values",
            status="passed",
            message="ok",
        ),
        ValidationResult(
            name="outliers",
            status="warning",
            message="warn",
            issues=["Column 'age' has 10.0% outliers"],
            recommendations=["Investigate"],
            details={"bounds": (np.float32(1.5), np.float32(2.5))},
        ),
        ValidationResult(
            name="constant_columns",
            status="failed",
            message="failed",
            issues=["Column 'country' has constant value"],
            recommendations=["Remove 'country'"],
            details={"constant_columns": ["country"], "count": np.int64(1)},
        ),
    ]


class TestTextFormatter:
    def test_text_report(self, mixed_results):
        text = TextFormatter().format(mixed_results)
        assert "DataLint Validation Report" in text
        assert "1 passed, 1 warnings, 1 failed" in text
        assert "[PASS]" in text and "[WARN]" in text and "[FAIL]" in text
        assert "Address failed checks" in text

    def test_text_report_clean(self):
        text = TextFormatter().format([ValidationResult(name="a", status="passed")])
        assert "Dataset looks good" in text
        assert "1 passed, 0 warnings, 0 failed" in text

    def test_text_report_warnings_only(self):
        text = TextFormatter().format(
            [ValidationResult(name="a", status="warning", issues=["x"])]
        )
        assert "Review warnings" in text


class TestJsonFormatter:
    def test_json_report_is_valid_and_serializes_numpy(self, mixed_results):
        payload = json.loads(JsonFormatter().format(mixed_results))
        assert payload["summary"] == {
            "total": 3,
            "passed": 1,
            "warnings": 1,
            "failed": 1,
        }
        assert payload["passed"] is False
        assert payload["results"][1]["details"]["bounds"] == [1.5, 2.5]
        assert payload["results"][2]["details"]["count"] == 1

    def test_json_report_all_passed(self):
        payload = json.loads(
            JsonFormatter().format([ValidationResult(name="a", status="passed")])
        )
        assert payload["passed"] is True


class TestHtmlFormatter:
    def test_html_report(self, mixed_results):
        html = HtmlFormatter().format(mixed_results)
        assert "<!DOCTYPE html>" in html
        assert "DataLint Report" in html
        assert "Warnings" in html
        assert "constant_columns" not in html
        assert "Constant Columns" in html

    def test_html_report_escapes_untrusted_content(self):
        results = [
            ValidationResult(
                name="<script>alert(1)</script>",
                status="failed",
                message="bad",
                issues=["Column '<img src=x onerror=alert(1)>' has issue"],
            )
        ]
        html = HtmlFormatter().format(results)
        assert "<script>alert(1)</script>" not in html
        assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html.lower()
        assert "<img src=x" not in html
        assert "&#39;&lt;img src=x onerror=alert(1)&gt;&#39;" in html


class TestFormatterFactory:
    def test_known_formats(self):
        assert isinstance(FormatterFactory.get_formatter("text"), TextFormatter)
        assert isinstance(FormatterFactory.get_formatter("JSON"), JsonFormatter)
        assert isinstance(FormatterFactory.get_formatter("html"), HtmlFormatter)

    def test_unknown_format(self):
        with pytest.raises(ValueError):
            FormatterFactory.get_formatter("xml")
