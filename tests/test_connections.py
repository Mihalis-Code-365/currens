"""Every SQLite connection currens opens is closed again, also when the call fails.

`with sqlite3.connect(...)` only commits or rolls back; it never closes. A connection left
open warns (`ResourceWarning: unclosed database`, an error in callers that run tests with
`-W error`) and, on Windows, keeps the cache file locked until the garbage collector runs.
"""

from __future__ import annotations

import sqlite3
from contextlib import closing
from datetime import date
from decimal import Decimal

import pytest

from currens import (
    configure_service_database,
    ensure_rates,
    get_rate,
    get_rate_record,
    has_rate,
    store_rates,
)
from currens import service
from currens.apis import rate_sources

DAY = date(2024, 1, 2)


@pytest.fixture
def opened(monkeypatch) -> list[sqlite3.Connection]:
    """Record every connection opened during the test (offline: no provider calls)."""

    def refuse(*args, **kwargs):
        raise AssertionError("no network in these tests")

    monkeypatch.setattr(rate_sources, "urlopen", refuse)
    connections: list[sqlite3.Connection] = []
    real_connect = sqlite3.connect

    def recording_connect(*args, **kwargs):
        connection = real_connect(*args, **kwargs)
        connections.append(connection)
        return connection

    monkeypatch.setattr(sqlite3, "connect", recording_connect)
    return connections


def _is_closed(connection: sqlite3.Connection) -> bool:
    try:
        connection.execute("SELECT 1")
    except sqlite3.ProgrammingError:
        return True
    return False


def test_public_calls_close_every_connection(opened, tmp_path) -> None:
    configure_service_database(tmp_path / "cache.db")
    store_rates([(DAY, "USD", "SEK", Decimal("10.5"))], source="test", origin="test")
    assert get_rate(DAY, "USD", "SEK") == Decimal("10.5")
    assert get_rate_record(DAY, "USD", "SEK").rate == Decimal("10.5")
    assert has_rate(DAY, "USD", "SEK")
    ensure_rates([("USD", "SEK")], DAY, DAY)

    assert opened, "the calls above should have opened the cache"
    assert all(_is_closed(connection) for connection in opened)


def test_a_failed_write_still_closes_its_connection(opened, tmp_path) -> None:
    configure_service_database(tmp_path / "cache.db")
    store_rates([(DAY, "USD", "SEK", Decimal("10.5"))], source="test", origin="test")
    opened.clear()

    # The reverse direction is already cached: refused inside the write transaction.
    with pytest.raises(ValueError, match="reverse"):
        store_rates([(DAY, "SEK", "USD", Decimal("0.1"))], source="test", origin="test")

    assert opened
    assert all(_is_closed(connection) for connection in opened)


def test_a_fetch_closes_the_connection_that_caches_its_rows(
    opened, monkeypatch, tmp_path
) -> None:
    monkeypatch.setattr(
        service,
        "get_exchange_rates_from_european_central_bank",
        lambda *args: [{"date": DAY.isoformat(), "value": 11.2}],
    )
    configure_service_database(tmp_path / "cache.db")
    opened.clear()

    assert get_rate(DAY, "EUR", "SEK") == Decimal("11.2")

    assert opened
    assert all(_is_closed(connection) for connection in opened)


def test_a_refused_batch_rolls_back_before_closing(opened, tmp_path) -> None:
    db = tmp_path / "cache.db"
    configure_service_database(db)
    store_rates([(DAY, "USD", "SEK", Decimal("10.5"))], source="test", origin="test")
    other_day = date(2024, 1, 3)

    # The first row is fine; the second is refused, so neither may be written.
    with pytest.raises(ValueError, match="reverse"):
        store_rates(
            [
                (other_day, "USD", "SEK", Decimal("10.6")),
                (DAY, "SEK", "USD", Decimal("0.1")),
            ],
            source="test",
            origin="test",
        )

    with closing(sqlite3.connect(db)) as connection:
        count = connection.execute("SELECT COUNT(*) FROM exchange_rates").fetchone()[0]
    assert count == 1
