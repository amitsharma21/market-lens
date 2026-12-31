# Milestones (`MILESTONES.md`)

No fake deadlines—move to the next milestone **only when every Definition of Done box is checked** and you understand the core logic we just built.

---

## M0 — Design & Guardrails *(Current)*
- [x] `AGENTS.md`, `SPEC.md`, `ARCHITECTURE.md`, `MILESTONES.md`, `TESTING_AND_EVALS.md`, `ADR-001`
- [x] Repo initialized with `git init` and `.gitignore`
- [ ] **Owner review:** Confirm default thresholds in `SPEC.md`, stack in `ADR-001`, and non-goals.

## M1 — Data Foundation (`backend/data/`)
**Goal:** Reliable, on-demand cached, quality-checked Daily candles (5-year default window) + clean `1W`/`1M` resampling for **Indian NSE** stocks.
- [x] Python `.venv` + `pytest` + `ruff` configured (`pyproject.toml`) — *Python 3.11 via `uv`*
- [x] `MarketDataProvider` protocol + `yfinance` adapter
- [x] SQLite repository with lazy per-ticker fetch + incremental sync (fetch only missing newer dates!)
- [x] Data-quality checker (missing dates, NaN, `high < low`, zero-volume flags)
- [x] `Daily -> Weekly / Monthly` resampler + unit tests
- [x] Benchmark index mapping (`NSE -> ^NSEI`, fetched once and reused)
- [x] **Done when:** CLI fetches `RELIANCE.NS`, `TCS.NS`, and `^NSEI` into SQLite, second run hits cache cleanly, and `make check` passes.

## M2 — Pure Indicator & Level Engine (`backend/indicators/`)
**Goal:** Hand-written, transparent, unit-tested math for the 5 core indicators.
- [ ] `SMA 50/200` + slope
- [ ] `RSI (14)` using Wilder's smoothing (verified against known reference values)
- [ ] `ATR (14)`
- [ ] `Volume vs. 20-day avg` ratio
- [ ] Swing High/Low detection (strict confirmation delay of `k = 5` bars — zero leakage!)
- [ ] Support/Resistance zone clustering
- [ ] **Look-ahead invariant test** proving future candles never alter past values
- **Done when:** Every indicator passes synthetic + edge-case tests and you can explain what each formula measures in plain English.

## M3 — Theory vs. Reality Engine + Evals (`signals/`, `outcomes/`, `explainer/`, `evals/`)
**Goal:** The heart of the app—detect signals, score real outcomes, detect trap footprints, and verify on frozen historical slices.
- [ ] Centralized thresholds in `backend/signals/config.py`
- [ ] Higher-timeframe (`1W`) tide check **without** partial-week future leakage
- [ ] 4 textbook signal detectors (`SPEC.md §3B`)
- [ ] `t+5 / t+10 / t+20` outcome scorer (`Followed Through` / `Failed` / `Choppy`)
- [ ] Observable footprint detector (`volume_shocker`, `low_volume_break`, `bull_trap`, `bear_trap`, `absorption`, `gap_shock`, `index_override`, `counter_tide`)
- [ ] Deterministic plain-English 4-card explanation templates
- [ ] Frozen `evals/fixtures/` (15+ real labeled cases across NSE stocks, including quiet "no-signal" cases) + `evals/run.py`
- **Done when:** `make check` (including `make eval`) runs cleanly and prints honest precision/failure stats.

## M4 — Backend API (`backend/app/`)
**Goal:** Thin, typed FastAPI layer serving the engine to any UI.
- [ ] Pydantic response schemas (`schemas.py`)
- [ ] `/api/health`, `/api/chart/{symbol}`, `/api/analysis/{symbol}`, `/api/scorecard/{symbol}`
- [ ] API contract tests via FastAPI `TestClient`
- **Done when:** You can inspect JSON for `RELIANCE.NS` via Swagger UI (`/docs`) and all tests pass.

## M5 — Clean Interactive UI (`frontend/`)
**Goal:** Calm, uncluttered chart interface you actually enjoy using.
- [ ] React + TypeScript + Vite + TradingView `lightweight-charts`
- [ ] Top bar: ticker picker (with NSE presets like `RELIANCE.NS`, `TCS.NS`, `INFY.NS`), `1D / 1W / 1M` toggle, **Scorecard pill**
- [ ] Main chart: candlesticks + toggleable `SMA 50/200`, `S/R zones`, `Volume`, `RSI` + outcome-colored signal dots
- [ ] Right panel: clean 4-card **Theory vs. Reality** breakdown on dot click
- [ ] `tsc --noEmit` wired into `make check`
- **Done when:** Clicking any green/red/amber dot on a real stock shows a crisp, readable explanation with zero visual clutter.

## M6 — Future Research & Hardening (Optional, Open-Ended)
- [ ] Trendline auto-detection & chart drawing
- [ ] Replay mode (hide future candles, guess what happens next, then reveal!)
- [ ] Earnings/event annotations (manual notes + free public calendar if reliable)
- [ ] Cross-stock scorecard comparison & threshold tuning experiments
- [ ] Only *after* all the above: exploratory statistical / ML probability experiments
