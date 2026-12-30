"""Documentation consistency checks (Rule 131)."""

import re
import subprocess
from pathlib import Path

import pytest

from datalint import __version__

ROOT = Path(__file__).resolve().parent.parent
PROTECTED_NAMES = {
    "SESSION_SUMMARY.md",
    "SESSION_SUMMARY.docx",
    "acquisition_tracker.md",
    "decision-memo.md",
    "decision.md",
    "mom_test_results.md",
    "mom_test_script.md",
    "PLAN.md",
    "LAUNCH_POSTS.md",
}
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")


def _relative_links(markdown_path: Path):
    text = markdown_path.read_text(encoding="utf-8")
    for match in LINK_RE.finditer(text):
        target = match.group(1).strip()
        if target.startswith(("http://", "https://", "#", "mailto:")):
            continue
        target = target.split("#", 1)[0].strip()
        if target:
            yield target


def _git(args: list[str]) -> bool | None:
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError:
        return None
    return result.returncode == 0


@pytest.mark.parametrize("doc", ["README.md", "docs/README.md"])
def test_relative_links_exist_and_are_publicly_tracked(doc):
    markdown_path = ROOT / doc
    assert markdown_path.exists()
    for target in _relative_links(markdown_path):
        resolved = (markdown_path.parent / target).resolve()
        assert resolved.exists(), f"{doc}: broken relative link {target}"
        assert resolved.name not in PROTECTED_NAMES, f"{doc}: link to private file {target}"
        if resolved.is_file():
            rel = resolved.relative_to(ROOT).as_posix()
            tracked = _git(["ls-files", "--error-unmatch", rel])
            if tracked is not None:
                assert tracked, f"{doc}: link to untracked file {target}"
            ignored = _git(["check-ignore", "-q", rel])
            if ignored is not None:
                assert not ignored, f"{doc}: link to ignored file {target}"


def test_readme_has_no_hardcoded_release_version():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert not re.search(r"\bv\d+\.\d+\.\d+\b", readme)


def test_changelog_has_unreleased_section_and_current_version():
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "## [Unreleased]" in changelog
    headings = re.findall(r"^## \[(\d+\.\d+\.\d+)\]", changelog, flags=re.MULTILINE)
    assert __version__ in headings, f"{__version__} missing from CHANGELOG headings {headings}"


def test_pyproject_version_matches_package_version():
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'(?m)^version\s*=\s*"([^"]+)"', pyproject)
    assert match is not None
    assert match.group(1) == __version__
