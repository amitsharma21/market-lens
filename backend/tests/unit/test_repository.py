"""Offline unit tests for SQLite repository and incremental sync logic."""

from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from backend.data.providers.base import DEFAULT_NSE_BENCHMARK, SymbolMeta
from backend.data.repository import MarketDataRepository
from backend.data.sync import sync_symbol


class RecordingFakeProvider:
    """Fake provider that records every requested date range."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, date, date]] = []

    def fetch_daily(self, symbol: str, start: date, end: date) -> pd.DataFrame:
        self.calls.append((symbol, start, end))
        rows = []
        current = start
        price = 100.0
        while current <= end:
            if current.weekday() < 5:  # Mon-Fri only
                rows.append(
                    {
                        "date": current,
                        "open": price,
                        "high": price + 2.0,
                        "low": price - 1.0,
                        "close": price + 1.0,
                        "adj_close": price + 1.0,
                        "volume": 1000,
                    }
                )
                price += 1.0
            current += timedelta(days=1)
        return pd.DataFrame(rows)

    def get_symbol_meta(self, symbol: str) -> SymbolMeta:
        return SymbolMeta(
            symbol=symbol,
            market="NSE",
            benchmark_symbol=DEFAULT_NSE_BENCHMARK,
            name=f"Fake {symbol}",
            currency="INR",
        )


def test_first_sync_caches_stock_and_benchmark_and_second_hits_cache(tmp_path: Path) -> None:
    repo = MarketDataRepository(tmp_path / "test.db")
    provider = RecordingFakeProvider()
    day = date(2025, 1, 10)

    first = sync_symbol("reliance", provider, repo, years=1, today=day)
    assert not first.cache_hit
    assert first.symbol == "RELIANCE.NS"
    assert first.latest_date == day
    # Benchmark (^NSEI) was synced automatically once before RELIANCE.NS
    assert [c[0] for c in provider.calls] == ["^NSEI", "RELIANCE.NS"]

    second = sync_symbol("RELIANCE.NS", provider, repo, years=1, today=day)
    assert second.cache_hit
    assert second.rows_fetched == 0
    # Zero extra network calls when cache is already up to date
    assert len(provider.calls) == 2


def test_incremental_sync_fetches_only_from_latest_date(tmp_path: Path) -> None:
    repo = MarketDataRepository(tmp_path / "test.db")
    provider = RecordingFakeProvider()
    day1 = date(2025, 1, 10)
    day2 = date(2025, 1, 14)

    sync_symbol("TCS.NS", provider, repo, years=1, today=day1)
    provider.calls.clear()

    result = sync_symbol("TCS.NS", provider, repo, years=1, today=day2)
    assert not result.cache_hit
    assert provider.calls == [
        ("^NSEI", day1, day2),
        ("TCS.NS", day1, day2),
    ]
    assert result.latest_date == day2

    loaded = repo.load_daily("TCS.NS")
    assert loaded["date"].is_unique
    assert loaded["date"].is_monotonic_increasing


def test_upsert_overwrites_revised_candle_without_duplicating(tmp_path: Path) -> None:
    repo = MarketDataRepository(tmp_path / "test.db")
    meta = SymbolMeta("INFY.NS", "NSE", "^NSEI", "Infosys", "INR")
    repo.upsert_symbol(meta)

    d = date(2025, 1, 6)
    original = pd.DataFrame(
        [
            {
                "date": d,
                "open": 100.0,
                "high": 102.0,
                "low": 99.0,
                "close": 101.0,
                "adj_close": 101.0,
                "volume": 500,
            }
        ]
    )
    revised = original.copy()
    revised.loc[0, "close"] = 101.5

    repo.upsert_candles("INFY.NS", original)
    repo.upsert_candles("INFY.NS", revised)

    loaded = repo.load_daily("INFY.NS")
    assert len(loaded) == 1
    assert loaded.loc[0, "close"] == 101.5
