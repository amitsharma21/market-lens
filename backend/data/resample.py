"""Pure Daily -> Weekly / Monthly OHLCV resampler (zero I/O).

Two subtle rules protect accuracy and prevent look-ahead bugs:
1. Standard OHLCV aggregation:
   `open=first`, `high=max`, `low=min`, `close=last`, `adj_close=last`, `volume=sum`.
2. Each weekly/monthly bar is dated using the **last actual trading day inside
   that period** (never a phantom Sunday or a future Friday).
"""

from __future__ import annotations

from datetime import date
from typing import Literal

import pandas as pd

from backend.data.providers.base import OHLCV_COLUMNS

Timeframe = Literal["1D", "1W", "1M"]


def resample_ohlcv(df: pd.DataFrame, timeframe: Timeframe) -> pd.DataFrame:
    """Resample daily OHLCV candles to `1D`, `1W`, or `1M`."""
    if timeframe not in ("1D", "1W", "1M"):
        raise ValueError(f"Unsupported timeframe: {timeframe!r}. Use '1D', '1W', or '1M'.")

    if df.empty or timeframe == "1D":
        return df.loc[:, list(OHLCV_COLUMNS)].sort_values("date").reset_index(drop=True).copy()

    work = df.loc[:, list(OHLCV_COLUMNS)].sort_values("date").copy()
    dt_index = pd.to_datetime(work["date"])

    if timeframe == "1W":
        # ISO week buckets (Mon-Sun)
        group_key = dt_index.dt.to_period("W-SUN")
    else:
        group_key = dt_index.dt.to_period("M")

    agg = work.groupby(group_key, sort=True, as_index=False).agg(
        date=("date", "last"),
        open=("open", "first"),
        high=("high", "max"),
        low=("low", "min"),
        close=("close", "last"),
        adj_close=("adj_close", "last"),
        volume=("volume", "sum"),
    )
    return agg.loc[:, list(OHLCV_COLUMNS)].reset_index(drop=True)


def resample_up_to(df: pd.DataFrame, timeframe: Timeframe, as_of_date: date) -> pd.DataFrame:
    """Truncate strictly to `date <= as_of_date` BEFORE resampling.

    Prevents partial-week future leakage (e.g., Wednesday seeing Friday's close).
    """
    sliced = df[df["date"] <= as_of_date]
    return resample_ohlcv(sliced, timeframe)
