"""Unit tests for the MarketDataProvider contract (zero network)."""

from datetime import date

import pandas as pd
import pytest

from backend.data.providers.base import (
    DEFAULT_NSE_BENCHMARK,
    OHLCV_COLUMNS,
    MarketDataProvider,
    SymbolMeta,
    normalize_nse_symbol,
)


class FakeProvider:
    """Minimal in-memory provider used to verify the Protocol contract."""

    def fetch_daily(self, symbol: str, start: date, end: date) -> pd.DataFrame:
        return pd.DataFrame(
            [
                {
                    "date": start,
                    "open": 100.0,
                    "high": 105.0,
                    "low": 99.0,
                    "close": 104.0,
                    "adj_close": 104.0,
                    "volume": 1000,
                }
            ]
        )

    def get_symbol_meta(self, symbol: str) -> SymbolMeta:
        return SymbolMeta(
            symbol=symbol,
            market="NSE",
            benchmark_symbol=DEFAULT_NSE_BENCHMARK,
            name="Test Corp",
            currency="INR",
        )


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("reliance", "RELIANCE.NS"),
        ("  tcs.ns  ", "TCS.NS"),
        ("INFY.NS", "INFY.NS"),
        ("^nsei", "^NSEI"),
    ],
)
def test_normalize_nse_symbol_valid(raw: str, expected: str) -> None:
    assert normalize_nse_symbol(raw) == expected


def test_normalize_nse_symbol_rejects_empty() -> None:
    with pytest.raises(ValueError, match="cannot be empty"):
        normalize_nse_symbol("   ")


def test_fake_provider_satisfies_protocol_and_columns() -> None:
    provider = FakeProvider()
    assert isinstance(provider, MarketDataProvider)

    df = provider.fetch_daily("RELIANCE.NS", date(2025, 1, 2), date(2025, 1, 3))
    assert tuple(df.columns) == OHLCV_COLUMNS

    meta = provider.get_symbol_meta("RELIANCE.NS")
    assert meta.market == "NSE"
    assert meta.benchmark_symbol == "^NSEI"
    assert meta.currency == "INR"
