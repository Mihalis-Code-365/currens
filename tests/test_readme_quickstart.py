"""#35: the README's Quickstart runs as written, against fake providers (no network)."""

import re
from datetime import date, timedelta
from pathlib import Path

from currens import service

README = Path(__file__).resolve().parents[1] / "README.md"
# Days in the Quickstart's range with no rate from either fake provider: Easter 2025.
HOLIDAYS = {date(2025, 4, 18), date(2025, 4, 21)}


def _quickstart_code() -> str:
    text = README.read_text(encoding="utf-8")
    match = re.search(r"^## Quickstart\n.*?^```python\n(.*?)^```", text, re.M | re.S)
    assert match, "README has no Quickstart python block"
    return match.group(1)


def _published(start: str, end: str, value: float) -> list[dict[str, object]]:
    day, last = date.fromisoformat(start), date.fromisoformat(end)
    rows: list[dict[str, object]] = []
    while day <= last:
        if day.weekday() < 5 and day not in HOLIDAYS:
            rows.append({"date": day.isoformat(), "value": value})
        day += timedelta(days=1)
    return rows


def _no_network(*_args: object) -> object:
    raise AssertionError("the Quickstart test must not reach the network")


def test_quickstart_runs_and_walks_back_over_easter(monkeypatch, capsys) -> None:
    def fake_ecb(_base_id: int, _rate_id: int, start: str, end: str) -> object:
        return _published(start, end, 1.1355)

    def fake_riksbank(_foreign_id: int, start: str, end: str) -> object:
        return _published(start, end, 9.7)

    monkeypatch.setattr(
        service, "get_exchange_rates_from_european_central_bank", fake_ecb
    )
    monkeypatch.setattr(service, "get_exchange_rates_from_riksbank", fake_riksbank)
    # The Riksbank calendar is asked only for recent dates; refuse it, so no edit to the
    # Quickstart can make this test reach the network.
    monkeypatch.setattr(service, "get_swedish_bank_days", _no_network)

    exec(compile(_quickstart_code(), "README.md#quickstart", "exec"), {})  # noqa: S102 - runs the repo's own README code

    lines = capsys.readouterr().out.splitlines()
    assert lines[0].startswith("1.1355 EuropeanCentralBank EXR/D.USD.EUR.SP00.A ")
    assert lines[1] == "(datetime.date(2025, 4, 17), Decimal('1.1355'))"
