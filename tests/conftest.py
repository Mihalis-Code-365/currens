"""Shared test fixtures."""

from __future__ import annotations

import pytest

from currens import service


@pytest.fixture(autouse=True)
def _isolate_service_database_path(monkeypatch, tmp_path):
    """Give each test its own default cache, and undo any repointing afterwards.

    `configure_service_database` and every public `db_path=` / `currens_db_path=` change the
    process-wide cache path (#40), so without this a test leaves currens pointing at its
    deleted tmp file for whichever test runs next. The default itself is the user's real
    cache folder (#35), which no test may write to.
    """
    monkeypatch.setattr(service, "_configured_db_path", tmp_path / "default-cache.db")
