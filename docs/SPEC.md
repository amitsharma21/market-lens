# Market Lens — v1 Specification (`SPEC.md`)

**Status:** Draft for owner review (Milestone 0)
**Goal:** Help the owner *genuinely learn* how technical analysis works in practice by comparing **what textbook theory predicts** against **what actually happened**—with zero hype, zero jargon walls, and \$0/month running cost.

---

## 1. Core User Flow (v1)
1. Pick an **Indian NSE** stock ticker (e.g., `RELIANCE.NS`, `TCS.NS`, `INFY.NS`) — benchmark index: **`^NSEI`** (Nifty 50). *(US/other markets are intentionally deferred from v1; our provider adapter makes adding them later easy.)*
2. Default fetch is **on-demand only** (never bulk-downloading all NSE stocks): **5 years of Daily (`1D`) OHLCV** rows (`date, open, high, low, close, adj_close, volume`) — roughly **~1,250 rows (~100 KB) per stock**, cached in SQLite and updated incrementally.
3. Default chart opens on **Daily (`1D`)** candles, with toggles for **Weekly (`1W`)** and **Monthly (`1M`)** (resampled cleanly from Daily data).
3. Chart displays **only 5 non-redundant elements** (toggleable so the screen stays clean):
   - `SMA 50` & `SMA 200` (medium & long trend)
   - `Support / Resistance` zones (past-only swing clusters)
   - `RSI (14)` sub-chart (momentum)
   - `Volume` vs. `20-day avg` sub-chart (participation)
   - `ATR (14)` (used behind the scenes to judge "normal vs. unusual" move size)
4. Signal dots appear directly on the chart, color-coded by **outcome**:
   - **Green:** Theory **Followed Through**
   - **Red:** Theory **Failed** (potential fakeout / trap)
   - **Amber:** **Mixed / Choppy**
5. Clicking any signal dot opens a clean **4-card Theory vs. Reality panel**:
   1. **Big Picture & Lines:** Daily trigger + **Higher-Timeframe Tide** (`Weekly` / `Monthly` trend: `With Tide` vs. `Against Tide`).
   2. **What Textbook Theory Expected:** Plain-English expectation formed *strictly at date `t`*.
   3. **What Actually Happened:** Real `%` move over `5`, `10`, and `20` trading days + outcome label.
   4. **Observable Footprints (Why It Likely Happened):** Evidence-based markers (volume ratio, wick rejection, absorption, gap shock, index move) — always labeled as **observable patterns, never proof of operator intent**.
6. A compact **Scorecard pill** summarizes history for the selected stock (e.g., `14 signals · 5 followed through · 6 failed · 3 choppy`, plus `With Tide` vs. `Against Tide` split).

---

## 2. Explicit Non-Goals (v1)
To stay focused and honest, v1 will **NOT** include:
- **No US / global markets in v1** (focus strictly on NSE + `^NSEI` first)
- **No bulk universe scraping** (only fetch tickers the owner explicitly asks for)
- Buy/sell alerts, trading recommendations, or "AI price prediction"
- Live streaming ticks or intraday (`1m`/`5m`/`15m`/`1h`) charts
- Automated order execution or broker logins
- Paid data APIs, cloud hosting, user accounts, or LLM API calls
- News scraping / sentiment (we reserve an optional `events` slot for earnings/notes later)
- Claiming to identify specific "operators" or "big players" by name

---

## 3. Initial v1 Definitions (Tunable Later via Evals!)

> **Owner review note:** These starting numbers are sensible defaults so everything is measurable and testable. Every threshold lives in **one config file** so we can tune them against `evals/` later.

### A. Market Structure & Levels (`as_of_date` only)
- **Swing High / Low:** A candle whose high (or low) is strictly higher (or lower) than `k = 5` candles on *both* sides. *(Confirmed only after `k` later candles close — never before!)*
- **Support / Resistance Zone:** Cluster swing points within `±1.5%` (or `±0.5 × ATR`) of each other with at least **2 touches**.
- **Higher-Timeframe Tide (`1W`):**
  - `UP`: Weekly close > Weekly `SMA 20` and `SMA 20` slope is rising
  - `DOWN`: Weekly close < Weekly `SMA 20` and `SMA 20` slope is falling
  - `SIDEWAYS`: Anything else

### B. Initial Textbook Signals (Start with 4 Clean Signals)
1. **Resistance Breakout (Bullish):** Close > Resistance zone upper edge (previous close was inside/below).
2. **Support Breakdown (Bearish):** Close < Support zone lower edge (previous close was inside/above).
3. **Support Bounce Attempt (Bullish):** Low touches/enters Support zone while `RSI (14) <= 35` and candle closes green / back above zone bottom.
4. **Resistance Rejection Attempt (Bearish):** High touches/enters Resistance zone while `RSI (14) >= 65` and candle closes red / back below zone top.

### C. Outcome Scoring (Evaluated Separately at `t+5`, `t+10`, `t+20`)
Using a **volatility-adjusted move** (`1.5 × ATR(14)` at date `t` — fair across calm blue-chips and volatile mid-caps!):
- **Primary window:** `t+10` trading days (also display `t+5` and `t+20` for context).
- **Followed Through:** Price moved in textbook direction by at least `+1.5 × ATR` and stayed on the right side of the broken level (or hit target before breaking `-1.0 × ATR` the wrong way).
- **Failed:** Price reversed against textbook direction by at least `-1.0 × ATR` (or closed back across the broken level by `≥ 0.5 × ATR`).
- **Mixed / Choppy:** Neither threshold hit cleanly within 10 trading days.

### D. Observable Footprints ("Why It Likely Diverged")
| Footprint ID | Plain-English Label | Starting Detection Rule |
|---|---|---|
| `volume_shocker` | Volume Shocker | `Volume >= 2.5 × 20-day avg volume` |
| `low_volume_break` | Weak Volume (No Backing) | Breakout/breakdown with `Volume < 1.0 × 20-day avg` |
| `bull_trap` | Bull Trap Footprint | Poked above resistance, left upper wick `>= 50%` of range **or** closed back below resistance within `1–3` days |
| `bear_trap` | Bear Trap / Liquidity Sweep | Spiked below support, left lower wick `>= 50%` of range **or** snapped back above support within `1–3` days |
| `absorption` | Absorption / Churn | `Volume >= 2.0 × avg` **and** candle body `<= 0.5 × ATR` at a key level |
| `gap_shock` | Gap Shock | `|Open_t - Close_{t-1}| >= 1.5 × ATR` |
| `index_override` | Broad Market Override | Benchmark index (`^NSEI` — Nifty 50) moved `>= 1.5%` in the *outcome* direction on trigger day (or same direction over `t+10` explaining a stock setup failure) |
| `counter_tide` | Fighting the Big Tide | Daily signal opposes the `Weekly` trend (`UP` vs `DOWN`) |

*(Note: `bull_trap` and `bear_trap` confirmations over `1–3` post-trigger candles are strictly classified inside the **Outcome/Footprint** layer, never inside the `as_of_date` signal trigger itself.)*

---

## 4. Success Criteria for v1
- Load any requested Indian NSE stock in under ~3 seconds on first fetch (and `< 100 ms` from local SQLite cache afterward).
- Zero look-ahead violations (`make test` enforces this automatically).
- Frozen eval suite (`make eval`) passes with transparent precision/failure reporting on at least **15 hand-labeled real historical cases**.
- The owner understands every indicator formula, signal rule, and footprint label well enough to explain them out loud without jargon.
