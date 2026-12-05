# currens

`currens` is a standalone exchange-rate cache for official ECB and Riksbank rates. It owns provider fetches, local FX caching and exact-date lookup, and is used in-process as a Python library.

## What It Owns

- ECB and Riksbank exchange-rate fetching
- local SQLite FX cache storage
- exact-date rate lookup for any pair with `EUR` or `SEK` on one side (the 30 currencies in `currens.utils.currency`)
- period prefetch and date-specific prefetch
- loading rates a caller already holds (`store_rates`)
- an in-process Python API

## Public Service API

- `configure_service_database(db_path=None)`: point currens at your own SQLite cache for the rest
  of the process, creating the file and its schema if needed. With no argument it only makes sure
  the current cache (by default the one inside the package) exists.
- `ensure_rates(pairs, start_date, end_date, db_path=None)`
- `ensure_rates_for_dates(pairs, required_dates, db_path=None)`
- `get_rate(date, base_currency, target_currency, db_path=None)`
- `get_rate_record(date, base_currency, target_currency, db_path=None)`: like `get_rate`, but the
  whole `ExchangeRateRecord`: the rate with its provenance (`series_id`, `fetched_at` in UTC,
  `inverted`, `origin`). The provenance fields are `None` for rows cached before they were recorded
  and for a currency to itself. A row loaded with `store_rates` has only `origin` (the caller's).
- `has_rate(date, base_currency, target_currency, db_path=None)`
- `get_rates_for_period(base_currency, target_currency, start_date, end_date, db_path=None)`
- `provider_for(base_currency, target_currency)`: `"ECB"` or `"Riksbank"`, the provider currens asks
  for the pair, with no cache or network access. Raises `UnsupportedCurrencyError` for an unknown code
  or a pair without EUR or SEK, and a plain `ValueError` for a same-currency pair.
  `UnsupportedCurrencyError` is itself a `ValueError`, so catch it first to tell the two apart.
- `store_rates(rates, source=..., origin=..., currens_db_path=None)`: load your own
  `(date, base_code, rate_code, Decimal)` rows into the cache, all or nothing. A row for the same
  date, pair and source is replaced in place; a row cached from another source keeps winning,
  and a row whose reverse pair is already cached for that date is refused.
- `using_service_database(db_path)`: a context manager that points currens at a cache for the
  block and restores the previous path afterwards, without touching that file (a test seam).

Currencies at the API boundary use ISO codes, e.g. `EUR`, `USD`, `SEK`.

## Installation

```bash
cd currens
uv venv
uv sync
```

## Database

By default, `currens` stores its cache in:

```text
currens/src/currens/db/exchange_rates.db
```

An application points `currens` at its own cache with `currens.configure_service_database(path)`. The
`db_path=` argument on lookups and `currens_db_path=` on `store_rates` do the same thing, so the path
they give stays in effect for later calls too, not only that one. To repoint currens only for a block,
use `with currens.using_service_database(path):`.

## CLI Commands

Initialize the local schema:

```bash
python -m currens --init
```

Drop and recreate the local schema:

```bash
python -m currens --recreate
```

`currens` keeps its own canonical `currencies` table. Its ids are stored in every cache, so the
table is append-only: an id is never renumbered or reused (`1 = EUR`, `2 = USD`, `3 = SEK`).

## Notes

- `currens` is used in-process; it is not an HTTP service.
- A caller that needs only some dates of a period can prefetch just those with
  `ensure_rates_for_dates`, so provider holidays do not fail dates it never uses.
- Exact-date lookup is still enforced for every date actually asked for.

## Testing

```bash
uv sync
PYTHONPATH=src uv run pytest -q
```
