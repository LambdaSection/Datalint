"""Verify all dependencies and project files are installed correctly."""
import os
import sys

required_packages = [
    "pandas",
    "numpy",
    "click",
    "yaml",
    "jinja2",
    "openpyxl",
    "scipy",
]

optional_packages = [
    "pytest",
]

print("=" * 60)
print("DataLint Installation Verification")
print("=" * 60)

print("\n1. Checking required packages...")
print("-" * 60)
missing_required = []
for pkg in required_packages:
    try:
        __import__(pkg)
        print(f"OK  {pkg}")
    except ImportError:
        print(f"MISSING  {pkg}")
        missing_required.append(pkg)

print("\n2. Checking optional packages...")
print("-" * 60)
missing_optional = []
for pkg in optional_packages:
    try:
        __import__(pkg)
        print(f"OK  {pkg}")
    except ImportError:
        print(f"OPTIONAL  {pkg} - not installed")
        missing_optional.append(pkg)

print("\n3. Checking project structure...")
print("-" * 60)
project_files = [
    "datalint/engine/base.py",
    "datalint/engine/validators.py",
    "datalint/engine/learner.py",
    "pyproject.toml",
]
missing_files = []
for file in project_files:
    if os.path.exists(file):
        print(f"OK  {file}")
    else:
        print(f"MISSING  {file}")
        missing_files.append(file)

print("\n4. Testing project imports...")
print("-" * 60)
try:
    from datalint.engine.base import BaseValidator, ValidationResult, ValidationRunner  # noqa: F401
    from datalint.engine.validators import get_default_validators
    from datalint.engine.learner import DataProfile, RuleLearner  # noqa: F401
    print("OK  datalint imports work")
except ImportError as e:
    print(f"MISSING  Cannot import datalint: {e}")
    missing_required.append("datalint")

print("\n" + "=" * 60)
print("SUMMARY")
print("=" * 60)

if missing_required:
    print(f"\nERROR: Missing required packages: {', '.join(missing_required)}")
    print(f"\nInstall with:\n  pip install -e .")
    sys.exit(1)

if missing_files:
    print(f"\nWARNING: Missing project files: {', '.join(missing_files)}")
    print("Make sure you're running this from the project root directory")

if missing_optional:
    print(f"\nINFO: Optional packages not installed: {', '.join(missing_optional)}")

print("\nOK: All required packages installed!")
print("Run tests with: pytest")
