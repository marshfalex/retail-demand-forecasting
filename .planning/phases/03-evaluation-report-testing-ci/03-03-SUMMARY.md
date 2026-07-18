---
phase: 03-evaluation-report-testing-ci
plan: 03
subsystem: testing
tags: [xgboost, matplotlib, seaborn, wape, evaluation-report]

# Dependency graph
requires:
  - phase: 03-01
    provides: Config.reports_dir/figures_dir/mape_floor, metrics.py mae()/mape_floor_guarded() extensions
  - phase: 03-02
    provides: score_holdout() writing data/processed/predictions.parquet (D-04 wide contract), compute_headline_improvement()
provides:
  - "compute_holdout_metrics(predictions, mape_floor) -> dict with rmse/mae/wape/mape_floor_guarded per model + headline_improvement_pct"
  - "write_metrics(cfg, metrics) -> Path, writes reports/metrics.json"
  - "plot_residuals/plot_error_by_segment/plot_worst_series/plot_feature_importance pure plotting functions"
  - "run(cfg) orchestrator: predictions.parquet -> metrics.json + four PNGs in reports/figures/"
affects: [03-04, 03-05, phase-04-dashboard]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "matplotlib.use('Agg') set before importing pyplot, with `# noqa: E402` on the subsequent import block (headless-safe report generation)"
    - "Plot functions are pure (DataFrame/model + Path in, PNG out via plt.close(fig)); run(cfg) is the only thin I/O wrapper, mirroring build_features.run's shape"

key-files:
  created:
    - src/forecasting/evaluation/report.py
    - tests/test_report.py
  modified: []

key-decisions:
  - "Error-by-segment plot groups by store (not item/weekday) per CONTEXT.md's discretion note, aligning with the dashboard's store filter (DASH-04)"
  - "mape_floor is read from cfg.mape_floor exclusively (never hardcoded in report.py); compute_holdout_metrics echoes it in the output dict so Plan 04's caption can disclose it"
  - "plot_feature_importance returns the sorted importance DataFrame (not None) so both run(cfg) and tests can inspect/verify without recomputing"

patterns-established:
  - "Report plotting functions take (predictions_df_or_model, path) and are individually unit-testable via tmp_path without touching real pipeline artifacts"

requirements-completed: [EVAL-01, EVAL-02, EVAL-03, EVAL-04, REPO-02]

# Metrics
duration: 25min
completed: 2026-07-18
---

# Phase 03 Plan 03: Evaluation Report Data + Visuals Summary

**`report.py` computes RMSE/MAE/WAPE/floor-guarded MAPE for all three holdout models into `metrics.json` and renders four small (12-17 KB) matplotlib/seaborn PNGs (residuals, error-by-store, worst-series, gain-based feature-importance), all covered by offline synthetic-fixture tests.**

## Performance

- **Duration:** 25 min
- **Started:** 2026-07-18T22:25:00Z
- **Completed:** 2026-07-18T22:50:42Z
- **Tasks:** 3 (Task 1 was TDD: RED + GREEN commits)
- **Files modified:** 2 (both created)

## Accomplishments
- `compute_holdout_metrics(predictions, mape_floor)` delegates every metric to the existing `metrics.py` helpers (`rmse`, `mae`, `wape`, `mape_floor_guarded`) and to `train.py`'s `compute_headline_improvement` — no reimplementation, no new denominator logic
- Four pure plotting functions, each producing a PNG in the 12-17 KB range (well under the ~150 KB warning threshold) via aggregate visuals (histogram/KDE, per-store bar chart, top-10 worst-series bar chart, gain-based importance bar chart) rather than per-row scatters
- `plot_feature_importance` loads the model exclusively via `load_xgboost` (native JSON `load_model`), never pickle/joblib and never a refit
- `run(cfg)` wires all of the above into a single thin-I/O orchestrator: `predictions.parquet` in, `metrics.json` + 4 PNGs out, with per-file size logging and a >150 KB warning
- Full synthetic-fixture test suite (5 tests) — two stores/two items, hand-computable metric values, non-empty-PNG assertions via `tmp_path`, and a real tiny fitted `XGBRegressor` for the importance-plot sort-order assertion — no Kaggle data or network anywhere (REPO-02)

## Task Commits

Each task was committed atomically:

1. **Task 1: compute_holdout_metrics + metrics.json writer (TDD)**
   - `7e383ec` (test) — RED: failing test importing not-yet-existing `report.compute_holdout_metrics`
   - `952e544` (feat) — GREEN: implemented `compute_holdout_metrics` + `write_metrics`
2. **Task 2: Four report plots + run(cfg) orchestrator** - `d9fbcde` (feat)
3. **Task 3: test_report.py on synthetic fixtures** - `e76420b` (test)

**Plan metadata:** committed alongside this SUMMARY (see final commit).

## Files Created/Modified
- `src/forecasting/evaluation/report.py` - `compute_holdout_metrics`, `write_metrics`, four plot functions, `run(cfg)` orchestrator
- `tests/test_report.py` - synthetic-fixture tests for metrics structure/values and all four plot functions

## Decisions Made
- Segment plot groups by `store` (Claude's discretion per CONTEXT.md, aligned with the dashboard's planned store filter)
- `plot_feature_importance` returns the built importance DataFrame rather than `None`, so `run(cfg)` and tests share one code path for inspecting sort order
- Used `color="steelblue"` (a single flat color, not a categorical palette) across all four plots for a consistent, simple look appropriate for a recruiter-facing static report

## Deviations from Plan

None - plan executed exactly as written. Task 1's `tdd="true"` RED/GREEN cycle produced two commits as expected by the TDD gate; Tasks 2 and 3 were each a single commit as specified.

## Issues Encountered
- Ruff's import-sort check (`I001`) flagged `from forecasting.evaluation.report import ...` differently before vs. after `report.py` existed on disk (isort's first-party detection depends on the module resolving). This self-resolved once `report.py` was created in the GREEN step; no functional issue, documented here only because it looked like a lint bug at first glance during the RED phase.

## User Setup Required

None - no external service configuration required.

## Known Stubs / Deferred Verification

- **Real end-to-end `run(cfg)` was not executed against actual pipeline data in this plan.** This worktree has no `data/raw/`, `data/interim/`, or `data/processed/predictions.parquet` — only the older Phase 2 `data/processed/holdout_predictions.parquet` (pre-D-04 schema) exists. Regenerating `predictions.parquet` requires running the full `train.py` pipeline against the real Kaggle dataset, which is out of scope for this plan (03-03 covers `report.py`'s logic and tests only; CLI unification/`run` wiring is a later plan in this phase). All `report.py` functions were verified with synthetic in-memory data (via the automated test suite and ad hoc smoke checks during implementation — confirmed PNG sizes of 12-17 KB and correct descending sort for feature importance) and are ready to run once `predictions.parquet` + `models/xgboost_model.json` exist with the D-04 schema. The plan's `<verification>` section marks the real-data check as "(Manual, optional)" — no functional gap in `report.py` itself, but end-to-end file-path wiring against real artifacts has not yet been observed.

## Next Phase Readiness
- `report.py`'s `compute_holdout_metrics`, `write_metrics`, and all four plot functions are ready for Plan 04's Markdown renderer to consume (`metrics.json` schema and `reports/figures/*.png` paths are stable contracts)
- Once a later plan (or a manual pipeline run) regenerates `data/processed/predictions.parquet` and `models/xgboost_model.json` under the current D-04 schema, `report.run(cfg)` should be smoke-tested once against real holdout data to confirm actual PNG sizes and metric values in production conditions
- No blockers for Plan 04

---
*Phase: 03-evaluation-report-testing-ci*
*Completed: 2026-07-18*

## Self-Check: PASSED

All created files and commit hashes verified present.
