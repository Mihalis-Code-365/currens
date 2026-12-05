# Changelog

All notable changes to currens are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/): while currens is `0.x`, a minor release may change the
public API (see README, "Public API"), and the entry says so.

## [0.1.0] - Unreleased

The first release on PyPI.

### Added

- Official exchange rates from the ECB and the Riksbank, cached in a local SQLite database, for any
  pair of the 30 supported currencies with EUR (served by the ECB) or SEK (served by the Riksbank)
  on one side. No derived cross rates.
- The public API in the top-level `currens` package:
  - lookups: `get_rate`, `get_rate_record` (with provenance), `has_rate`
  - prefetch: `ensure_rates`, `ensure_rates_for_dates`, `get_rates_for_period`
  - routing: `provider_for`
  - loading rates you already hold: `store_rates`
  - choosing the cache: `configure_service_database`, `using_service_database`
  - types: `ExchangeRateRecord`, `RateProvider`
  - errors: `RateNotPublishedError`, `RateProviderUnavailableError`, `UnsupportedCurrencyError`
- The default cache lives in the per-user cache folder (`~/.cache/currens/`, `~/Library/Caches/currens/`
  or `%LOCALAPPDATA%\currens\`).
- `python -m currens --init | --recreate [--db PATH]` creates or resets a cache.
- Greek and English messages for the CLI, shipped in the wheel.

[0.1.0]: https://github.com/Nikolaos-Paximadakis/currens/releases/tag/v0.1.0
