"""gettext-based messages for the CLI (#3).

Modules import `_` from here rather than relying on a builtin: until `setup_translation`
runs, `_` returns the English message, so importing a module that uses it never fails with
`NameError: _`.
"""

import gettext
from pathlib import Path

# Inside the package, so the compiled catalogs ship in the wheel (#35).
LOCALES_DIR = Path(__file__).resolve().parents[1] / "locales"

_translation: gettext.NullTranslations = gettext.NullTranslations()


def setup_translation(lang_code: str) -> None:
    """Switch messages to `lang_code` ("el" for Greek, "en" for English)."""
    global _translation
    _translation = gettext.translation(
        "messages", localedir=LOCALES_DIR, languages=[lang_code], fallback=True
    )
    # Still installed as the builtin `_`, for any caller that relied on it.
    _translation.install()


def _(message: str) -> str:
    return _translation.gettext(message)
