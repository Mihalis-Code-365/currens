"""#35: the public API is the top-level package's `__all__`, and the README documents all of it."""

from __future__ import annotations

import re
import types
from pathlib import Path

import currens
from currens import service

README = Path(__file__).resolve().parents[1] / "README.md"


def test_all_is_sorted_unique_and_importable() -> None:
    assert currens.__all__ == sorted(set(currens.__all__))
    for name in currens.__all__:
        assert hasattr(currens, name), name


def test_every_public_top_level_name_is_in_all() -> None:
    public = {
        name
        for name, value in vars(currens).items()
        if not name.startswith("_") and not isinstance(value, types.ModuleType)
    }
    assert public == set(currens.__all__)


def test_get_rate_record_returns_the_exported_record_type() -> None:
    assert currens.ExchangeRateRecord is service.ExchangeRateRecord


def test_readme_documents_every_public_name() -> None:
    text = README.read_text(encoding="utf-8")
    section = text[
        text.index("## Public API") : text.index(
            "\n## ", text.index("## Public API") + 1
        )
    ]
    documented = set(re.findall(r"`([A-Za-z_]+)[`(]", section))
    missing = set(currens.__all__) - documented
    assert not missing, (
        f"README's Public API section does not mention {sorted(missing)}"
    )
