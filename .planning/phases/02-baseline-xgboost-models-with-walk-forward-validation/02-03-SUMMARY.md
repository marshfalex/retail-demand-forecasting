---
phase: 02-baseline-xgboost-models-with-walk-forward-validation
plan: 03
subsystem: ml-training
tags: [xgboost, scikit-learn, timeseriessplit, randomizedsearchcv, categorical-dtype, model-serialization]

# Dependency graph
requires:
  - phase: 02-01
    provides: Config extended with cv_n_splits/cv_test_window_days/cv_gap/model_* fields and models_dir, xgboost/scikit-learn pinned in pyproject.toml
provides:
  - prepare_categorical(df) — fixed CategoricalDtype re-application for store/item before every fit/predict
  - make_cv(train_pool_sorted, cfg) — density-derived TimeSeriesSplit builder for walk-forward CV
  - train_xgboost(train_pool, X_val, y_val, cfg) — RandomizedSearchCV-tuned XGBRegressor with fixed eval_set early stopping
  - save_xgboost/load_xgboost — native XGBoost JSON persistence (MODL-04)
affects: [02-04, phase-03-evaluation]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Fixed pd.CategoricalDtype(categories=range(...)) applied via prepare_categorical() immediately before every XGBoost fit/predict call, never trusting a loaded DataFrame's dtype"
    - "TimeSeriesSplit test_size derived from panel density (rows_per_date) rather than hardcoded row counts"
    - "RandomizedSearchCV + XGBoost early stopping via a single fixed eval_set fit-param shared across all CV folds"
    - "Native XGBRegressor.save_model()/load_model() JSON serialization, no pickle/joblib anywhere in the training path"

key-files:
  created:
    - src/forecasting/models/xgboost_model.py
    - tests/test_xgboost_model.py
  modified: []

key-decisions:
  - "X_cols enumerated by excluding {'date', 'sales'} from the pool's columns, applied identically to both the training pool and X_val, so target/ordering-key leakage is structurally impossible"
  - "make_cv asserts panel density (groupby('date').size().nunique() == 1) with an actionable message rather than silently computing a wrong test_size on a sparse frame"
  - "Low-level sklearn/XGBoost fit failures are caught and re-raised as a single curated RuntimeError, mirroring ingest.py's single-curated-failure discipline"

patterns-established:
  - "Model training modules re-derive feature columns explicitly (X_cols exclusion set) rather than trusting caller-supplied X/y splits, as a leakage guard"

requirements-completed: [MODL-02, MODL-04]

# Metrics
duration: 5min
completed: 2026-07-17
---

# Phase 2 Plan 3: XGBoost Training with Walk-Forward CV and Native Serialization Summary

**One global `XGBRegressor(enable_categorical=True)` tuned via `RandomizedSearchCV` over 3 walk-forward `TimeSeriesSplit` folds with fixed-eval_set early stopping, serialized to native XGBoost JSON with verified save/load prediction parity.**

## Performance

- **Duration:** ~5 min
- **Started:** 2026-07-17T19:03:07-05:00
- **Completed:** 2026-07-17T19:07:15-05:00
- **Tasks:** 2 completed (TDD: RED then GREEN)
- **Files modified:** 2 (both created)

## Accomplishments
- `prepare_categorical` reliably restores fixed `CategoricalDtype` for `store`/`item` after a parquet round-trip that silently downcasts them to `int64` (RESEARCH Pitfall 2), proven by an explicit write/read/re-cast test
- `make_cv` derives a row-based `test_size` from the panel's verified density and produces exactly `cfg.cv_n_splits` equal-length test folds; a sparse-panel input is rejected via assertion rather than silently producing a wrong split
- `train_xgboost` tunes lightly via `RandomizedSearchCV(cv=make_cv(...), n_jobs=1)` with a fixed `eval_set` fit-param, avoiding the documented `ValueError: Must have at least 1 validation dataset for early stopping` (RESEARCH Pitfall 3)
- `save_xgboost`/`load_xgboost` round-trip through native XGBoost JSON with `np.allclose`-verified identical predictions — no pickle/joblib anywhere in the file (MODL-04)

## Task Commits

Each task was committed atomically (TDD cycle):

1. **Task 1+2 RED: failing tests for categorical round-trip, CV fold math, save/load parity, eval_set smoke test** - `297ca20` (test)
2. **Task 1+2 GREEN: implement prepare_categorical, make_cv, train_xgboost, save_xgboost, load_xgboost** - `070b37f` (feat)

_Note: Tasks 1 and 2 (implementation + its tests) were executed as a single RED/GREEN TDD cycle since the test file is the verification harness for the implementation file, per the plan's `tdd="true"` markers on both tasks._

## TDD Gate Compliance

- RED gate: `297ca20` — `tests/test_xgboost_model.py` created, verified failing via `ModuleNotFoundError: No module named 'forecasting.models.xgboost_model'` (module did not yet exist) before any implementation was written.
- GREEN gate: `070b37f` — `src/forecasting/models/xgboost_model.py` implemented; all 5 new tests plus the full 28-test project suite pass.
- No REFACTOR commit was needed — the implementation matched the design on the first pass with no post-GREEN cleanup required.

## Files Created/Modified
- `src/forecasting/models/xgboost_model.py` - `STORE_DTYPE`/`ITEM_DTYPE` fixed categorical bounds; `prepare_categorical`, `make_cv`, `train_xgboost`, `save_xgboost`, `load_xgboost`
- `tests/test_xgboost_model.py` - categorical round-trip, CV fold-count/equal-window math, sparse-panel rejection, eval_set smoke test, save/load parity test

## Decisions Made
- Used a small, locally-overridden `Config` (via `dataclasses.replace(load_config(), cv_n_splits=2, ...)`) in tests rather than production-scale `cv_test_window_days=90`/`n_iter=12`, keeping the suite fast (~2.5s for the full project) while still exercising the real `Config`/`load_config` path
- `save_xgboost`/`load_xgboost` convert `Path` to `str` before calling XGBoost's `save_model`/`load_model` for broad compatibility across the pinned XGBoost 3.3.0 API
- Constructed a synthetic dense `(store, item, date)` panel fixture local to this test file (rather than reusing `synthetic_sales_long_df`) so the CV/eval_set tests have full control over row density and panel size independent of Phase 1's fixture shape

## Deviations from Plan

None - plan executed exactly as written. Both tasks' behavior, action, and acceptance criteria were implemented as specified; no auto-fixes were needed since Plan 01 had already extended `Config`/`config.yaml`/`pyproject.toml` with everything this plan's code depends on, and `xgboost`/`scikit-learn` were already installed and verified in the environment.

## Issues Encountered

`ruff check --fix` reordered import blocks once each in the test file (first pass: `from __future__` needed a blank-line separation from stdlib imports; second pass: once `forecasting.models.xgboost_model` existed on disk, ruff's isort re-grouped it as a first-party import alongside `forecasting.config`). Both were pre-commit-hook-driven auto-fixes to import ordering only, not logic changes; re-verified with `ruff check`/`ruff format --check` before each commit.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- `train_xgboost`/`save_xgboost`/`load_xgboost` are ready for Plan 04 (or Phase 3) to invoke against the real 638,500-row training pool and the fixed Jul-Sep 2017 validation block, producing `models/xgboost_model.json` for the D-05 validation-gate check and eventual holdout scoring.
- `prepare_categorical` is the single required call-site discipline for any future fit/predict against `store`/`item` columns loaded from parquet — Phase 3's evaluation stage must reuse it rather than re-deriving categorical handling.
- No blockers identified for downstream plans.

---
*Phase: 02-baseline-xgboost-models-with-walk-forward-validation*
*Completed: 2026-07-17*

## Self-Check: PASSED

- FOUND: src/forecasting/models/xgboost_model.py
- FOUND: tests/test_xgboost_model.py
- FOUND: .planning/phases/02-baseline-xgboost-models-with-walk-forward-validation/02-03-SUMMARY.md
- FOUND commit: 297ca20 (test)
- FOUND commit: 070b37f (feat)
- FOUND commit: 1412d95 (docs)
