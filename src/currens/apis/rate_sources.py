"""
This module contains functions to fetch data from external APIs.
"""

import json
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import urlopen

from currens.errors import RateProviderUnavailableError, UnsupportedCurrencyError
from currens.utils.currency import get_currency_iso_code_by_id
from currens.utils.narrowing import is_list, is_mapping, item


def get_exchange_rates_from_riksbank(
    rate_currency_id: int, start_date: str, end_date: str | None = None
) -> object:
    """
    Get exchange rates from the Riksbank
    :param rate_currency_id: ID of the foreign currency; the series quotes SEK per 1 unit of it
    :param start_date: Start date for fetching exchange rates
    :return: The decoded JSON, a list of dicts with date and value (the caller checks its
        shape); empty when nothing is published
    :raises RateProviderUnavailableError: if the Riksbank could not be reached
    """
    symbol = get_currency_iso_code_by_id(rate_currency_id)
    if symbol == "SEK":
        raise UnsupportedCurrencyError("The Riksbank publishes no SEK->SEK series.")
    # Group 130 names every series SEK<CUR>PMI, quoting SEK per 1 unit of <CUR> (#24).
    series_id = f"SEK{symbol}PMI"

    url = f"https://api.riksbank.se/swea/v1/Observations/{series_id}/{start_date}"
    if end_date:
        url += f"/{end_date}"
    data = _load_json(url)
    # 204 No Content (e.g. a Riksbank holiday) means no observations.
    return [] if data is None else data


def get_swedish_bank_days(start_date: str, end_date: str) -> dict[str, bool]:
    """Whether each date from start_date to end_date (YYYY-MM-DD) is a Swedish bank day.

    Uses the Riksbank's own calendar (SWEA `CalendarDays`), so a date it skips on purpose
    can be told apart from a gap (#22).
    :return: {"YYYY-MM-DD": is_bank_day} for every date in the range
    :raises RateProviderUnavailableError: if the calendar could not be fetched or read
    """
    url = f"https://api.riksbank.se/swea/v1/CalendarDays/{start_date}/{end_date}"
    data = _load_json(url)
    days: dict[str, object] = {}
    try:
        if not is_list(data):
            raise TypeError(f"expected a list of days, got {data!r}")
        for day in data:
            days[str(item(day, "calendarDate"))[:10]] = item(day, "swedishBankday")
    except (KeyError, IndexError, TypeError) as exc:
        raise RateProviderUnavailableError(
            f"Unexpected Riksbank calendar response for {start_date}..{end_date}: {exc!r}"
        ) from exc
    bank_days: dict[str, bool] = {}
    for when, flag in days.items():
        if not isinstance(flag, bool):
            raise RateProviderUnavailableError(
                f"Riksbank calendar for {start_date}..{end_date} has a non-boolean swedishBankday"
            )
        bank_days[when] = flag
    return bank_days


def get_exchange_rates_from_european_central_bank(
    base_currency_id: int,
    rate_currency_id: int,
    start_date: str,
    end_date: str,
) -> list[dict[str, object]]:
    """
    Get exchange rates from the European Central Bank using SDMX-JSON
    :param base_currency_id: ID of the base currency (e.g., EUR)
    :param rate_currency_id: ID of the rate currency (e.g., SEK): units of it per 1 base unit
    :param start_date: Start date in YYYY-MM-DD
    :param end_date: End date in YYYY-MM-DD
    :return: List of dicts with date and exchange rate value; empty when nothing is published
    :raises RateProviderUnavailableError: if the ECB could not be reached
    """
    base_currency: str = get_currency_iso_code_by_id(base_currency_id)
    rate_currency: str = get_currency_iso_code_by_id(rate_currency_id)
    # API building blocks
    entrypoint = "https://data-api.ecb.europa.eu/service/"  # "https://data.ecb.europa.eu/sdmx/2.1/"
    resource = "data"
    flow_ref = "EXR"
    key = f"D.{rate_currency}.{base_currency}.SP00.A"  # The key lists the rate currency first
    request_url = f"{entrypoint}{resource}/{flow_ref}/{key}"

    # Parameters
    parameters = {
        "startPeriod": start_date,
        "endPeriod": end_date,
        "format": "jsondata",
        "detail": "dataonly",
    }
    query_string = urlencode(parameters)
    data = _load_json(f"{request_url}?{query_string}")
    # The ECB answers 200 with an empty body for days without a fixing.
    if data is None:
        return []

    try:
        # Navigate to the "observations" key
        observations = item(
            item(item(item(item(data, "dataSets"), 0), "series"), "0:0:0:0:0"),
            "observations",
        )

        # Navigate to the "TIME_PERIOD" values for the dates
        time_periods = item(
            item(item(item(item(data, "structure"), "dimensions"), "observation"), 0),
            "values",
        )
        if not is_mapping(observations) or not is_list(time_periods):
            raise TypeError(
                f"observations {observations!r} or periods {time_periods!r} have the wrong type"
            )

        dates = [item(time, "id") for time in time_periods]
        # An observation's key is the index of its period, so pair them by key, never by
        # position, and refuse a series where the two do not line up one to one.
        if set(observations) != {str(index) for index in range(len(dates))}:
            raise RateProviderUnavailableError(
                f"ECB observations for {key} do not line up with its periods: "
                f"keys {sorted(map(str, observations))} for {len(dates)} periods"
            )
        date_value_pairs: list[dict[str, object]] = []
        for index, day in enumerate(dates):
            observation = observations[str(index)]
            if not is_list(observation) or not observation:
                raise RateProviderUnavailableError(
                    f"Unexpected ECB observation for {key} on {day}: {observation!r}"
                )
            date_value_pairs.append({"date": day, "value": observation[0]})
    except (KeyError, IndexError, TypeError) as exc:
        raise RateProviderUnavailableError(
            f"Unexpected ECB response shape for {key}: {exc!r}"
        ) from exc

    return date_value_pairs


def _load_json(url: str) -> object:
    """Fetch and decode a JSON response.

    Returns None when the provider answers successfully with no content (HTTP 204, or an
    empty body), which both the Riksbank and the ECB use for dates without a published rate.
    """
    try:
        # Every url is built in this module from a fixed https:// provider address.
        with urlopen(url, timeout=10) as response:  # noqa: S310 - fixed https URLs
            status = response.status
            body = response.read()
    except HTTPError as exc:
        # An HTTPError is also an open response; close it, since the chained cause keeps
        # it alive (Python 3.14 warns about an HTTPError collected unclosed).
        exc.close()
        raise RateProviderUnavailableError(
            f"Rate provider returned HTTP {exc.code} for {url}"
        ) from exc
    # URLError, timeouts and dropped connections are all OSError subclasses.
    except (OSError, HTTPException) as exc:
        raise RateProviderUnavailableError(
            f"Unable to reach rate provider at {url}: {exc}"
        ) from exc

    if status == 204 or not body.strip():
        return None
    try:
        data: object = json.loads(body)
    except ValueError as exc:
        raise RateProviderUnavailableError(
            f"Rate provider returned an unparseable response for {url}"
        ) from exc
    # Neither provider sends a JSON null for "no rate" (that is 204 or an empty body), and
    # returning None here would make it read as one.
    if data is None:
        raise RateProviderUnavailableError(
            f"Rate provider returned a JSON null for {url}"
        )
    return data
