# Testing & Evals Strategy (`TESTING_AND_EVALS.md`)

How we guarantee **new code never breaks existing behavior** AND **our analysis is actually honest on real stocks**.

---

## Layer 1 — Unit Tests (`backend/tests/unit/`)
Test **code correctness & edge cases** on tiny, hand-calculated synthetic data (runs in `<1s`, zero network!).
- **Math accuracy:** Verify `SMA`, `RSI`, `ATR`, `Volume ratio` against hand-computed reference values to tight floating-point tolerance (`1e-6`).
- **Edge cases:** Fewer candles than lookback (`len < 200`), flat prices (zero range / zero division in RSI/ATR), zero-volume holidays, price gaps, split-adjusted vs raw continuity.
- **Resampling integrity:** Confirm `1W` / `1M` OHLCV rules (`open=first`, `high=max`, `low=min`, `close=last`, `volume=sum`).

## Layer 2 — Invariant / Anti-Look-Ahead Tests (`backend/tests/invariants/`)
The single most valuable test in any financial research codebase:
- **Truncation invariance:**
  1. Compute indicators, S/R zones, weekly tide, and signals on `candles[:T+1]`.
  2. Append extreme synthetic future candles (`+50%`, `-50%`) from `T+1` to `T+40`.
  3. Recompute with `as_of_date = date[T]`.
  4. Assert outputs at `T` are **identical**.
- **Weekly-bar leakage test:** Confirm a Wednesday `t` signal never sees Thursday/Friday of that same week.
- **Deterministic output:** Running the engine twice on identical input yields byte-for-byte identical JSON.

## Layer 3 — Contract & Static Checks
- **`ruff check backend`** — catches unused imports, style drift, and common bugs.
- **FastAPI `TestClient` tests** — verifies HTTP status codes, error handling (unknown ticker, insufficient history), and Pydantic response shapes.
- **`tsc --noEmit`** (from M5) — ensures frontend types stay synced with API contracts.

## Layer 4 — Domain Evals (`evals/`) — *Different From Unit Tests!*
Unit tests prove our code doesn't crash. **Evals prove our rules match reality.**

- **Frozen CSV fixtures (`evals/fixtures/`):** Real historical windows saved locally once so eval results *never* drift due to live Yahoo updates.
- **Labeled cases (`evals/cases.json`):** At least 15–20 hand-verified examples covering:
  - Clear `Followed Through` breakout (high volume, with tide)
  - Clear `bull_trap` (poke above resistance → snap back)
  - Clear `bear_trap` (sweep below support → sharp reversal)
  - `low_volume_break` that fizzled
  - `absorption` (huge volume, tiny body at key level)
  - `counter_tide` Daily signal fighting Weekly trend
  - `gap_shock` earnings/news gap
  - `index_override` (stock dropped simply because `SPY`/`^NSEI` tanked)
  - **Negative ("quiet") controls:** Boring normal days that must **NOT** fire false alarms
- **Runner (`make eval`):** Prints per-case pass/fail, aggregate accuracy, and exact diffs whenever we tweak thresholds in `backend/signals/config.py`.

## Single Regression Gate
From M1 onward, every milestone slice ends by running:
```bash
make check
```
Nothing moves forward on a red check.
