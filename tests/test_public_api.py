"""#35: the public API is the top-level package's `__all__`, and the README documents all of it."""

from __future__ import annotations

import inspect
import re
import types
from pathlib import Path

import currens
from currens import service
from currens.utils.currency import CURRENCIES

README = Path(__file__).resolve().parents[1] / "README.md"


def _section(heading: str) -> str:
    text = README.read_text(encoding="utf-8")
    match = re.search(rf"^{re.escape(heading)}$", text, flags=re.MULTILINE)
    assert match, f"README has no {heading!r} heading"
    end = re.search(r"^## ", text[match.end() :], flags=re.MULTILINE)
    return text[match.end() : match.end() + end.start() if end else None]


def _documented_signature(function) -> str:
    # How the README writes a signature: names and defaults, `*` before keyword-only ones.
    parts: list[str] = []
    for parameter in inspect.signature(function).parameters.values():
        if parameter.kind is inspect.Parameter.KEYWORD_ONLY and "*" not in parts:
            parts.append("*")
        if parameter.default is inspect.Parameter.empty:
            parts.append(parameter.name)
        else:
            parts.append(f"{parameter.name}={parameter.default!r}")
    return f"{function.__name__}({', '.join(parts)})"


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


def test_readme_gives_every_public_name_its_own_bullet() -> None:
    section = _section("## Public API")
    for name in currens.__all__:
        value = getattr(currens, name)
        if inspect.isfunction(value):
            expected = f"- `{_documented_signature(value)}`"
        else:
            expected = f"- `{name}`"
        assert re.search(rf"^{re.escape(expected)}", section, flags=re.MULTILINE), (
            f"README's Public API section has no bullet {expected!r}"
        )


def test_readme_lists_every_currency_with_its_id() -> None:
    listed = re.findall(r"\b(\d+) ([A-Z]{3})\b", _section("### Currencies"))
    assert [(int(i), code) for i, code in listed] == [
        (currency_id, code) for currency_id, code, _name in CURRENCIES
    ]


def test_the_package_ships_py_typed() -> None:
    # PEP 561: without the marker, type checkers ignore currens' annotations (#35).
    import tomllib

    root = README.parent
    marker = root / "src" / "currens" / "py.typed"
    config = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    assert marker.is_file()
    assert "py.typed" in config["tool"]["setuptools"]["package-data"]["currens"]
