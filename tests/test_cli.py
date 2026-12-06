"""`python -m currens`: --init / --recreate on top of the service's schema (#35)."""

from __future__ import annotations

import builtins
import sqlite3
from contextlib import closing
from datetime import date
from decimal import Decimal

import pytest

from currens import __main__ as cli
from currens import get_rate, store_rates
from currens.utils import multilanguage_support
from currens.utils.currency import CURRENCIES

DAY = date(2025, 4, 16)


@pytest.fixture(autouse=True)
def _restore_translation(monkeypatch):
    # main() switches messages to Greek and installs a builtin `_`; undo both.
    monkeypatch.setattr(
        multilanguage_support, "_translation", multilanguage_support._translation
    )
    if hasattr(builtins, "_"):
        monkeypatch.setattr(builtins, "_", vars(builtins)["_"])
    else:
        monkeypatch.setattr(builtins, "_", None, raising=False)
        monkeypatch.delattr(builtins, "_")


def _columns(db) -> set[str]:
    with closing(sqlite3.connect(db)) as connection, connection:
        return {
            row[1] for row in connection.execute("PRAGMA table_info(exchange_rates)")
        }


def _user_version(db) -> int:
    with closing(sqlite3.connect(db)) as connection, connection:
        return connection.execute("PRAGMA user_version").fetchone()[0]


def _currency_count(db) -> int:
    with closing(sqlite3.connect(db)) as connection, connection:
        return connection.execute("SELECT count(*) FROM currencies").fetchone()[0]


def _rate_count(db) -> int:
    with closing(sqlite3.connect(db)) as connection, connection:
        return connection.execute("SELECT count(*) FROM exchange_rates").fetchone()[0]


def _store_one_rate(db) -> None:
    store_rates(
        [(DAY, "EUR", "USD", Decimal("1.25"))],
        source="test",
        origin="test",
        currens_db_path=db,
    )


def test_init_creates_a_current_cache_in_a_new_folder(tmp_path, capsys) -> None:
    db = tmp_path / "new" / "c.db"

    cli.main(["--init", "--db", str(db)])

    assert _currency_count(db) == len(CURRENCIES)
    assert {"series_id", "fetched_at", "inverted", "origin"} <= _columns(db)
    assert _user_version(db) == 2
    assert capsys.readouterr().out.strip() == "Η βάση δεδομένων αρχικοποιήθηκε."


def test_init_keeps_cached_rates(tmp_path) -> None:
    db = tmp_path / "c.db"
    _store_one_rate(db)

    cli.main(["--init", "--db", str(db)])

    assert get_rate(DAY, "EUR", "USD", db_path=db) == Decimal("1.25")


def test_recreate_empties_the_cache_and_reseeds_it(tmp_path, capsys) -> None:
    db = tmp_path / "c.db"
    _store_one_rate(db)

    cli.main(["--recreate", "--db", str(db)])

    assert _rate_count(db) == 0
    assert _currency_count(db) == len(CURRENCIES)
    assert {"series_id", "fetched_at", "inverted", "origin"} <= _columns(db)
    assert _user_version(db) == 2
    assert capsys.readouterr().out.strip() == "Η βάση δεδομένων δημιουργήθηκε εκ νέου."


def test_recreate_creates_a_missing_cache(tmp_path) -> None:
    db = tmp_path / "c.db"

    cli.main(["--recreate", "--db", str(db)])

    assert _currency_count(db) == len(CURRENCIES)


@pytest.mark.parametrize(
    "argv", [[], ["--init", "--recreate"]], ids=["no-action", "both-actions"]
)
def test_exactly_one_action_is_required(argv, tmp_path) -> None:
    db = tmp_path / "c.db"

    with pytest.raises(SystemExit) as raised:
        cli.main([*argv, "--db", str(db)])

    assert raised.value.code == 2
    assert not db.exists()
