"""currens: a local SQLite cache of official ECB and Riksbank exchange rates.

The names in `__all__` are the public API; submodules and `_`-prefixed names are internal.
"""

from currens.errors import (
    RateNotPublishedError,
    RateProviderUnavailableError,
    UnsupportedCurrencyError,
)
from currens.service import (
    ExchangeRateRecord,
    RateProvider,
    configure_service_database,
    ensure_rates,
    ensure_rates_for_dates,
    get_rate,
    get_rate_record,
    get_rates_for_period,
    has_rate,
    provider_for,
    store_rates,
    using_service_database,
)

__all__ = [
    "ExchangeRateRecord",
    "RateNotPublishedError",
    "RateProvider",
    "RateProviderUnavailableError",
    "UnsupportedCurrencyError",
    "configure_service_database",
    "ensure_rates",
    "ensure_rates_for_dates",
    "get_rate",
    "get_rate_record",
    "get_rates_for_period",
    "has_rate",
    "provider_for",
    "store_rates",
    "using_service_database",
]
