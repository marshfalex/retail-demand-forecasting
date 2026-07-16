---
phase: 01-scaffold-data-ingestion-feature-engineering
plan: 04
subsystem: features
tags: [pandas, feature-engineering, time-series-split, leakage-prevention]

# Dependency graph
requires:
  - phase: 01-01
    provides: project scaffold, config.yaml, Config dataclass loader
provides:
  - "train_val_holdout_split(df, cfg) — single chronological cutoff owner (FEAT-02)"
  - "build_features(df, cfg) — calendar/lag/rolling feature matrix, grouped and shifted (FEAT-01)"
affects: [01-05, phase-02-models, phase-03-evaluation]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Single cutoff owner: all train/validation/holdout date boundaries live only in Config, consumed exclusively by split.py"
    - "Shift-before-rolling: compute groupby(...).shift(1) once per group, then derive all rolling windows from that shifted series to guarantee no same-row/future leakage"

key-files:
  created:
    - src/forecasting/features/split.py
    - src/forecasting/features/build_features.py
    - tests/test_build_features.py
  modified: []

key-decisions:
  - "Rolling std uses ddof default (pandas Series.rolling(w).std(), sample std) — no explicit ddof override, matches pandas default and D-06's mean+std-only scope"
  - "Calendar features limited to dayofweek, month, day, weekofyear, dayofyear — no holiday package per CONTEXT discretion"

patterns-established:
  - "Pattern: feature builder helpers (add_calendar_features, add_lag_features, add_rolling_features) are pure functions composed by build_features(), each independently testable"

requirements-completed: [FEAT-01, FEAT-02]

# Metrics
duration: 25min
completed: 2026-07-16
---

# Phase 01 Plan 04: Split & Feature Engineering Summary

**Single chronological split owner (train/validation/holdout from Config only) and a leakage-safe calendar+lag+rolling feature builder using shift-before-rolling per (store,item) group.**

## Performance

- **Duration:** ~25 min (continuation session; picked up a prior committed RED test)
- **Started:** 2026-07-16T18:10:00Z (approx, continuation)
- **Completed:** 2026-07-16T18:34:15Z
- **Tasks:** 2/2
- **Files modified:** 3 (2 created source files, 1 created test file — plus 1 test file committed by prior session)

## Accomplishments
- `train_val_holdout_split(df, cfg)` is the only place train/validation/holdout cutoffs are applied — dates sourced exclusively from `Config`, zero literal `2017-` dates in the module
- `build_features(df, cfg)` produces calendar (dayofweek, month, day, weekofyear, dayofyear), lag (1/7/14/28/365), and rolling (7/28 mean+std) features, all computed per `(store, item)` group with shift-before-rolling, then drops rows with any NaN in the generated lag/rolling columns
- Prior session's RED test (`tests/test_split.py`, commit `03fb9bf`) now passes (GREEN)
- New RED/GREEN cycle completed for `build_features.py`: `tests/test_build_features.py` added failing, then made to pass

## Task Commits

Each task was committed atomically:

1. **Task 1: split.py — single chronological cutoff owner (FEAT-02)** - `8496209` (feat) — GREEN for pre-existing RED test `03fb9bf`
2. **Task 2: build_features.py — calendar/lag/rolling per group, shift-before-rolling (FEAT-01)** - RED `5ae51df` (test) → GREEN `f639a77` (feat)

**Plan metadata:** (this commit, to follow)

_Note: TDD tasks may have multiple commits (test → feat → refactor)_

## Files Created/Modified
- `src/forecasting/features/split.py` - `train_val_holdout_split(df, cfg) -> (train, validation, holdout)`, the single cutoff owner
- `src/forecasting/features/build_features.py` - `add_calendar_features`, `add_lag_features`, `add_rolling_features`, `build_features`, `run(cfg)` I/O wrapper
- `tests/test_build_features.py` - RED/GREEN test for the feature builder (column presence, dropna completeness, lag correctness, no cross-group leakage)

## Generated Feature Columns (for Plan 05)

Exact column names produced by `build_features()`, for Plan 05's leakage-proof fixtures:

- Calendar: `dayofweek`, `month`, `day`, `weekofyear`, `dayofyear`
- Lag: `lag_1`, `lag_7`, `lag_14`, `lag_28`, `lag_365`
- Rolling: `rolling_mean_7`, `rolling_std_7`, `rolling_mean_28`, `rolling_std_28`

`dropna` is applied to exactly the 9 lag/rolling columns above (calendar columns are never NaN and are excluded from the dropna subset).

## Decisions Made
- Rolling std uses pandas' default (sample, ddof=1) `Series.rolling(w).std()` — no explicit ddof override, consistent with D-06's "mean+std only" scope; no additional decision was required beyond the plan's explicit instructions.
- No holiday-calendar package added — CONTEXT explicitly left this at builder discretion, and skipping it keeps `build_features` free of external network/data dependencies at pipeline time.

## Deviations from Plan

None - plan executed exactly as written. Task 2 required writing a new test file (`tests/test_build_features.py`) since only `tests/test_split.py` had been committed by the prior session; this follows the plan's `tdd="true"` requirement for Task 2 and is not a deviation from scope.

## Issues Encountered
- The pre-commit hook's `ruff format` step reformatted `build_features.py` on the first commit attempt (wrapped a long function signature). Re-staged the auto-formatted file and committed successfully — no logic changes, purely a line-wrap; not a deviation requiring separate documentation since the hook's own formatting pass is the intended/expected non-interactive tooling behavior.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Plan 05 (FEAT-03, leakage proof) can now import `train_val_holdout_split` and `build_features` directly and build synthetic fixtures against the exact column names listed above
- Phase 2 (models) and Phase 3 (evaluation) can import `train_val_holdout_split` unchanged as the single split contract
- No blockers identified

---
*Phase: 01-scaffold-data-ingestion-feature-engineering*
*Completed: 2026-07-16*

## Self-Check: PASSED

All created files verified present on disk; all referenced commit hashes (8496209, 5ae51df, f639a77, a9080a3, and prior-session 03fb9bf) verified present in git log.
