"""`configure_service_database` is public API, and a path it is given stays in effect (#40)."""

from __future__ import annotations

import sqlite3
from datetime import date
from decimal import Decimal

import pytest

import currens
from currens import configure_service_database, has_rate, store_rates
from currens import service
from currens.apis import rate_sources

DAY = date(2024, 1, 2)


@pytest.fixture(autouse=True)
def _restore_path_and_refuse_network(monkeypatch):
    """Every test here works offline, and none leaves currens pointing at its scratch file."""
    monkeypatch.setattr(service, "_CURRENT_DB_PATH", service._CURRENT_DB_PATH)

    def refuse(*args, **kwargs):
        raise AssertionError("no network in these tests")

    monkeypatch.setattr(rate_sources, "urlopen", refuse)


def test_it_is_exported() -> None:
    assert "configure_service_database" in currens.__all__
    assert currens.configure_service_database is service.configure_service_database


def test_it_creates_the_cache_and_its_folder(tmp_path) -> None:
    db = tmp_path / "nested" / "cache.db"

    configure_service_database(db)

    assert db.is_file()
    with sqlite3.connect(db) as connection:
        tables = {
            row[0] for row in connection.execute("SELECT name FROM sqlite_master")
        }
    assert {"currencies", "exchange_rates"} <= tables


def test_later_calls_without_a_path_use_the_configured_cache(tmp_path) -> None:
    db = tmp_path / "cache.db"
    configure_service_database(db)

    store_rates([(DAY, "EUR", "USD", Decimal("1.1"))], source="ECB", origin="test")

    assert has_rate(DAY, "EUR", "USD")
    assert has_rate(DAY, "EUR", "USD", db_path=db)


def test_a_per_call_db_path_also_repoints_later_calls(tmp_path) -> None:
    stocked = tmp_path / "stocked.db"
    empty = tmp_path / "empty.db"
    configure_service_database(stocked)
    store_rates([(DAY, "EUR", "USD", Decimal("1.1"))], source="ECB", origin="test")

    assert not has_rate(DAY, "EUR", "USD", db_path=empty)
    # The README documents this: the per-call path is still in effect for the next call.
    assert not has_rate(DAY, "EUR", "USD")

    configure_service_database(stocked)
    assert has_rate(DAY, "EUR", "USD")
