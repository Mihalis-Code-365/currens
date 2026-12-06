from __future__ import annotations

import ast
import gettext
import string
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
LOCALES_DIR = ROOT / "src" / "currens" / "locales"


def _source_msgids() -> set[str]:
    # Parse rather than regex-match, so any quoting style and implicitly concatenated
    # literals are found, matching what pybabel extracts.
    msgids: set[str] = set()
    for path in (ROOT / "src").rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "_"
                and node.args
                and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, str)
            ):
                msgids.add(node.args[0].value)
    return msgids


def _placeholders(text: str) -> set[str]:
    return {field for _, field, _, _ in string.Formatter().parse(text) if field}


def test_source_has_translatable_messages() -> None:
    assert _source_msgids()


@pytest.mark.parametrize("lang", ["el", "en"])
def test_compiled_catalog_covers_every_source_message(lang) -> None:
    # gettext silently falls back to the English msgid when the catalog is stale,
    # so an edited message would go untranslated without this check.
    catalog = gettext.translation("messages", localedir=LOCALES_DIR, languages=[lang])
    for msgid in sorted(_source_msgids()):
        # Only the parsed catalog tells "missing" from "translated to the same text" (en).
        messages = catalog._catalog  # pyright: ignore[reportAttributeAccessIssue] - not in the stubs
        assert msgid in messages, f"{lang}: missing translation for {msgid!r}"
        translated = catalog.gettext(msgid)
        assert _placeholders(translated) == _placeholders(msgid), f"{lang}: {msgid!r}"


def test_cli_works_without_a_builtin_underscore(tmp_path) -> None:
    # Before #3 the messages used a builtin `_` that only the CLI installed, so importing
    # them as a library crashed with NameError. A fresh interpreter has no such builtin.
    import os
    import subprocess
    import sys

    result = subprocess.run(  # noqa: S603 - this interpreter, fixed arguments
        [sys.executable, "-m", "currens", "--init", "--db", str(tmp_path / "c.db")],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env={
            **os.environ,
            "PYTHONPATH": str(ROOT / "src"),
            "PYTHONIOENCODING": "utf-8",
        },
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "Η βάση δεδομένων αρχικοποιήθηκε."


def test_setup_translation_switches_messages_to_greek(monkeypatch) -> None:
    import builtins

    from currens.utils import multilanguage_support

    # Put back exactly what was there, including the absence of a builtin `_`.
    monkeypatch.setattr(
        multilanguage_support, "_translation", multilanguage_support._translation
    )
    if hasattr(builtins, "_"):
        monkeypatch.setattr(builtins, "_", vars(builtins)["_"])
    else:
        monkeypatch.setattr(builtins, "_", None, raising=False)
        monkeypatch.delattr(builtins, "_")

    assert multilanguage_support._("Database recreated.") == "Database recreated."
    multilanguage_support.setup_translation("el")
    assert (
        multilanguage_support._("Database recreated.")
        == "Η βάση δεδομένων δημιουργήθηκε εκ νέου."
    )


def test_catalogs_live_inside_the_package() -> None:
    # Outside src/currens they are left out of the wheel, and an installed currens silently
    # falls back to English (#35).
    from currens.utils import multilanguage_support

    package_dir = ROOT / "src" / "currens"
    assert package_dir / "locales" == multilanguage_support.LOCALES_DIR
    for lang in ("el", "en"):
        assert (LOCALES_DIR / lang / "LC_MESSAGES" / "messages.mo").is_file()


def test_package_data_ships_every_compiled_catalog() -> None:
    # Without the package-data entry the wheel leaves the catalogs out (#35).
    import tomllib

    config = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    globs = config["tool"]["setuptools"]["package-data"]["currens"]
    package_dir = ROOT / "src" / "currens"
    shipped = {path for pattern in globs for path in package_dir.glob(pattern)}
    catalogs = set(LOCALES_DIR.glob("*/LC_MESSAGES/messages.mo"))
    assert catalogs, "no compiled catalogs found"
    assert catalogs <= shipped
