---
phase: 03-evaluation-report-testing-ci
plan: 01
subsystem: testing
tags: [matplotlib, seaborn, config, metrics, mae, mape, tdd]

# Dependency graph
requires:
  - phase: 02-baseline-xgboost-models-with-walk-forward-validation
    provides: wape()/rmse() metrics module and Config dataclass pattern this plan extends
provides:
  - matplotlib and seaborn as declared, installed project dependencies
  - Config.reports_dir / Config.figures_dir / Config.mape_floor fields parsed from config.yaml's new reports section
  - mae() and mape_floor_guarded() metric functions alongside untouched wape()/rmse()
affects: [03-02, 03-03, 03-04]

# Tech tracking
tech-stack:
  added: [matplotlib>=3.9, seaborn>=0.13]
  patterns:
    - "Config-as-single-source-of-truth: new output-path/tunable fields go through config.yaml -> Config dataclass -> load_config, never hardcoded in call sites"
    - "Metrics module never replaces existing wape()/rmse(); new metrics are additive functions in the same file"

key-files:
  created: []
  modified:
    - pyproject.toml
    - config.yaml
    - src/forecasting/config.py
    - src/forecasting/evaluation/metrics.py
    - tests/test_metrics.py

key-decisions:
  - "mape_floor_guarded() docstring mandates disclosing the floor value in report captions and reaffirms WAPE as the primary percentage metric (never MAPE), per CLAUDE.md's MAPE-as-primary ban"
  - "mape_floor default of 1.0 wired into config.yaml as a starting point; Plan 03 verifies it against the real holdout distribution and may adjust"

patterns-established:
  - "TDD RED/GREEN gate for pure-function metric additions: failing tests committed first (test(...)), then minimal implementation (feat(...))"

requirements-completed: [EVAL-01]

# Metrics
duration: 3min
completed: 2026-07-18
---

# Phase 3 Plan 1: Evaluation Foundation (Deps, Config, Metrics) Summary

**Added matplotlib/seaborn as project dependencies, extended Config with reports_dir/figures_dir/mape_floor, and added mae()/mape_floor_guarded() metrics via TDD alongside the untouched wape()/rmse().**

## Performance

- **Duration:** 3 min
- **Started:** 2026-07-18T21:04:15Z
- **Completed:** 2026-07-18T21:07:08Z
- **Tasks:** 3 completed
- **Files modified:** 5

## Accomplishments
- matplotlib 3.11.1 and seaborn 0.13.2 installed and importable, declared in pyproject.toml's core dependencies (no plotly added — reserved for Phase 4)
- `Config` now exposes `reports_dir`, `figures_dir`, `mape_floor`, parsed from a new `reports:` section in config.yaml, following the exact `Path(...)`-wrapping style used by existing fields
- `metrics.py` gained `mae()` (delegates to `sklearn.metrics.mean_absolute_error`) and `mape_floor_guarded()` (floors the denominator at a configurable value to avoid divide-by-near-zero blowup), both covered by passing tests, with `wape()`/`rmse()` left byte-for-byte unchanged

## Task Commits

Each task was committed atomically:

1. **Task 1: Add matplotlib/seaborn to project dependencies** - `08df4ea` (feat)
2. **Task 2: Extend Config and config.yaml with reports paths and MAPE floor** - `d55aa3e` (feat)
3. **Task 3: Add mae() and mape_floor_guarded() with tests** - `98481b4` (test, RED) → `d9c7a5b` (feat, GREEN)

_Note: Task 3 followed the TDD RED/GREEN cycle — failing tests committed first, then the minimal implementation that makes them pass. No REFACTOR commit was needed._

## Files Created/Modified
- `pyproject.toml` - added `matplotlib>=3.9` and `seaborn>=0.13` to `[project].dependencies`
- `config.yaml` - added `reports:` section (`reports_dir: reports`, `figures_dir: reports/figures`, `mape_floor: 1.0`)
- `src/forecasting/config.py` - added `reports_dir: Path`, `figures_dir: Path`, `mape_floor: float` fields to `Config`; extended `load_config` to parse them from `raw["reports"]`
- `src/forecasting/evaluation/metrics.py` - added `mae()` and `mape_floor_guarded(y_true, y_pred, floor=1.0)`; changed the sklearn import to include `mean_absolute_error`
- `tests/test_metrics.py` - added `test_mae_matches_sklearn`, `test_mape_floor_guarded_basic`, `test_mape_floor_guarded_applies_floor`

## Decisions Made
- Confirmed the research-recommended `mape_floor: 1.0` default in config.yaml; documented in the metric's docstring that this task only wires the field and Plan 03 will verify/adjust it against the real holdout sales distribution.
- Kept `mape_floor_guarded()`'s docstring explicit about the CLAUDE.md ban on MAPE-as-primary — WAPE remains the headline percentage metric; this new metric is supplementary and its floor must always be disclosed in report captions.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- `Config.reports_dir`/`figures_dir`/`mape_floor` and `metrics.mae`/`metrics.mape_floor_guarded` are now available for Plan 03 (report plot generation) to consume directly.
- No blockers identified for Plan 02/03/04 of this phase.

---
*Phase: 03-evaluation-report-testing-ci*
*Completed: 2026-07-18*

## Self-Check: PASSED

All modified files and all commit hashes verified present (pyproject.toml, config.yaml,
src/forecasting/config.py, src/forecasting/evaluation/metrics.py, tests/test_metrics.py,
03-01-SUMMARY.md; commits 08df4ea, d55aa3e, 98481b4, d9c7a5b, 1efcd89).
