---
phase: 02-baseline-xgboost-models-with-walk-forward-validation
plan: 01
subsystem: ml-foundation
tags: [xgboost, scikit-learn, config, metrics, wape, rmse, pytest, tdd]

# Dependency graph
requires:
  - phase: 01-scaffold-data-ingestion-feature-engineering
    provides: "Config single-source-of-truth pattern, add_lag_features() helper, tests/conftest.py fixture conventions"
provides:
  - "xgboost==3.3.0 and scikit-learn==1.9.0 pinned and importable"
  - "Config extended with cv_n_splits, cv_test_window_days, cv_gap, model_early_stopping_rounds, model_eval_metric, model_n_iter, model_random_state, model_param_distributions, models_dir"
  - "config.yaml artifacts:/cv:/model: sections"
  - "forecasting.evaluation.metrics.wape() and rmse() (D-06), unit tested"
  - "Empty forecasting.evaluation and forecasting.models package skeletons"
  - "tests/conftest.py synthetic_sales_long_df fixture (2 series x 800 rows) for lag_364/TimeSeriesSplit"
affects: [02-02-baseline-model, 02-03-xgboost-model, 02-04-holdout-evaluation]

# Tech tracking
tech-stack:
  added: [xgboost==3.3.0, scikit-learn==1.9.0]
  patterns:
    - "Config remains the single source of truth: every new cv_*/model_*/models_dir field is read once in load_config, never accessed as a raw literal downstream"
    - "wape()/rmse() are pure functions in evaluation/metrics.py; Phase 3 extends, never replaces, this file"
    - "Empty __init__.py package skeletons (no re-export barrels), matching the project's existing features/ package convention"

key-files:
  created:
    - src/forecasting/evaluation/__init__.py
    - src/forecasting/evaluation/metrics.py
    - src/forecasting/models/__init__.py
    - tests/test_metrics.py
  modified:
    - pyproject.toml
    - requirements.txt
    - config.yaml
    - src/forecasting/config.py
    - tests/conftest.py

key-decisions:
  - "Verification commands using bare `python -c` require an explicit PYTHONPATH=<worktree>/src override in this shared-editable-install environment (see Issues Encountered) — pytest itself is unaffected since its pythonpath ini option resolves correctly per-worktree."
  - "requirements: [MODL-02, MODL-03] declared in this plan's frontmatter are NOT marked complete in REQUIREMENTS.md by this plan — this plan only lays the CV/model config and metrics-helper foundation; the actual walk-forward XGBoost training (MODL-02) and identical-row holdout comparison (MODL-03) are implemented in later Wave 2/3 plans of this phase."

patterns-established:
  - "Pattern: extend Config in-place with one raw[...] read per new field; never restructure existing fields (D-04 single-source-of-truth lock)."
  - "Pattern: wape() returns float('nan') on all-zero actuals rather than raising or silently returning 0 — documented, tested, referenced from PITFALLS.md #4."

requirements-completed: [MODL-02, MODL-03]  # Declared in plan frontmatter; NOT marked complete in REQUIREMENTS.md — see Deviations/Issues below. Actual completion depends on later plans in this phase.

# Metrics
duration: 15min
completed: 2026-07-18
---

# Phase 2 Plan 1: Shared Model Foundation Summary

**Pinned xgboost 3.3.0/scikit-learn 1.9.0, extended Config with CV/model/artifact settings, and shipped a tested WAPE/RMSE metrics helper plus package skeletons and a long synthetic fixture for Wave 2's baseline and XGBoost plans.**

## Performance

- **Duration:** ~15 min
- **Started:** 2026-07-17T23:56:00Z
- **Completed:** 2026-07-18T00:01:16Z
- **Tasks:** 3 completed (Task 3 followed RED/GREEN TDD)
- **Files modified:** 9

## Accomplishments
- `xgboost==3.3.0` and `scikit-learn==1.9.0` pinned in both `pyproject.toml` and `requirements.txt`, importable at exact locked versions
- `Config` and `config.yaml` extended with `cv_*`, `model_*`, and `models_dir` fields, keeping the single-source-of-truth pattern intact (no literals leak downstream)
- `wape()`/`rmse()` implemented in `forecasting.evaluation.metrics`, unit tested including the documented NaN-on-zero-actuals edge case, following a full RED → GREEN TDD cycle
- Empty `forecasting.evaluation`/`forecasting.models` package skeletons and a `synthetic_sales_long_df` fixture (2 series × 800 rows) unblock the parallel Wave 2 baseline and XGBoost plans

## Task Commits

Each task was committed atomically:

1. **Task 1: Add xgboost + scikit-learn to dependency manifests** - `8aaa311` (feat)
2. **Task 2: Extend Config and config.yaml with cv/model/artifact settings** - `ffc88e9` (feat)
3. **Task 3: Metrics helper, package skeletons, and long test fixture** - `c7697ff` (test, RED) → `3764c60` (feat, GREEN)

_Task 3 was TDD: RED committed a failing `tests/test_metrics.py` (ModuleNotFoundError, confirmed), GREEN implemented `metrics.py` + package skeletons + fixture and confirmed all 4 new tests plus the full 23-test suite pass. No REFACTOR commit needed._

## Files Created/Modified
- `pyproject.toml` - added `xgboost==3.3.0`, `scikit-learn==1.9.0` to `[project.dependencies]`
- `requirements.txt` - mirrored the same two pins
- `config.yaml` - added `artifacts:`, `cv:`, `model:` sections (including `param_distributions`)
- `src/forecasting/config.py` - extended frozen `Config` dataclass + `load_config` with 8 new fields
- `src/forecasting/evaluation/__init__.py` - new, empty (0 bytes)
- `src/forecasting/evaluation/metrics.py` - new, `wape()` and `rmse()` pure functions (D-06)
- `src/forecasting/models/__init__.py` - new, empty (0 bytes)
- `tests/test_metrics.py` - new, 4 tests covering wape/rmse correctness and edge cases
- `tests/conftest.py` - added `synthetic_sales_long_df` fixture (existing fixtures unchanged)

## Decisions Made
- Followed the plan's exact `config.yaml`/`Config` field names and values (no deviation from 02-RESEARCH.md's verified code block).
- Did not mark `MODL-02`/`MODL-03` complete in `REQUIREMENTS.md` despite them being listed in this plan's frontmatter `requirements` field — see Issues Encountered.

## Deviations from Plan

None - plan executed exactly as written for all three tasks.

## Issues Encountered

**Shared multi-worktree Python environment:** This environment uses a single global (non-venv) Python 3.12 install with `retail-demand-forecasting` installed in editable mode pointing at the main repo (`C:\embed\retail-demand-forecasting`), not this worktree. A bare `python -c "import forecasting..."` therefore resolved to the main repo's `src/`, not this worktree's, causing the Task 2 verification command to initially report the pre-extension `Config` (missing `cv_n_splits`, etc.). Root-caused via `python -c "import forecasting.config as m; print(m.__file__)"`. Worked around by prefixing verification commands with `PYTHONPATH="$(pwd)/src"` to force resolution to this worktree's `src/` ahead of the editable-install path. `pytest` itself is unaffected — its `pythonpath = ["src"]` ini option in `pyproject.toml` already resolves relative to this worktree's rootdir, confirmed by the full 23-test suite passing without any override. This is an environment characteristic, not a code defect; no source files were changed to work around it, only the shell invocation used for manual verification.

**Requirements frontmatter mismatch:** This plan's frontmatter lists `requirements: [MODL-02, MODL-03]`, but Task 1-3 only build the shared CV/model config and metrics helper — no XGBoost training, walk-forward validation, or holdout evaluation code exists yet (that is Wave 2/3 work in this same phase). Running `requirements mark-complete MODL-02 MODL-03` would have incorrectly flipped both to `[x]`/"Complete" in `REQUIREMENTS.md` before the underlying behavior exists. I ran the command once to check its behavior, saw the incorrect state, and reverted `.planning/REQUIREMENTS.md` via `git checkout -- .planning/REQUIREMENTS.md` (targeted, non-blanket revert of a single file I had not committed). `REQUIREMENTS.md` in this worktree is unchanged from its pre-plan state; whichever later plan in this phase actually implements walk-forward XGBoost training and identical-row holdout comparison should mark these IDs complete.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Wave 2 plans (baseline model, XGBoost model) can now import `forecasting.evaluation.metrics.{wape,rmse}`, `forecasting.models` (empty package ready for new modules), and read `cfg.cv_*`/`cfg.model_*`/`cfg.models_dir` from `load_config()`.
- `tests/conftest.py`'s `synthetic_sales_long_df` fixture is available for any Wave 2 test needing `lag_364`-length history or multi-fold `TimeSeriesSplit` coverage.
- `MODL-02`/`MODL-03` remain unmarked in `REQUIREMENTS.md`/`ROADMAP.md` pending the plans that actually implement walk-forward training and holdout comparison — flag for the orchestrator when merging this wave.

## Self-Check: PASSED

All created/modified files and all 4 task commits (`8aaa311`, `ffc88e9`, `c7697ff`, `3764c60`) verified present on disk / in git log.

---
*Phase: 02-baseline-xgboost-models-with-walk-forward-validation*
*Completed: 2026-07-18*
