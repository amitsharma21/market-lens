"""Minimal CLI to fetch, validate, and inspect NSE stocks in the local SQLite cache.

Usage:
    .venv/bin/python -m backend.data.cli RELIANCE.NS TCS.NS
"""

from __future__ import annotations

import argparse
from pathlib import Path

from backend.data.providers.yfinance_provider import YFinanceProvider
from backend.data.repository import DEFAULT_DB_PATH, MarketDataRepository
from backend.data.sync import DEFAULT_HISTORY_YEARS, sync_symbol


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Sync NSE daily candles into local SQLite.")
    parser.add_argument("symbols", nargs="+", help="NSE tickers (e.g. RELIANCE.NS or reliance)")
    parser.add_argument(
        "--years",
        type=int,
        default=DEFAULT_HISTORY_YEARS,
        help=f"History window on first fetch (default: {DEFAULT_HISTORY_YEARS} years)",
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_DB_PATH,
        help=f"SQLite file path (default: {DEFAULT_DB_PATH})",
    )
    args = parser.parse_args(argv)

    provider = YFinanceProvider()
    repo = MarketDataRepository(args.db)

    for raw in args.symbols:
        result = sync_symbol(raw, provider, repo, years=args.years)
        status = "CACHE" if result.cache_hit else f"FETCHED {result.rows_fetched}"
        warn_count = len(result.quality.zero_volume_dates)
        warn_note = f" | zero-vol warnings: {warn_count}" if warn_count else ""
        print(
            f"{result.symbol:<14} {status:<14} "
            f"total={result.total_cached_rows:<5} latest={result.latest_date}{warn_note}"
        )

    size_kb = args.db.stat().st_size / 1024 if args.db.exists() else 0.0
    print(f"DB: {args.db} ({size_kb:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
