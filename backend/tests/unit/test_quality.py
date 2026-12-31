"""Unit tests for pure OHLCV data-quality checks."""

from datetime import date

import pandas as pd

from backend.data.quality import check_ohlcv_quality


def _clean_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "date": date(2025, 1, 2),
                "open": 100.0,
                "high": 105.0,
                "low": 99.0,
                "close": 104.0,
                "adj_close": 104.0,
                "volume": 1000,
            },
            {
                "date": date(2025, 1, 3),
                "open": 104.0,
                "high": 108.0,
                "low": 102.0,
                "close": 103.0,
                "adj_close": 103.0,
                "volume": 1200,
            },
        ]
    )


def test_clean_dataframe_has_no_errors_or_warnings() -> None:
    report = check_ohlcv_quality(_clean_df())
    assert report.row_count == 2
    assert not report.has_errors
    assert report.zero_volume_dates == ()


def test_missing_columns_reported() -> None:
    df = _clean_df().drop(columns=["adj_close"])
    report = check_ohlcv_quality(df)
    assert report.has_errors
    assert report.missing_columns == ("adj_close",)


def test_duplicate_and_unsorted_dates_caught() -> None:
    df = _clean_df().iloc[[1, 0, 0]].reset_index(drop=True)
    report = check_ohlcv_quality(df)
    assert report.has_errors
    assert report.duplicate_dates == (date(2025, 1, 2),)
    assert report.is_sorted_ascending is False


def test_invalid_ohlc_and_non_positive_price_caught() -> None:
    df = _clean_df()
    # High below close on day 1; negative low on day 2
    df.loc[0, "high"] = 101.0
    df.loc[1, "low"] = -5.0
    report = check_ohlcv_quality(df)
    assert report.has_errors
    assert date(2025, 1, 2) in report.invalid_ohlc_dates
    assert date(2025, 1, 3) in report.non_positive_price_dates


def test_nan_row_caught() -> None:
    df = _clean_df()
    df.loc[1, "close"] = float("nan")
    report = check_ohlcv_quality(df)
    assert report.has_errors
    assert report.nan_row_count == 1


def test_zero_volume_is_warning_not_fatal_error() -> None:
    df = _clean_df()
    df.loc[0, "volume"] = 0
    report = check_ohlcv_quality(df)
    assert not report.has_errors
    assert report.zero_volume_dates == (date(2025, 1, 2),)
