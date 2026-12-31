"""SQLite storage repository for cached NSE OHLCV history and metadata.

Schema matches `docs/ARCHITECTURE.md §4`:
- `symbols`: tracked tickers & benchmark mapping (`^NSEI`).
- `candles_daily`: composite PK `(symbol, date)` so duplicate rows are impossible.
- `events`: reserved empty table for future earnings/manual catalyst notes.
"""

from __future__ import annotations

import sqlite3
from datetime import date
from pathlib import Path

import pandas as pd

from backend.data.providers.base import OHLCV_COLUMNS, SymbolMeta

DEFAULT_DB_PATH = Path("data/market_lens.db")

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS symbols (
    symbol TEXT PRIMARY KEY,
    market TEXT NOT NULL,
    benchmark_symbol TEXT NOT NULL,
    name TEXT NOT NULL,
    currency TEXT NOT NULL,
    last_synced_at TEXT
);

CREATE TABLE IF NOT EXISTS candles_daily (
    symbol TEXT NOT NULL,
    date TEXT NOT NULL,
    open REAL NOT NULL,
    high REAL NOT NULL,
    low REAL NOT NULL,
    close REAL NOT NULL,
    adj_close REAL NOT NULL,
    volume INTEGER NOT NULL,
    PRIMARY KEY (symbol, date),
    FOREIGN KEY (symbol) REFERENCES symbols (symbol)
);

CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol TEXT NOT NULL,
    date TEXT NOT NULL,
    kind TEXT NOT NULL,
    note TEXT NOT NULL,
    FOREIGN KEY (symbol) REFERENCES symbols (symbol)
);
"""


class MarketDataRepository:
    """Thin SQLite wrapper storing daily OHLCV history locally."""

    def __init__(self, db_path: Path | str = DEFAULT_DB_PATH) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(_SCHEMA_SQL)

    def upsert_symbol(self, meta: SymbolMeta, last_synced_at: date | None = None) -> None:
        synced_str = last_synced_at.isoformat() if last_synced_at else None
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO symbols (
                    symbol, market, benchmark_symbol, name, currency, last_synced_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(symbol) DO UPDATE SET
                    market = excluded.market,
                    benchmark_symbol = excluded.benchmark_symbol,
                    name = excluded.name,
                    currency = excluded.currency,
                    last_synced_at = COALESCE(excluded.last_synced_at, symbols.last_synced_at)
                """,
                (
                    meta.symbol,
                    meta.market,
                    meta.benchmark_symbol,
                    meta.name,
                    meta.currency,
                    synced_str,
                ),
            )

    def upsert_candles(self, symbol: str, df: pd.DataFrame) -> int:
        """Insert or update daily OHLCV rows for `symbol`. Returns row count written."""
        if df.empty:
            return 0

        rows = [
            (
                symbol,
                d.isoformat() if isinstance(d, date) else str(d),
                float(o),
                float(h),
                float(low),
                float(c),
                float(ac),
                int(v),
            )
            for d, o, h, low, c, ac, v in df.loc[:, list(OHLCV_COLUMNS)].itertuples(
                index=False, name=None
            )
        ]

        with self._connect() as conn:
            conn.executemany(
                """
                INSERT INTO candles_daily
                    (symbol, date, open, high, low, close, adj_close, volume)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(symbol, date) DO UPDATE SET
                    open = excluded.open,
                    high = excluded.high,
                    low = excluded.low,
                    close = excluded.close,
                    adj_close = excluded.adj_close,
                    volume = excluded.volume
                """,
                rows,
            )
        return len(rows)

    def get_latest_date(self, symbol: str) -> date | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT MAX(date) AS max_date FROM candles_daily WHERE symbol = ?",
                (symbol,),
            ).fetchone()
        if row is None or row["max_date"] is None:
            return None
        return date.fromisoformat(row["max_date"])

    def get_symbol_meta(self, symbol: str) -> SymbolMeta | None:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT symbol, market, benchmark_symbol, name, currency
                FROM symbols
                WHERE symbol = ?
                """,
                (symbol,),
            ).fetchone()
        if row is None:
            return None
        return SymbolMeta(
            symbol=row["symbol"],
            market=row["market"],
            benchmark_symbol=row["benchmark_symbol"],
            name=row["name"],
            currency=row["currency"],
        )

    def load_daily(
        self,
        symbol: str,
        start: date | None = None,
        end: date | None = None,
    ) -> pd.DataFrame:
        """Load cached daily OHLCV rows ascending by date."""
        clauses = ["symbol = ?"]
        params: list[str] = [symbol]
        if start is not None:
            clauses.append("date >= ?")
            params.append(start.isoformat())
        if end is not None:
            clauses.append("date <= ?")
            params.append(end.isoformat())

        where_sql = " AND ".join(clauses)
        query = f"""
            SELECT date, open, high, low, close, adj_close, volume
            FROM candles_daily
            WHERE {where_sql}
            ORDER BY date ASC
        """
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()

        if not rows:
            return pd.DataFrame(columns=list(OHLCV_COLUMNS))

        df = pd.DataFrame([dict(r) for r in rows], columns=list(OHLCV_COLUMNS))
        df["date"] = df["date"].map(date.fromisoformat)
        return df
