.PHONY: help test lint typecheck eval check

help:
	@echo "Market Lens commands (activated progressively from M1-M5):"
	@echo "  make test       Run backend unit & invariant tests (M1+)"
	@echo "  make lint       Run Python linter/formatter checks (M1+)"
	@echo "  make typecheck  Run frontend TypeScript check (M5+)"
	@echo "  make eval       Run frozen historical Theory-vs-Reality evals (M3+)"
	@echo "  make check      Run all active regression checks"

test:
	@if [ -d backend/tests ]; then .venv/bin/pytest backend/tests -q; else echo "No backend tests yet (starts in M1)."; fi

lint:
	@if [ -d backend ]; then .venv/bin/ruff check backend; else echo "No backend code yet (starts in M1)."; fi

typecheck:
	@if [ -f frontend/tsconfig.json ]; then cd frontend && npx tsc --noEmit; else echo "No frontend yet (starts in M5)."; fi

eval:
	@if [ -f evals/run.py ]; then .venv/bin/python -m evals.run; else echo "No eval runner yet (starts in M3)."; fi

check: lint test typecheck eval
