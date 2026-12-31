"""Swappable market data provider interface.

Rule (AGENTS.md): Only files inside `backend/data/providers/` may talk to
external data libraries like `yfinance`. Everything else depends on this
Protocol so we can swap providers later with zero changes to core logic.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Protocol, runtime_checkable

import pandas as pd

OHLCV_COLUMNS: tuple[str, ...] = (
    "date",
    "open",
    "high",
    "low",
    "close",
    "adj_close",
    "volume",
)

DEFAULT_NSE_BENCHMARK = "^NSEI"


@dataclass(frozen=True)
class SymbolMeta:
    """Static metadata describing a tracked NSE symbol or index."""

    symbol: str
    market: str  # "NSE" for v1
    benchmark_symbol: str  # "^NSEI" (Nifty 50)
    name: str
    currency: str  # "INR"


def normalize_nse_symbol(raw: str) -> str:
    """Normalize user input into a canonical NSE ticker string.

    Examples:
        "reliance"    -> "RELIANCE.NS"
        " TCS.ns "    -> "TCS.NS"
        "^nsei"       -> "^NSEI"   (index symbols keep leading '^' without '.NS')
    """
    cleaned = raw.strip().upper()
    if not cleaned:
        raise ValueError("Ticker symbol cannot be empty.")

    if cleaned.startswith("^") or cleaned.endswith(".NS"):
        return cleaned

    return f"{cleaned}.NS"


@runtime_checkable
class MarketDataProvider(Protocol):
    """Contract every market data adapter must satisfy."""

    def fetch_daily(self, symbol: str, start: date, end: date) -> pd.DataFrame:
        """Return daily OHLCV rows for `symbol` in [start, end] (inclusive).

        Returned DataFrame must contain `OHLCV_COLUMNS`, sorted ascending by
        `date`, with no duplicate dates.
        """
        ...

    def get_symbol_meta(self, symbol: str) -> SymbolMeta:
        """Return static metadata for `symbol`."""
        ...
