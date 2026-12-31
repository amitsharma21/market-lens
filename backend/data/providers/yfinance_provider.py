"""yfinance implementation of `MarketDataProvider` (personal/hobby use only).

Key edge cases handled here so the rest of the app never has to worry about them:
1. `yfinance.history(end=...)` treats `end` as EXCLUSIVE; our contract is INCLUSIVE,
   so we pass `end + 1 day` and filter back to `<= end`.
2. Yahoo timestamps include market timezone (Asia/Kolkata for NSE); we normalize
   them to plain Python `date` objects.
3. `auto_adjust=False` preserves BOTH raw `close` and split/dividend `adj_close`.
4. Yahoo's `.info` endpoint sometimes throttles or omits fields; metadata falls
   back gracefully to sane NSE defaults.
"""

from __future__ import annotations

from datetime import date, timedelta

import pandas as pd
import yfinance as yf

from backend.data.providers.base import (
    DEFAULT_NSE_BENCHMARK,
    OHLCV_COLUMNS,
    SymbolMeta,
    normalize_nse_symbol,
)

_RENAME_MAP = {
    "Open": "open",
    "High": "high",
    "Low": "low",
    "Close": "close",
    "Adj Close": "adj_close",
    "Volume": "volume",
}


class YFinanceProvider:
    """Fetches daily NSE OHLCV history from Yahoo Finance via `yfinance`."""

    def fetch_daily(self, symbol: str, start: date, end: date) -> pd.DataFrame:
        if end < start:
            raise ValueError(f"end date ({end}) cannot be before start date ({start}).")

        ticker_symbol = normalize_nse_symbol(symbol)
        # yfinance `end` is exclusive; add 1 day to satisfy inclusive contract.
        raw = yf.Ticker(ticker_symbol).history(
            start=start.isoformat(),
            end=(end + timedelta(days=1)).isoformat(),
            interval="1d",
            auto_adjust=False,
            actions=False,
        )
        return _normalize_history_df(raw, start=start, end=end)

    def get_symbol_meta(self, symbol: str) -> SymbolMeta:
        ticker_symbol = normalize_nse_symbol(symbol)
        name = ticker_symbol
        currency = "INR"

        try:
            info = yf.Ticker(ticker_symbol).info or {}
            name = info.get("longName") or info.get("shortName") or ticker_symbol
            currency = info.get("currency") or "INR"
        except Exception:
            # Yahoo metadata calls are flaky; never block chart loading for a display name.
            pass

        return SymbolMeta(
            symbol=ticker_symbol,
            market="NSE",
            benchmark_symbol=DEFAULT_NSE_BENCHMARK,
            name=str(name),
            currency=str(currency),
        )


def _normalize_history_df(raw: pd.DataFrame, start: date, end: date) -> pd.DataFrame:
    """Convert raw yfinance DataFrame into the strict `OHLCV_COLUMNS` contract."""
    if raw is None or raw.empty:
        return pd.DataFrame(columns=list(OHLCV_COLUMNS))

    df = raw.copy()
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    df = df.rename(columns=_RENAME_MAP)
    if "adj_close" not in df.columns and "close" in df.columns:
        df["adj_close"] = df["close"]

    # Convert DatetimeIndex (often tz-aware IST) to pure Python `date` objects.
    idx = pd.to_datetime(df.index)
    if getattr(idx, "tz", None) is not None:
        idx = idx.tz_localize(None)
    df["date"] = idx.date

    df = df.loc[:, list(OHLCV_COLUMNS)].copy()
    df = df[(df["date"] >= start) & (df["date"] <= end)]
    df = df.drop_duplicates(subset=["date"], keep="last")
    df = df.sort_values("date").reset_index(drop=True)
    return df
