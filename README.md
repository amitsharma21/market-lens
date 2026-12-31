# Market Lens

A free, local **Theory vs. Reality** technical analysis learning tool for US and Indian (NSE) stocks.

Instead of blindly dumping 20 indicators, Market Lens:
1. Draws a small, clean set of lines (`SMA 50/200`, `Support/Resistance`, `RSI 14`, `Volume baseline`, `ATR 14`) using **past-only data**.
2. Logs what **textbook theory** expected at a signal date (plus **Weekly/Monthly "Big Picture"** alignment).
3. Scores what **actually happened** over the next `N` trading days (`Followed Through`, `Failed`, or `Choppy`).
4. Highlights **observable footprints** that explain why a move likely worked or failed (bull/bear traps, volume shockers, absorption, weak-volume breakouts, gap shocks, or broad index override).

## Status
**Milestone 0 (Day 0):** Specs, architecture, ADRs, and guardrails complete. No application code yet.

## Read First
- [`docs/SPEC.md`](docs/SPEC.md) — What we're building, exact definitions, and explicit non-goals.
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — Layer boundaries, zero look-ahead design, and data model.
- [`docs/MILESTONES.md`](docs/MILESTONES.md) — Incremental plan (`M0` → `M6`).
- [`docs/TESTING_AND_EVALS.md`](docs/TESTING_AND_EVALS.md) — How we prevent regressions and score real-world accuracy.
- [`docs/adr/001-tech-stack.md`](docs/adr/001-tech-stack.md) — Why each tool was chosen (cost: \$0/month).
- [`AGENTS.md`](AGENTS.md) — Engineering and learning-mode rules for Antigravity.
