"""Unit tests for Daily -> Weekly / Monthly resampling and partial-week safety."""

from datetime import date

import pandas as pd
import pytest

from backend.data.resample import resample_ohlcv, resample_up_to


def _sample_daily() -> pd.DataFrame:
    # Mon 2025-01-06 through Fri 2025-01-10, plus Mon 2025-01-13
    return pd.DataFrame(
        [
            {
                "date": date(2025, 1, 6),
                "open": 100.0,
                "high": 104.0,
                "low": 98.0,
                "close": 102.0,
                "adj_close": 102.0,
                "volume": 100,
            },
            {
                "date": date(2025, 1, 8),  # Wed
                "open": 102.0,
                "high": 107.0,
                "low": 101.0,
                "close": 106.0,
                "adj_close": 106.0,
                "volume": 200,
            },
            {
                "date": date(2025, 1, 10),  # Fri (big spike!)
                "open": 106.0,
                "high": 150.0,
                "low": 90.0,
                "close": 140.0,
                "adj_close": 140.0,
                "volume": 900,
            },
            {
                "date": date(2025, 1, 13),  # Next Monday
                "open": 140.0,
                "high": 142.0,
                "low": 138.0,
                "close": 141.0,
                "adj_close": 141.0,
                "volume": 300,
            },
        ]
    )


def test_weekly_ohlcv_aggregation_rules() -> None:
    weekly = resample_ohlcv(_sample_daily(), "1W")
    assert len(weekly) == 2

    w1 = weekly.iloc[0]
    # Labeled with last actual trading day of the week (Friday 2025-01-10)
    assert w1["date"] == date(2025, 1, 10)
    assert w1["open"] == 100.0
    assert w1["high"] == 150.0
    assert w1["low"] == 90.0
    assert w1["close"] == 140.0
    assert w1["volume"] == 1200


def test_monthly_ohlcv_aggregation_rules() -> None:
    monthly = resample_ohlcv(_sample_daily(), "1M")
    assert len(monthly) == 1
    m1 = monthly.iloc[0]
    assert m1["date"] == date(2025, 1, 13)
    assert m1["open"] == 100.0
    assert m1["high"] == 150.0
    assert m1["low"] == 90.0
    assert m1["close"] == 141.0
    assert m1["volume"] == 1500


def test_resample_up_to_prevents_partial_week_future_leakage() -> None:
    # As of Wednesday 2025-01-08, Friday's spike to 150 / close 140 must NOT leak!
    weekly = resample_up_to(_sample_daily(), "1W", as_of_date=date(2025, 1, 8))
    assert len(weekly) == 1
    w1 = weekly.iloc[0]
    assert w1["date"] == date(2025, 1, 8)
    assert w1["high"] == 107.0
    assert w1["close"] == 106.0
    assert w1["volume"] == 300


def test_invalid_timeframe_raises() -> None:
    with pytest.raises(ValueError, match="Unsupported timeframe"):
        resample_ohlcv(_sample_daily(), "15m")  # type: ignore[arg-type]
