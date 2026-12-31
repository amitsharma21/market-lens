# ADR-001: Tech Stack & Cost Boundary

- **Status:** Proposed (pending owner review)
- **Date:** 2026-12-31
- **Cost Target:** **\$0 / month** (100% local, free, open-source)

## Context
Market Lens is a long-term personal hobby project to learn both software engineering and real-world technical analysis ("Theory vs. Reality") for **Indian (NSE)** stocks first. It must stay clean, testable, beginner-readable, and free of paid subscriptions.

## Decision

| Layer | Chosen Technology | Why Chosen | Main Trade-off | Future Swap Point |
|---|---|---|---|---|
| **Backend & Math Engine** | **Python 3.12 + FastAPI + `pandas`/`numpy` + Pydantic** | Best ecosystem for numerical work, testing, and future statistical/ML work; clean typed REST boundary. | Slightly slower than Rust/C++ (irrelevant for single-user daily charts). | None needed for years. |
| **Indicators** | **Hand-written pure Python/pandas functions** | Owner actually learns how `RSI`, `ATR`, `S/R`, and traps work instead of trusting a black box. | Slightly more code to write & verify upfront (mitigated by unit tests). | Can cross-check against `TA-Lib` / `pandas-ta` in tests if desired. |
| **Database** | **SQLite** (single local file behind `repository.py`) | Zero setup, zero server process, ideal for cached OHLCV + future notes/events. | Not built for high-concurrency multi-user writes. | Swap OHLCV to **DuckDB / Parquet** inside `repository.py` if analyzing thousands of symbols later. |
| **Market Data** | **`yfinance`** behind `MarketDataProvider` protocol | Free, no API key, supports Indian NSE stocks (`RELIANCE.NS`) + Nifty 50 (`^NSEI`) daily history for personal study. | Unofficial scraper; rate limits or schema quirks; limited intraday history; *personal/hobby use only*. | Swap adapter in `backend/data/providers/` (e.g., Zerodha Kite, Upstox, Angel One, or Polygon for US later) with zero core changes. |
| **Frontend & Charts** | **React + TypeScript + Vite + TradingView `lightweight-charts`** | Purpose-built fast financial candlestick UI with overlays, markers, crosshairs, and click interactions. | More setup than pure-Python Streamlit. | Worth it: Streamlit becomes cramped quickly for custom chart interactions and clean UI. |
| **Quality & Evals** | **`pytest` + `ruff` + `tsc --noEmit` + custom frozen `evals/`** | Fast local feedback loop preventing regressions and look-ahead bugs. | Small upfront discipline cost. | Add GitHub Actions CI only if repo goes remote. |
| **Explanations** | **Deterministic plain-English templates** | Free (\$0 tokens), repeatable, fast, zero hallucination, testable in `evals/`. | Less poetic prose than an LLM. | Optional local/API phrasing layer *only on top of verified facts* later. |

## Consequences
- **Positive:** \$0 recurring cost, runs completely offline once tickers are cached, zero lock-in to unofficial data sources, strict testability.
- **Accepted risk:** `yfinance` can occasionally lag or rate-limit requests—mitigated by aggressive local SQLite caching + incremental updates + data-quality checks.
