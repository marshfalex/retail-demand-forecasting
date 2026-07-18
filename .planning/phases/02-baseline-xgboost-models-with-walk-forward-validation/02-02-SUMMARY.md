---
phase: 02-baseline-xgboost-models-with-walk-forward-validation
plan: 02
subsystem: ml-models
tags: [seasonal-naive, baseline, forecasting, pandas, wape]

# Dependency graph
requires:
  - phase: 01-scaffold-data-ingestion-feature-engineering
    provides: "add_lag_features/GROUP_COLS (leakage-tested lag helper), Config dataclass with interim_path/models_dir"
provides:
  - "compute_baseline_lags(interim_df) -> DataFrame adding lag_7 and lag_364"
  - "predict_baseline(interim_df) -> tidy date/store/item/sales/lag_7/lag_364 frame (Plan 04 scoring surface)"
  - "run(cfg) writing models/baseline_params.json (headline/secondary baseline definition)"
affects: [02-04-evaluation-holdout-comparison, phase-03-evaluation]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Baseline lag computation is a Phase-2-local reuse of Phase 1's add_lag_features, never editing config.yaml's locked lag_days"

key-files:
  created: [src/forecasting/models/baseline.py, tests/test_baseline.py]
  modified: []

key-decisions:
  - "lag_364 computed explicitly via add_lag_features(..., [7, 364]) on interim (pre-dropna) data — never lag_365 — to preserve weekday alignment across leap days"
  - "predict_baseline returns the lag columns themselves as the forecast (no separate model fit needed for a pure lookup baseline)"

patterns-established:
  - "run(cfg) I/O wrapper shape: read from cfg-derived path, compute via pure function, mkdir(parents=True, exist_ok=True), write JSON/parquet — mirrors Phase 1's clean.py/build_features.py"

requirements-completed: [MODL-01]

# Metrics
duration: 20min
completed: 2026-07-18
---

# Phase 2 Plan 2: Seasonal-Naive Baseline Summary

**Seasonal-naive baseline (`lag_7` headline + `lag_364` secondary) computed via Phase 1's leakage-tested `add_lag_features`, with a test suite proving weekday-correct yearly lookback and full per-series forecast coverage.**

## Performance

- **Duration:** ~20 min
- **Started:** 2026-07-17T23:XX:XXZ
- **Completed:** 2026-07-18T00:07:05Z
- **Tasks:** 2 completed
- **Files modified:** 2 (both created)

## Accomplishments
- `compute_baseline_lags`/`predict_baseline`/`run(cfg)` implemented in `src/forecasting/models/baseline.py`, reusing Phase 1's `add_lag_features(GROUP_COLS, [7, 364])` on interim (pre-dropna) data
- `run(cfg)` records the baseline definition (`headline_baseline: lag_7`, `secondary_baseline: lag_364`) to `models/baseline_params.json`
- Test suite (`tests/test_baseline.py`) locks weekday-alignment correctness (`lag_364` vs. naive `lag_365` across the 2016 leap day) and proves zero-NaN coverage for every `(store, item)` series across the real 2017-07-01+ validation/holdout date range

## Task Commits

Each task was committed atomically:

1. **Task 1: Implement baseline.py (lag_7 + lag_364 lookup, MODL-01)** - `f4d9c2d` (feat)
2. **Task 2: test_baseline.py (weekday alignment + full-series coverage)** - `0179ca9` (test)

## Files Created/Modified
- `src/forecasting/models/baseline.py` - `compute_baseline_lags`, `predict_baseline`, `run(cfg)`; owns the seasonal-naive forecast, never touches `lag_365` or `config.yaml`'s `lag_days`
- `tests/test_baseline.py` - weekday-alignment test (contrasts `lag_364` with a naive 365-day shift), full-series coverage test (zero NaN on/after 2017-07-01), output-schema test

## Decisions Made
- Used a local 1826-row/series (2013-01-01 through 2017-12-31) dense fixture in `test_baseline.py` rather than reusing `conftest.py`'s `synthetic_sales_long_df` (which only spans ~800 days, ending ~2015-03) — the coverage test needed real history reaching the actual 2017-07-01 validation-window start, and `tests/test_baseline.py` was the plan's only file to modify (conftest.py was out of scope for this plan).

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- `models/baseline.py` is ready for Plan 04's identical-row holdout comparison against XGBoost (MODL-03) — `predict_baseline` already returns `lag_7`/`lag_364` alongside `date/store/item/sales`, the exact shape needed for WAPE/RMSE scoring.
- No blockers. `baseline_params.json` is only written when `run(cfg)` is invoked (not yet called by any pipeline entrypoint in this plan) — Plan 04 or a CLI wiring task will call it.

---
*Phase: 02-baseline-xgboost-models-with-walk-forward-validation*
*Completed: 2026-07-18*

## Self-Check: PASSED

- FOUND: src/forecasting/models/baseline.py
- FOUND: tests/test_baseline.py
- FOUND: .planning/phases/02-baseline-xgboost-models-with-walk-forward-validation/02-02-SUMMARY.md
- FOUND: f4d9c2d (feat commit)
- FOUND: 0179ca9 (test commit)
- FOUND: d8e3b3c (docs/summary commit)
