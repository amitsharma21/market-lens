"""Pure data-quality checks for daily OHLCV DataFrames (zero I/O).

Note on zero volume: Yahoo Finance occasionally reports 0 volume for index
series like `^NSEI` or special sessions, so zero-volume dates are tracked as
WARNINGS rather than fatal errors.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

import pandas as pd

from backend.data.providers.base import OHLCV_COLUMNS

_PRICE_COLS = ("open", "high", "low", "close", "adj_close")


@dataclass(frozen=True)
class DataQualityReport:
    """Structured summary of data issues found in a daily OHLCV DataFrame."""

    row_count: int
    missing_columns: tuple[str, ...] = ()
    duplicate_dates: tuple[date, ...] = ()
    nan_row_count: int = 0
    invalid_ohlc_dates: tuple[date, ...] = ()
    non_positive_price_dates: tuple[date, ...] = ()
    is_sorted_ascending: bool = True
    zero_volume_dates: tuple[date, ...] = field(default_factory=tuple)

    @property
    def has_errors(self) -> bool:
        return bool(
            self.missing_columns
            or self.duplicate_dates
            or self.nan_row_count
            or self.invalid_ohlc_dates
            or self.non_positive_price_dates
            or not self.is_sorted_ascending
        )


def check_ohlcv_quality(df: pd.DataFrame) -> DataQualityReport:
    """Inspect a daily OHLCV DataFrame and report errors & warnings."""
    missing = tuple(col for col in OHLCV_COLUMNS if col not in df.columns)
    if missing:
        return DataQualityReport(row_count=len(df), missing_columns=missing)

    if df.empty:
        return DataQualityReport(row_count=0)

    dates = df["date"]
    dup_mask = dates.duplicated(keep=False)
    duplicate_dates = tuple(sorted(set(dates[dup_mask].tolist())))

    is_sorted = bool(dates.is_monotonic_increasing)

    nan_mask = df.loc[:, list(OHLCV_COLUMNS)].isna().any(axis=1)
    nan_row_count = int(nan_mask.sum())

    # Check OHLC geometry only on rows without NaNs in price columns.
    valid_prices = ~df.loc[:, list(_PRICE_COLS)].isna().any(axis=1)
    p = df.loc[valid_prices]

    bad_ohlc = (
        (p["high"] < p["low"])
        | (p["high"] < p["open"])
        | (p["high"] < p["close"])
        | (p["low"] > p["open"])
        | (p["low"] > p["close"])
    )
    invalid_ohlc_dates = tuple(p.loc[bad_ohlc, "date"].tolist())

    non_positive = (p.loc[:, list(_PRICE_COLS)] <= 0).any(axis=1)
    non_positive_price_dates = tuple(p.loc[non_positive, "date"].tolist())

    zero_vol_mask = (~df["volume"].isna()) & (df["volume"] <= 0)
    zero_volume_dates = tuple(df.loc[zero_vol_mask, "date"].tolist())

    return DataQualityReport(
        row_count=len(df),
        duplicate_dates=duplicate_dates,
        nan_row_count=nan_row_count,
        invalid_ohlc_dates=invalid_ohlc_dates,
        non_positive_price_dates=non_positive_price_dates,
        is_sorted_ascending=is_sorted,
        zero_volume_dates=zero_volume_dates,
    )
