"""
Reporting modules with separate implementations for each format (ISP, SRP).
"""
import json
from typing import List

import numpy as np
from jinja2 import Template

from datalint.engine.base import Formatter, ValidationResult


def _json_default(value):
    """Serialize numpy / pandas scalars and collections for JSON output."""
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, np.floating):
        return float(value)
    if isinstance(value, np.bool_):
        return bool(value)
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, (set, tuple)):
        return list(value)
    return str(value)


def _status_counts(results: List[ValidationResult]) -> dict:
    passed = sum(1 for r in results if r.status == "passed")
    warnings = sum(1 for r in results if r.status == "warning")
    failed = sum(1 for r in results if r.status == "failed")
    return {
        "total": len(results),
        "passed": passed,
        "warnings": warnings,
        "failed": failed,
    }


class TextFormatter(Formatter):
    """
    Formats validation results as human-readable text for terminal.
    SRP: Handles only text formatting.
    """

    def format(self, results: List[ValidationResult]) -> str:
        lines = []
        lines.append("[*] DataLint Validation Report")
        lines.append("=" * 40)

        counts = _status_counts(results)
        lines.append(
            f"Summary: {counts['passed']} passed, "
            f"{counts['warnings']} warnings, {counts['failed']} failed"
        )
        lines.append("")

        for result in results:
            icon = "[PASS]" if result.passed else ("[WARN]" if result.status == "warning" else "[FAIL]")
            lines.append(f"{icon} {result.name.replace('_', ' ').title()}")

            if not result.passed:
                for issue in result.issues:
                    lines.append(f"  • {issue}")

                for rec in result.recommendations:
                    lines.append(f"  -> {rec}")

            lines.append("")

        if counts["failed"] > 0:
            lines.append("Tip: Address failed checks before training ML models")
        elif counts["warnings"] > 0:
            lines.append("Tip: Review warnings before training ML models")
        else:
            lines.append("Dataset looks good for ML training!")

        return "\n".join(lines)


class JsonFormatter(Formatter):
    """
    Formats validation results as JSON for CI/CD integration.
    SRP: Handles only JSON formatting.
    """

    def format(self, results: List[ValidationResult]) -> str:
        counts = _status_counts(results)
        output = {
            'summary': counts,
            'passed': counts['failed'] == 0,
            'results': [r.to_dict() for r in results]
        }
        return json.dumps(output, indent=2, default=_json_default)


class HtmlFormatter(Formatter):
    """
    Formats validation results as HTML document.
    SRP: Handles only HTML formatting.
    """

    TEMPLATE = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>DataLint Validation Report</title>
        <style>
            body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; margin: 40px; max-width: 800px; margin: 0 auto; padding: 20px; color: #333; }
            .header { text-align: center; margin-bottom: 40px; }
            .summary { background: #f8f9fa; padding: 20px; border-radius: 8px; margin-bottom: 30px; display: flex; justify-content: space-around; }
            .stat { text-align: center; }
            .stat-number { font-size: 24px; font-weight: bold; display: block; }
            .check-card { border: 1px solid #e1e4e8; border-radius: 8px; margin-bottom: 20px; overflow: hidden; }
            .check-header { padding: 15px; background: #fff; display: flex; align-items: center; justify-content: space-between; border-bottom: 1px solid #eee; }
            .passed .check-header { border-left: 5px solid #28a745; }
            .failed .check-header { border-left: 5px solid #dc3545; }
            .warning .check-header { border-left: 5px solid #ffc107; }
            .issues { background: #fff5f5; padding: 15px; }
            .recommendations { background: #e6fffa; padding: 15px; }
            ul { margin: 0; padding-left: 20px; }
            li { margin-bottom: 5px; }
        </style>
    </head>
    <body>
        <div class="header">
            <h1>🔍 DataLint Report</h1>
        </div>

        <div class="summary">
            <div class="stat">
                <span class="stat-number">{{ summary.total }}</span>
                <span>Total Checks</span>
            </div>
            <div class="stat">
                <span class="stat-number" style="color: #28a745">{{ summary.passed }}</span>
                <span>Passed</span>
            </div>
            <div class="stat">
                <span class="stat-number" style="color: #ffc107">{{ summary.warnings }}</span>
                <span>Warnings</span>
            </div>
            <div class="stat">
                <span class="stat-number" style="color: #dc3545">{{ summary.failed }}</span>
                <span>Failed</span>
            </div>
        </div>

        {% for result in results %}
        <div class="check-card {{ result.status }}">
            <div class="check-header">
                <h3>{{ result.name|replace('_', ' ')|title }}</h3>
                <span class="status-badge">{{ result.status|upper }}</span>
            </div>

            {% if not result.passed %}
            <div class="issues">
                <strong>Issues:</strong>
                <ul>
                {% for issue in result.issues %}
                    <li>{{ issue }}</li>
                {% endfor %}
                </ul>
            </div>

            <div class="recommendations">
                <strong>💡 Recommendations:</strong>
                <ul>
                {% for rec in result.recommendations %}
                    <li>{{ rec }}</li>
                {% endfor %}
                </ul>
            </div>
            {% endif %}
        </div>
        {% endfor %}
    </body>
    </html>
    """

    def format(self, results: List[ValidationResult]) -> str:
        template = Template(self.TEMPLATE, autoescape=True)
        return template.render(results=results, summary=_status_counts(results))


class FormatterFactory:
    """
    Simple factory to get the right formatter (OCP - easy to add new formats).
    """
    @staticmethod
    def get_formatter(format_name: str) -> Formatter:
        formatters = {
            'text': TextFormatter,
            'json': JsonFormatter,
            'html': HtmlFormatter
        }
        formatter_class = formatters.get(format_name.lower())
        if not formatter_class:
            raise ValueError(f"Unknown format: {format_name}")
        return formatter_class()
