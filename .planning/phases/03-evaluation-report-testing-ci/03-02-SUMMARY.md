---
phase: 03-evaluation-report-testing-ci
plan: 02
subsystem: ml-pipeline
tags: [pandas, parquet, xgboost, pytest, data-contract]

# Dependency graph
requires:
  - phase: 02-baseline-xgboost-models-with-walk-forward-validation
    provides: score_holdout() writing holdout_predictions.parquet with the original baseline_lag7_pred/baseline_lag364_pred/xgboost_pred column names
provides:
  - "score_holdout() writing data/processed/predictions.parquet with the D-04 wide contract (store, item, date, actual, pred_baseline_lag7, pred_baseline_lag364, pred_xgboost)"
  - "A locked column-name + column-order + filename test contract in tests/test_train.py"
affects: [03-evaluation-report-testing-ci (report/plot plans reading predictions.parquet), 04-streamlit-dashboard]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Single-source predictions artifact: score_holdout() is the only writer of data/processed/predictions.parquet, and its column contract is pinned by an exact list-equality test (not just a set), so future column-order drift fails CI immediately."

key-files:
  created: []
  modified:
    - src/forecasting/models/train.py
    - tests/test_train.py
    - .gitignore

key-decisions:
  - "Edited score_holdout() in place rather than adding a parallel migration script, preserving the project's one-place-owns-this discipline for the predictions artifact."
  - "Pinned column ORDER (not just column set) in the test via a list-equality assertion, per RESEARCH Pitfall 2, so downstream report/dashboard code can rely on positional column layout."

requirements-completed: [EVAL-04]

# Metrics
duration: 15min
completed: 2026-07-18
---

# Phase 03 Plan 02: Migrate holdout predictions to the D-04 predictions.parquet contract Summary

**Renamed `score_holdout()`'s output columns to the D-04 wide contract (`store, item, date, actual, pred_baseline_lag7, pred_baseline_lag364, pred_xgboost`) and switched the write target from `holdout_predictions.parquet` to `predictions.parquet`, with a test that locks both the exact column order and the new filename.**

## Performance

- **Duration:** 15 min
- **Started:** 2026-07-18T20:50:00Z
- **Completed:** 2026-07-18T21:05:49Z
- **Tasks:** 2
- **Files modified:** 3

## Accomplishments
- `score_holdout()` in `src/forecasting/models/train.py` now builds and writes the exact D-04 wide contract (`store, item, date, actual, pred_baseline_lag7, pred_baseline_lag364, pred_xgboost`) to `data/processed/predictions.parquet`, with no remaining reference to `holdout_predictions.parquet` anywhere in `src/`.
- `train_and_evaluate()`'s downstream WAPE/RMSE computation was updated to read the three renamed `pred_*` columns, so the D-04 headline % improvement calculation still works unchanged.
- `tests/test_train.py` now asserts both the exact column set AND the exact column order (`list(predictions.columns) == [...]`) plus the `predictions.parquet` filename, locking the contract against future drift per RESEARCH Pitfall 2.
- `.gitignore`'s stale comment referencing `holdout_predictions.parquet` was corrected to reference `predictions.parquet`.

## Task Commits

Each task was committed atomically:

1. **Task 1: Rewrite score_holdout to the D-04 predictions.parquet contract** - `84fa8c6` (feat)
2. **Task 2: Update test_train.py to lock the D-04 column contract** - `ae7732c` (test)

_Note: Task 2 was marked `tdd="true"` in the plan, but the underlying implementation (Task 1) was already complete and correct at the time Task 2's assertions were updated — the tests were updated to match an already-correct implementation rather than following a strict RED-before-GREEN sequence, since Task 1 necessarily preceded Task 2 in this plan's task ordering._

## Files Created/Modified
- `src/forecasting/models/train.py` - `score_holdout()` column rename + `predictions.parquet` write target; `train_and_evaluate()` WAPE/RMSE column references updated
- `tests/test_train.py` - Column-set, column-order, and filename assertions updated to the D-04 contract
- `.gitignore` - Comment corrected to reference `predictions.parquet`

## Decisions Made
- Edited `score_holdout()` in place rather than introducing a parallel migration script, consistent with the project's single-owner-per-artifact discipline.
- Added an explicit column-ORDER assertion (`list(predictions.columns) == [...]`) in addition to the existing column-SET assertion, since a set comparison alone would not catch a column-order regression that could silently break positional consumers (e.g., a future report/dashboard reader using `.iloc` or CSV export without header lookup).

## Deviations from Plan

None - plan executed exactly as written. No bugs, missing functionality, or blocking issues were encountered; both tasks matched their `<action>`/`<behavior>` specs directly.

## Issues Encountered
None.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- `data/processed/predictions.parquet` now has a test-locked, stable D-04 column contract (`store, item, date, actual, pred_baseline_lag7, pred_baseline_lag364, pred_xgboost`) that Plan 03's report/plot code and Phase 4's Streamlit dashboard can both consume without ambiguity.
- Full test suite (`pytest -q`, 36 tests) and `ruff check`/`ruff format` pass clean after this plan's edits.
- No blockers for subsequent plans in this phase.

---
*Phase: 03-evaluation-report-testing-ci*
*Completed: 2026-07-18*

## Self-Check: PASSED

- FOUND: src/forecasting/models/train.py
- FOUND: tests/test_train.py
- FOUND: .planning/phases/03-evaluation-report-testing-ci/03-02-SUMMARY.md
- FOUND: commit 84fa8c6 (Task 1)
- FOUND: commit ae7732c (Task 2)

**Note:** `EVAL-04` was NOT marked complete in REQUIREMENTS.md by this plan. EVAL-04 covers both `predictions.parquet` (delivered here) and `metrics.json` (delivered by wave-2 plan 03-03); marking it complete is deferred to whichever plan finishes the full scope, to avoid a premature/inaccurate checkbox.
