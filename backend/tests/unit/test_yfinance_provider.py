"""Offline unit tests for YFinanceProvider (mocks yfinance, zero network)."""

from datetime import date
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from backend.data.providers.base import OHLCV_COLUMNS, MarketDataProvider
from backend.data.providers.yfinance_provider import YFinanceProvider


def _mock_raw_history() -> pd.DataFrame:
    # Intentionally unsorted, tz-aware (IST), with duplicate date to test cleanup.
    idx = pd.to_datetime(
        ["2025-01-03 00:00:00+05:30", "2025-01-02 00:00:00+05:30", "2025-01-02 00:00:00+05:30"]
    )
    return pd.DataFrame(
        {
            "Open": [105.0, 99.0, 100.0],
            "High": [110.0, 102.0, 103.0],
            "Low": [104.0, 98.0, 99.0],
            "Close": [108.0, 101.0, 102.0],
            "Adj Close": [107.5, 100.5, 101.5],
            "Volume": [2000, 1000, 1500],
        },
        index=idx,
    )


def test_yfinance_provider_satisfies_protocol() -> None:
    assert isinstance(YFinanceProvider(), MarketDataProvider)


def test_fetch_daily_normalizes_and_uses_exclusive_end_plus_one() -> None:
    fake_ticker = MagicMock()
    fake_ticker.history.return_value = _mock_raw_history()

    with patch("backend.data.providers.yfinance_provider.yf.Ticker", return_value=fake_ticker) as m:
        df = YFinanceProvider().fetch_daily("reliance", date(2025, 1, 2), date(2025, 1, 3))

    m.assert_called_once_with("RELIANCE.NS")
    # Contract is inclusive [start, end], so yfinance must receive end + 1 day.
    _, kwargs = fake_ticker.history.call_args
    assert kwargs["start"] == "2025-01-02"
    assert kwargs["end"] == "2025-01-04"
    assert kwargs["auto_adjust"] is False

    assert tuple(df.columns) == OHLCV_COLUMNS
    assert df["date"].tolist() == [date(2025, 1, 2), date(2025, 1, 3)]
    # Duplicate kept last row (102.0 close)
    assert df.loc[0, "close"] == 102.0
    assert df.loc[0, "adj_close"] == 101.5


def test_fetch_daily_empty_returns_schema_columns() -> None:
    fake_ticker = MagicMock()
    fake_ticker.history.return_value = pd.DataFrame()

    with patch("backend.data.providers.yfinance_provider.yf.Ticker", return_value=fake_ticker):
        df = YFinanceProvider().fetch_daily("TCS.NS", date(2025, 1, 2), date(2025, 1, 3))

    assert df.empty
    assert tuple(df.columns) == OHLCV_COLUMNS


def test_fetch_daily_rejects_reversed_dates() -> None:
    with pytest.raises(ValueError, match="cannot be before"):
        YFinanceProvider().fetch_daily("TCS.NS", date(2025, 1, 10), date(2025, 1, 2))


def test_get_symbol_meta_falls_back_when_info_fails() -> None:
    def _raise_info(_self: object) -> dict[str, object]:
        raise RuntimeError("rate limit")

    fake_ticker = MagicMock()
    type(fake_ticker).info = property(_raise_info)

    with patch("backend.data.providers.yfinance_provider.yf.Ticker", return_value=fake_ticker):
        meta = YFinanceProvider().get_symbol_meta("infy")

    assert meta.symbol == "INFY.NS"
    assert meta.name == "INFY.NS"
    assert meta.currency == "INR"
    assert meta.benchmark_symbol == "^NSEI"
