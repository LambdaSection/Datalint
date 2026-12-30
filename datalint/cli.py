"""
DataLint CLI - Command-line interface for data validation.

Usage:
    datalint validate mydata.csv
    datalint profile training.csv --learn
    datalint profile newdata.csv --profile training_profile.json
"""

import json
import sys
from pathlib import Path

import click

from datalint import __version__
from datalint.engine.base import ValidationRunner
from datalint.engine.learner import DataProfile, RuleLearner
from datalint.engine.validators import get_default_validators
from datalint.utils.io import load_dataset
from datalint.utils.reporting import FormatterFactory


@click.group()
@click.version_option(version=__version__, prog_name="datalint")
def cli():
    """DataLint - Automated data validation for ML teams."""
    pass


@cli.command()
@click.argument("filepath", type=click.Path(exists=True))
@click.option(
    "--format",
    "output_format",
    type=click.Choice(["text", "json", "html"]),
    default="text",
    help="Output format",
)
@click.option("--output", type=click.Path(), help="Output file path")
@click.option(
    "--fail-on-warning",
    is_flag=True,
    help="Also return a non-zero exit code when only warnings are reported",
)
def validate(filepath, output_format, output, fail_on_warning):
    """
    Validate dataset for ML training readiness.

    FILEPATH: Path to the dataset file (CSV, Excel, or Parquet)

    Returns exit code 1 when a check fails (or when --fail-on-warning is set
    and warnings are present), making it usable as a CI gate.
    """
    try:
        df = load_dataset(filepath)
        click.echo(
            f"Loaded dataset: {len(df)} rows x {len(df.columns)} columns",
            err=True,
        )

        validators = get_default_validators()
        runner = ValidationRunner(validators)
        results = runner.run(df)

        formatter = FormatterFactory.get_formatter(output_format)
        report = formatter.format(results)

        if output:
            Path(output).write_text(report, encoding="utf-8")
            click.echo(f"Report saved to {output}", err=True)
        else:
            click.echo(report)

        has_failed = any(r.status == "failed" for r in results)
        has_warning = any(r.status == "warning" for r in results)
        if has_failed or (fail_on_warning and has_warning):
            click.echo("Validation failed.", err=True)
            sys.exit(1)

    except SystemExit:
        raise
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        raise click.Abort()


@cli.command()
@click.argument("filepath", type=click.Path(exists=True))
@click.option("--learn", is_flag=True, help="Learn profile from clean dataset")
@click.option("--profile", "profile_path", type=click.Path(), help="Path to existing profile for validation")
@click.option("--output", type=click.Path(), help="Output path (learned profile or validation report)")
@click.option(
    "--format",
    "output_format",
    type=click.Choice(["text", "json"]),
    default="text",
    help="Output format for --profile validation",
)
def profile(filepath, learn, profile_path, output, output_format):
    """
    Learn from or validate against a data profile.

    FILEPATH: Path to the dataset file

    Examples:
        datalint profile training.csv --learn
        datalint profile newdata.csv --profile training_profile.json

    In validation mode, exit code 1 indicates the dataset drifted from the
    learned profile.
    """
    if learn and profile_path:
        click.echo("Please specify only one of --learn or --profile <path>", err=True)
        sys.exit(2)
    if not learn and not profile_path:
        click.echo("Please specify --learn or --profile <path>", err=True)
        sys.exit(2)

    try:
        df = load_dataset(filepath)
        learner = RuleLearner()

        if learn:
            # Learn mode: create profile from clean data
            click.echo(f"Learning profile from {filepath}...", err=True)
            data_profile = learner.learn_from_clean_data(df)

            # Determine output path
            output_path = output or Path(filepath).stem + "_profile.json"
            Path(output_path).write_text(
                json.dumps(data_profile.to_dict(), indent=2, default=str),
                encoding="utf-8"
            )
            click.echo(f"Profile saved to {output_path}", err=True)
            click.echo(
                f"Learned patterns from {len(df)} rows, {len(df.columns)} columns",
                err=True,
            )

        else:
            # Validate mode: check data against existing profile
            click.echo(f"Validating {filepath} against profile...", err=True)
            with open(profile_path, "r", encoding="utf-8") as f:
                profile_data = json.load(f)
            data_profile = DataProfile.from_dict(profile_data)

            results = learner.validate_against_profile(df, data_profile)

            if output_format == "json":
                report = json.dumps(results, indent=2, default=str)
                if output:
                    Path(output).write_text(report, encoding="utf-8")
                    click.echo(f"Report saved to {output}", err=True)
                else:
                    click.echo(report)
            else:
                lines = []
                if results["passed"]:
                    lines.append(
                        f"Validation PASSED (score: {results['overall_score']:.1%})"
                    )
                else:
                    lines.append(
                        f"Validation FAILED (score: {results['overall_score']:.1%})"
                    )
                    lines.append("")
                    lines.append("Anomalies detected:")
                    for anomaly in results["anomalies"]:
                        lines.append(f"  - {anomaly}")
                report = "\n".join(lines)
                if output:
                    Path(output).write_text(report, encoding="utf-8")
                    click.echo(f"Report saved to {output}", err=True)
                    click.echo(report)
                else:
                    click.echo(report)

            if not results["passed"]:
                sys.exit(1)

    except SystemExit:
        raise
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        raise click.Abort()


def main():
    """Entry point for the CLI."""
    cli()


if __name__ == "__main__":
    main()
