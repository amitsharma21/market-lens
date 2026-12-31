"""Orchestrates lazy, incremental syncing from a MarketDataProvider into SQLite."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from backend.data.providers.base import (
    DEFAULT_NSE_BENCHMARK,
    MarketDataProvider,
    normalize_nse_symbol,
)
from backend.data.quality import DataQualityReport, check_ohlcv_quality
from backend.data.repository import MarketDataRepository

DEFAULT_HISTORY_YEARS = 5


@dataclass(frozen=True)
class SyncResult:
    """Summary of syncing one ticker (used by CLI and future API routes)."""

    symbol: str
    rows_fetched: int
    total_cached_rows: int
    cache_hit: bool
    latest_date: date | None
    quality: DataQualityReport


def sync_symbol(
    raw_symbol: str,
    provider: MarketDataProvider,
    repo: MarketDataRepository,
    *,
    years: int = DEFAULT_HISTORY_YEARS,
    today: date | None = None,
    sync_benchmark: bool = True,
) -> SyncResult:
    """Fetch only missing daily rows for `raw_symbol` and cache them in SQLite.

    - First time: fetches `years` of Daily candles (~1,250 rows for 5 years).
    - Already cached up to `today`: skips network completely (`cache_hit=True`).
    - Behind `today`: fetches only from `latest_date` onward (1-day overlap catches
      late end-of-day price/volume revisions safely via SQLite UPSERT).
    - Automatically ensures the Nifty 50 benchmark (`^NSEI`) is also synced.
    """
    symbol = normalize_nse_symbol(raw_symbol)
    as_of = today or date.today()

    if sync_benchmark and symbol != DEFAULT_NSE_BENCHMARK:
        sync_symbol(
            DEFAULT_NSE_BENCHMARK,
            provider,
            repo,
            years=years,
            today=as_of,
            sync_benchmark=False,
        )

    latest = repo.get_latest_date(symbol)
    if latest is not None and latest >= as_of:
        cached = repo.load_daily(symbol)
        return SyncResult(
            symbol=symbol,
            rows_fetched=0,
            total_cached_rows=len(cached),
            cache_hit=True,
            latest_date=latest,
            quality=check_ohlcv_quality(cached),
        )

    fetch_start = latest if latest is not None else as_of - timedelta(days=years * 365)
    df = provider.fetch_daily(symbol, start=fetch_start, end=as_of)

    quality = check_ohlcv_quality(df)
    if quality.has_errors:
        raise ValueError(f"Data quality check failed for {symbol}: {quality}")

    meta = repo.get_symbol_meta(symbol) or provider.get_symbol_meta(symbol)
    repo.upsert_symbol(meta, last_synced_at=as_of)
    written = repo.upsert_candles(symbol, df)

    cached = repo.load_daily(symbol)
    new_latest = repo.get_latest_date(symbol)
    return SyncResult(
        symbol=symbol,
        rows_fetched=written,
        total_cached_rows=len(cached),
        cache_hit=False,
        latest_date=new_latest,
        quality=check_ohlcv_quality(cached),
    )
