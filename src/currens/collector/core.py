from pathlib import Path

from currens.apis.rate_sources import (
    get_exchange_rates_from_european_central_bank,
    get_exchange_rates_from_riksbank,
)
from currens.db import session as db_session
from currens.db.models import Base, Currency, ExchangeRate
from currens.db.session import get_db_session
from currens.errors import RateProviderUnavailableError

# The service's row checks, so the collector cannot store what get_rate would refuse (#20).
from currens.service import (
    SEK_CURRENCY_ID,
    ExchangeRateRecord,
    _ensure_schema,
    _normalize_provider_rows,
)
from currens.utils.currency import CURRENCIES, get_currency_iso_code_by_id
from currens.utils.multilanguage_support import _


def _ensure_cache_schema() -> None:
    """Bring a SQLite cache to the service's schema before the ORM touches it.

    The ORM model maps the provenance columns (#23), which only the service's migration adds
    to an existing table; create_all never alters one.
    """
    url = db_session.engine.url
    if (
        url.get_backend_name() == "sqlite"
        and url.database
        and url.database != ":memory:"
    ):
        _ensure_schema(Path(url.database))


def init_db():
    print(_("Initializing the database..."))
    Base.metadata.create_all(bind=db_session.engine)
    _ensure_cache_schema()
    print(_("Database tables created."))

    # Pre-populate base currencies
    session = db_session.SessionLocal()
    try:
        # Adds whatever the table lacks, so a database seeded with fewer currencies catches up.
        existing = session.query(Currency.id, Currency.iso_code).all()
        existing_ids = {currency_id for currency_id, _code in existing}
        existing_codes = {code for _id, code in existing}
        missing = [
            row
            for row in CURRENCIES
            if row[0] not in existing_ids and row[1] not in existing_codes
        ]
        if missing:
            print(_("Pre-populating base currencies..."))
            session.add_all(
                Currency(id=currency_id, name=name, iso_code=iso_code)
                for currency_id, iso_code, name in missing
            )
            session.commit()
            print(
                _("Inserted base currencies: {codes}").format(
                    codes=", ".join(row[1] for row in missing)
                )
            )
        else:
            print(_("Base currencies already exist. Skipping pre-population."))
    finally:
        session.close()
        print(_("Database initialization complete."))


def recreate_db():
    """
    Drops and recreates all tables. Use with caution in production.
    """
    print(_("Dropping all tables..."))
    Base.metadata.drop_all(bind=db_session.engine)
    print(_("All tables dropped."))
    init_db()


def store_riksbank_rates(currency_id: int, start_date: str, end_date: str = None):
    currency_iso_code = get_currency_iso_code_by_id(currency_id)
    message = _(
        "Fetching exchange rates from Riksbank for currency {currency_iso_code} from {start_date} to {end_date}..."
    )
    print(
        message.format(
            currency_iso_code=currency_iso_code,
            start_date=start_date,
            end_date=end_date or _("today"),
        )
    )

    try:
        data = get_exchange_rates_from_riksbank(currency_id, start_date, end_date)
        # Riksbank series quote SEK per 1 unit of the foreign currency.
        records = _normalize_provider_rows(
            rows=data,
            source="Riksbank",
            base_currency_id=currency_id,
            rate_currency_id=SEK_CURRENCY_ID,
            invert_rate=False,
            series_id=f"SEK{currency_iso_code}PMI",
        )
    except (RateProviderUnavailableError, ValueError) as e:
        print(_("Error fetching data: {error}").format(error=e))
        return

    _store_records(records)
    print(
        _(
            "Successfully stored exchange rates for currency {currency_iso_code}."
        ).format(currency_iso_code=currency_iso_code)
    )


def store_european_central_bank_rates(
    base_currency_id: int, rate_currency_id: int, start_date: str, end_date: str = None
):
    base_currency_iso_code = get_currency_iso_code_by_id(base_currency_id)
    rate_currency_iso_code = get_currency_iso_code_by_id(rate_currency_id)
    message = _(
        "Fetching exchange rates from European Central Bank for base currency {base_currency_iso_code} and rate currency {rate_currency_iso_code} from {start_date} to {end_date}..."
    )
    print(
        message.format(
            base_currency_iso_code=base_currency_iso_code,
            rate_currency_iso_code=rate_currency_iso_code,
            start_date=start_date,
            end_date=end_date or _("today"),
        )
    )

    try:
        data = get_exchange_rates_from_european_central_bank(
            base_currency_id, rate_currency_id, start_date, end_date
        )
        records = _normalize_provider_rows(
            rows=data,
            source="EuropeanCentralBank",
            base_currency_id=base_currency_id,
            rate_currency_id=rate_currency_id,
            invert_rate=False,
            series_id=f"EXR/D.{rate_currency_iso_code}.{base_currency_iso_code}.SP00.A",
        )
    except (RateProviderUnavailableError, ValueError) as e:
        print(_("Error fetching data: {error}").format(error=e))
        return

    _store_records(records)
    print(
        _(
            "Successfully stored exchange rates for base currency {base_currency_iso_code} and rate currency {rate_currency_iso_code}."
        ).format(
            base_currency_iso_code=base_currency_iso_code,
            rate_currency_iso_code=rate_currency_iso_code,
        )
    )


def _store_records(records: list[ExchangeRateRecord]) -> None:
    print(
        _("Fetched {count} records. Storing them in the database...").format(
            count=len(records)
        )
    )
    _ensure_cache_schema()
    with get_db_session() as session:
        for record in records:
            session.merge(
                ExchangeRate(
                    source=record.source,
                    exchange_rate_date=record.exchange_rate_date,
                    base_currency_id=record.base_currency_id,
                    rate_currency_id=record.rate_currency_id,
                    rate=float(record.rate),
                    series_id=record.series_id,
                    fetched_at=None
                    if record.fetched_at is None
                    else record.fetched_at.isoformat(),
                    inverted=None if record.inverted is None else int(record.inverted),
                    origin=record.origin,
                )
            )
        session.commit()
