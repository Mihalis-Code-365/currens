"""#35: every version in pyproject.toml has a CHANGELOG.md entry before it is released."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_changelog_has_an_entry_for_the_current_version() -> None:
    version = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))[
        "project"
    ]["version"]
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")

    assert re.search(
        rf"^## \[{re.escape(version)}\] - ", changelog, flags=re.MULTILINE
    ), f"CHANGELOG.md has no '## [{version}] - ...' entry"
    assert re.search(rf"^\[{re.escape(version)}\]: ", changelog, flags=re.MULTILINE), (
        f"CHANGELOG.md has no link for [{version}]"
    )
