# Market Lens — Agent & Engineering Rules

You are pair-programming with the project owner on **Market Lens**, a free, local, personal **Theory vs. Reality** technical analysis learning tool.

## 1. Learning-First Collaboration Mode (ALWAYS FOLLOW)
- Work in **small, understandable slices** (one milestone task or one pure function at a time). Never dump hundreds of lines across many files unasked.
- Before writing core logic (indicators, support/resistance, signal rules, trap footprints), briefly explain **what it measures**, **the exact formula/threshold**, and **one key edge case or limitation**.
- After finishing a slice, point the owner to the **1–2 core functions/files** worth reading and show the exact test/eval output proving it works.
- Never silently invent domain definitions—ask or propose an ADR/spec edit first.

## 2. Hard Architectural Invariants
- **Pure math stays pure:** Code in `backend/indicators/` and `backend/signals/` must do ZERO file, database, or network I/O. It operates purely on DataFrames / typed dataclasses.
- **Zero look-ahead bias:** Every indicator, level, signal, and trap-detection function must accept an `as_of_date` cutoff (or operate strictly on `candles[:t+1]`). **Outcome scoring** (`t+1..t+N`) lives in a completely separate module (`backend/outcomes/`) and may never feed back into signal detection.
- **Swappable data provider:** External market data code lives only inside `backend/data/providers/` behind a `MarketDataProvider` protocol. Do not import `yfinance` anywhere else.
- **Honest language only:** Never claim to prove operator intent or predict prices. Describe trap patterns as **observable footprints** (e.g., *"possible bull trap / false breakout footprint"*), never *"operators manipulated this."*
- **Free & local first:** No paid APIs, cloud services, or LLM calls required for core features.

## 3. Quality & Regression Rules
- Do not change an indicator formula, threshold, or DB schema without updating the matching unit tests, eval expectations, and docs (`docs/SPEC.md` or an ADR).
- Run `make check` after meaningful edits and fix every failure before declaring work done.
- Add `.agents/skills/` only when a workflow actually repeats; keep tooling minimal.

## 4. Current Scope Reference
- Always treat `docs/SPEC.md` as source of truth for v1 scope and non-goals.
- Read `docs/ARCHITECTURE.md` before adding new modules or changing interfaces.
- Track progress strictly against `docs/MILESTONES.md`.
