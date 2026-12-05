"""Shared test fixtures."""

from __future__ import annotations

import pytest

from currens import service


@pytest.fixture(autouse=True)
def _restore_service_database_path(monkeypatch):
    """Undo any repointing of currens' cache after each test.

    `configure_service_database` and every public `db_path=` / `currens_db_path=` change the
    process-wide cache path (#40), so without this a test leaves currens pointing at its
    deleted tmp file for whichever test runs next.
    """
    monkeypatch.setattr(service, "_CURRENT_DB_PATH", service._CURRENT_DB_PATH)
