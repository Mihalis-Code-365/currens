"""Command-line entry point: create or reset a currens cache (`python -m currens`)."""

import argparse
import sqlite3
from contextlib import closing
from pathlib import Path

from currens.service import (
    _current_db_path,  # pyright: ignore[reportPrivateUsage] - currens' own CLI
    configure_service_database,
)
from currens.utils.multilanguage_support import _, setup_translation


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="python -m currens", description="Create or reset a currens rate cache."
    )
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument(
        "--init",
        action="store_true",
        help="create the cache, seed the currencies and migrate it (safe to rerun)",
    )
    action.add_argument(
        "--recreate",
        action="store_true",
        help="delete every cached rate and start from an empty cache"
        " (if the rebuild fails, --init repairs the cache)",
    )
    parser.add_argument(
        "--db",
        type=Path,
        help="the cache file (default: <user cache folder>/currens/exchange_rates.db)",
    )
    return parser.parse_args(argv)


def _drop_tables(db_path: Path) -> None:
    if not db_path.exists():
        return
    with closing(sqlite3.connect(db_path)) as connection:
        connection.executescript(
            """
            DROP TABLE IF EXISTS exchange_rates;
            DROP TABLE IF EXISTS currencies;
            PRAGMA user_version = 0;
            """
        )


def main(argv: list[str] | None = None) -> None:
    args = _parse_args(argv)
    setup_translation("el")
    db_path = _current_db_path() if args.db is None else args.db.expanduser().resolve()
    if args.recreate:
        _drop_tables(db_path)
    configure_service_database(db_path)
    if args.recreate:
        print(_("Database recreated."))  # noqa: T201 - the CLI's own output
    else:
        print(_("Database initialized."))  # noqa: T201 - the CLI's own output


if __name__ == "__main__":
    main()
