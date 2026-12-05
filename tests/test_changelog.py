"""#35: every version in pyproject.toml has a CHANGELOG.md entry, dated once it is released."""

from __future__ import annotations

import os
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _version() -> str:
    config = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    return config["project"]["version"]


def _changelog() -> str:
    return (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")


def test_changelog_has_an_entry_for_the_current_version() -> None:
    version = re.escape(_version())

    assert re.search(rf"^## \[{version}\] - ", _changelog(), flags=re.MULTILINE), (
        f"CHANGELOG.md has no '## [{_version()}] - ...' entry"
    )
    assert re.search(rf"^\[{version}\]: ", _changelog(), flags=re.MULTILINE), (
        f"CHANGELOG.md has no link for [{_version()}]"
    )


def test_a_tagged_build_has_a_dated_entry() -> None:
    # The release workflow runs the tests on the tag: an "Unreleased" entry must not ship.
    if os.environ.get("GITHUB_REF_TYPE") != "tag":
        return
    version = re.escape(_version())

    assert re.search(
        rf"^## \[{version}\] - \d{{4}}-\d{{2}}-\d{{2}}$",
        _changelog(),
        flags=re.MULTILINE,
    ), f"CHANGELOG.md's [{_version()}] entry has no release date"
