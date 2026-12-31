# Architecture (`ARCHITECTURE.md`)

**Principle:** Strict separation of **pure deterministic math**, **post-hoc outcome scoring**, **data I/O**, and **clean UI presentation**.

---

## 1. Layered System Diagram

```text
┌────────────────────────────────────────────────────────────────┐
│  Frontend  (React + TypeScript + Vite + lightweight-charts)    │
│  Clean chart · Toggleable lines · Signal dots · 4-card panel   │
└───────────────────────────────▲────────────────────────────────┘
                                │ REST JSON (FastAPI + Pydantic)
┌───────────────────────────────┴────────────────────────────────┐
│  Application Layer  (`backend/app/services/`)                  │
│  Orchestrates: load candles → compute lines → detect signals   │
│                → score outcomes → attach footprints & copy     │
└──────▲────────────────▲──────────────────▲─────────────────────┘
       │                │                  │
┌──────┴───────┐ ┌──────┴────────┐ ┌───────┴──────────┐
│ Pure Engine  │ │ Outcome &     │ │ Explainer        │
│ indicators/  │ │ Footprint     │ │ (Deterministic   │
│ signals/     │ │ outcomes/     │ │ plain-English    │
│ (as_of only, │ │ (reads t+1..  │ │ templates — no   │
│  zero I/O)   │ │  t+20 only)   │ │ LLM needed)      │
└──────────────┘ └───────────────┘ └──────────────────┘
                                           │
                                  ┌────────▼────────┐
                                  │ Data Repository │
                                  │ SQLite cache    │
                                  └────────▲────────┘
                                           │
                                  ┌────────┴────────┐
                                  │ Data Provider   │
                                  │ (Protocol +     │
                                  │  yfinance impl) │
                                  └─────────────────┘
```

---

## 2. The Single Most Important Boundary: Time Separation

To make look-ahead bugs **structurally impossible**:
1. **`backend/indicators/` & `backend/signals/`** only receive candles up to index `t` (`candles.iloc[:t+1]`) and optional higher-timeframe context strictly completed on or before date `t`.
   - *Watch out for subtle weekly-bar leakage!* When computing the Weekly trend at a Wednesday `t`, only use **closed prior weeks** (or a weekly candle truncated to Wednesday `t`), never Friday's future close!
2. **`backend/outcomes/`** is the **only** module allowed to read candles after date `t` (`t+1..t+20`) to judge `Followed Through` / `Failed` / `Choppy` and confirm multi-day trap reversals.

---

## 3. Planned Directory Layout

```text
market-lens/
├── backend/
│   ├── data/
│   │   ├── providers/
│   │   │   ├── base.py         # MarketDataProvider protocol
│   │   │   └── yfinance_provider.py
│   │   ├── repository.py       # SQLite schema & incremental cache
│   │   ├── resample.py         # Daily -> Weekly / Monthly (consistent!)
│   │   └── quality.py          # Duplicate/gap/NaN/zero-volume checks
│   ├── indicators/             # Pure math, zero I/O (hand-written & tested)
│   │   ├── trend.py            # SMA, EMA, slope
│   │   ├── momentum.py         # RSI (Wilder's smoothing)
│   │   ├── volatility.py       # ATR (14)
│   │   ├── volume.py           # Volume ratio vs 20d avg
│   │   └── levels.py           # Swing highs/lows & S/R zone clustering
│   ├── signals/                # Pure rules using as_of_date only
│   │   ├── config.py           # All tunable thresholds in one place
│   │   ├── detector.py         # Textbook signal detectors
│   │   └── mtf.py              # Higher-timeframe ("Big Tide") context
│   ├── outcomes/               # Post-signal scoring & trap footprints
│   │   ├── scorer.py           # t+5 / t+10 / t+20 evaluation
│   │   └── footprints.py       # Bull/bear trap, absorption, gap, index override
│   ├── explainer/
│   │   └── templates.py        # Plain-English 4-card explanation generator
│   ├── app/
│   │   ├── main.py             # FastAPI app
│   │   ├── schemas.py          # Pydantic response contracts
│   │   └── routes.py           # /symbols, /chart, /analysis endpoints
│   └── tests/                  # pytest unit + invariant + API tests
├── evals/
│   ├── fixtures/               # Frozen historical CSV slices
│   ├── cases.json              # Hand-labeled real setups
│   └── run.py                  # Regression scorecard runner
└── frontend/                   # Created in Milestone 5
```

---

## 4. Core SQLite Tables (Initial)
- `symbols` (`symbol` PK, `market` [`NSE`], `benchmark_symbol` [`^NSEI`], `name`, `currency` [`INR`], `last_synced_at`)
- `candles_daily` (`symbol`, `date` composite PK, `open`, `high`, `low`, `close`, `adj_close`, `volume`)
- `events` *(reserved for future earnings/notes — empty in M1–M4)*: (`id` PK, `symbol`, `date`, `kind`, `note`)

*(Price series note: store both raw `close` and `adj_close` from Day 1 so we handle stock splits and dividends transparently and check which series matches historical visual charts.)*

---

## 5. Planned API Endpoints (Minimal)
- `GET /api/health` → liveness check
- `GET /api/chart/{symbol}?timeframe=1D|1W|1M&years=3` → OHLCV candles + active indicator overlays + S/R zones + signal dots with outcome color
- `GET /api/analysis/{symbol}?date=YYYY-MM-DD` → full 4-card **Theory vs. Reality** breakdown for a clicked signal/candle
- `GET /api/scorecard/{symbol}` → aggregate counts (`Followed Through` / `Failed` / `Choppy`, split by `With Tide` vs `Against Tide` and by footprint)
