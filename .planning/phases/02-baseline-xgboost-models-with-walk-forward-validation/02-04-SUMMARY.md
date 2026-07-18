---
phase: 02-baseline-xgboost-models-with-walk-forward-validation
plan: 04
subsystem: ml-training
tags: [orchestration, typer-cli, wape, validation-gate, holdout-scoring, xgboost, seasonal-naive]

# Dependency graph
requires:
  - phase: 02-01
    provides: Config extended with cv_n_splits/cv_test_window_days/cv_gap/model_* fields and models_dir, xgboost/scikit-learn pinned
  - phase: 02-02
    provides: predict_baseline(interim_df) / baseline.run(cfg) -- lag_7 + lag_364 seasonal-naive forecasts (MODL-01)
  - phase: 02-03
    provides: train_xgboost(train_pool, X_val, y_val, cfg) / save_xgboost / load_xgboost / prepare_categorical (MODL-02, MODL-04)
provides:
  - "ensure_artifacts(cfg) -- materializes data/interim and features.parquet if missing"
  - "run_validation_gate(...) -- D-05 sanity gate: xgboost_beats_best_naive = xgboost_wape < min(lag_7_wape, lag_364_wape)"
  - "train_and_evaluate(cfg) -- single orchestration path: materialize -> train baseline+XGBoost -> D-05 gate -> holdout scoring"
  - "score_holdout(cfg, model, holdout_features, holdout_baseline) -- identical-row (store,item,date) holdout scoring (MODL-03), writes data/processed/holdout_predictions.parquet"
  - "compute_headline_improvement(baseline_lag7_wape, xgboost_wape) -- D-04-locked headline denominator (lag_7 only)"
  - "Typer `train` CLI (python -m forecasting.models.train) echoing the D-02 headline sentence"
affects: [phase-03-evaluation, phase-04-dashboard]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Single orchestration function (train_and_evaluate) is the only caller of clean.run/build_features.run/baseline.run/train_xgboost/save_xgboost/score_holdout -- no other module wires the full pipeline"
    - "Row-identity guaranteed by inner-joining baseline lag_7/lag_364 predictions onto the feature-matrix partition on (date, store, item), then asserting merged row count equals both input row counts before proceeding (validation block and holdout block both use this pattern)"
    - "Curated RuntimeError discipline (mirroring ingest.py): the D-05 gate failure and the MODL-03 row-mismatch failure each raise one operator-actionable RuntimeError, never a raw stack trace, caught at the Typer CLI boundary"
    - "Headline % improvement isolated in its own single-purpose function (compute_headline_improvement) referencing only baseline_lag7_wape/xgboost_wape, so the D-04 denominator lock is structurally unambiguous rather than embedded in a larger expression"

key-files:
  created:
    - src/forecasting/models/train.py
    - tests/test_train.py
  modified:
    - .gitignore

key-decisions:
  - "Added baseline.run(cfg) into train_and_evaluate (not explicitly named in Task 1/2 action text but required by the plan's stated Output/Verification: a real run must produce models/baseline_params.json) -- Rule 2 auto-fix"
  - "Excluded data/processed/features.parquet from git via .gitignore -- Phase 1's 01-REVIEW.md WR-03 flagged this ~19MB regenerable intermediate as a portfolio-repo bloat risk that was never fixed; this plan's real end-to-end run was the first to actually materialize the file in a git-tracked worktree, so the gap was closed here rather than deferred again"
  - "score_holdout takes cfg, model, holdout_features, holdout_baseline (unmerged) per the plan's exact signature and performs its own inner-join + row-count assertion internally, rather than accepting a pre-merged frame -- keeps the MODL-03 guarantee testable in isolation with mismatched-key fixtures"

patterns-established:
  - "Orchestration modules re-derive X_cols (exclude {date, sales}) at each fit/predict boundary rather than trusting a caller-supplied column list, consistent with xgboost_model.py's existing leakage-guard pattern"

requirements-completed: [MODL-03]

# Metrics
duration: 32min
completed: 2026-07-18
---

# Phase 2 Plan 4: Training Orchestration, D-05 Validation Gate, Identical-Row Holdout Scoring Summary

**Single `python -m forecasting.models.train` Typer command materializes data, trains baseline + XGBoost, gates on validation WAPE (XGBoost 0.0966 vs. best naive 0.1356 on Jul-Sep 2017), and scores both models on an identical 46,000-row Oct-Dec 2017 holdout for a verified 34.7% next-day WAPE improvement over the lag_7 baseline.**

## Performance

- **Duration:** 32 min
- **Started:** 2026-07-18T01:07:00-05:00
- **Completed:** 2026-07-18T01:38:55-05:00
- **Tasks:** 3 completed
- **Files modified:** 3 (2 created, 1 modified) plus generated artifacts (models/*.json, data/processed/holdout_predictions.parquet)

## Accomplishments
- `ensure_artifacts` materializes `data/interim/sales_clean.parquet` and `data/processed/features.parquet` from the real Kaggle CSV when missing, closing the RESEARCH-flagged "environment availability" gap (neither had ever been generated in this project before)
- `train_and_evaluate` is the single orchestration path: baseline + XGBoost train against the real 638,500-row pool, and the D-05 gate reproduced RESEARCH's exact validation numbers (lag_7 0.1373, lag_364 0.1356, XGBoost 0.0966) on a live run
- `score_holdout` inner-joins baseline and XGBoost holdout predictions on `(date, store, item)`, asserts identical row coverage (MODL-03), and writes a tidy 46,000-row `holdout_predictions.parquet` (500 series x 92 days, Oct 1-Dec 31 2017)
- The headline is honest and plausible per PITFALLS.md #5's guardrail: XGBoost improves next-day WAPE by **34.7%** over lag_7 on the holdout (0.1660 -> 0.1085), well inside the "defensible, not suspicious" range
- `models/xgboost_model.json` (3.5MB), `models/baseline_params.json`, and `data/processed/holdout_predictions.parquet` were all produced and committed from a real pipeline run, not synthetic fixtures

## Task Commits

Each task was committed atomically:

1. **Task 1: Orchestration + D-05 validation gate + data materialization** - `0593e64` (feat)
2. **Task 2: Identical-row holdout scoring + predictions artifact (MODL-03)** - `102e535` (feat)
3. **Task 3: test_train.py (gate logic + identical-row parity)** - `e9520f1` (test)

_Note: Task 3 carried `tdd="true"` in the plan but followed the implementation (Tasks 1-2), not a RED-first cycle -- see TDD Gate Compliance below._

## Files Created/Modified
- `src/forecasting/models/train.py` - `ensure_artifacts`, `run_validation_gate`, `score_holdout`, `compute_headline_improvement`, `train_and_evaluate`, Typer `train` CLI
- `tests/test_train.py` - D-05 gate True/False cases, D-04 headline-denominator lock, MODL-03 identical-row positive/negative cases
- `.gitignore` - added `data/processed/features.parquet` exclusion (see Deviations)
- `models/baseline_params.json`, `models/xgboost_model.json` - generated by a real run, committed in Task 1
- `data/processed/holdout_predictions.parquet` - generated by a real run, committed in Task 2

## Decisions Made
- `baseline.run(cfg)` is called inside `train_and_evaluate` so a single `train` invocation produces all three required artifacts (`baseline_params.json`, `xgboost_model.json`, `holdout_predictions.parquet`) without a separate manual step
- Validation-block row alignment (baseline lag_7/lag_364 merged onto the feature-matrix validation partition) uses the same inner-join + row-count-assertion pattern as `score_holdout`'s holdout-side guarantee, even though the plan's acceptance criteria only required the assertion on the holdout path -- applying it symmetrically ensures the D-05 gate itself can never silently compare mismatched rows
- `compute_headline_improvement` was extracted as its own single-expression function (rather than inlined in `train_and_evaluate`) specifically so the D-04 lag_7-only denominator is structurally isolated from `best_naive`/`lag_364`, satisfying both the acceptance-criteria grep and the underlying intent unambiguously

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing Critical] Added `baseline.run(cfg)` call to produce `models/baseline_params.json`**
- **Found during:** Task 1 (first real end-to-end run)
- **Issue:** The plan's task actions describe calling `predict_baseline(interim_df)` directly but never mention invoking `baseline.run(cfg)`; without it, a real `train` invocation never wrote `models/baseline_params.json`, contradicting the plan's own `<objective>` Output line ("plus the `models/xgboost_model.json`, `models/baseline_params.json`, and holdout predictions artifact produced by a real run") and the top-level `<verification>` section.
- **Fix:** Added `baseline.run(cfg)` at the top of `train_and_evaluate`, right after `ensure_artifacts`.
- **Files modified:** `src/forecasting/models/train.py`
- **Verification:** Real end-to-end run confirmed `models/baseline_params.json` is written.
- **Committed in:** `0593e64` (Task 1 commit)

**2. [Rule 1/2 - Repo hygiene, closes a pre-existing flagged gap] Excluded `data/processed/features.parquet` from git**
- **Found during:** Task 1 (first real end-to-end run materialized the ~19MB file for the first time in this project's history)
- **Issue:** Phase 1's `01-REVIEW.md` (WR-03) had already flagged that `data/processed/` being fully git-tracked would let `build_features.run()`'s full ~19MB feature matrix get committed, contradicting CLAUDE.md's stated pattern of committing only small pre-aggregated artifacts for the dashboard -- but no fix had been applied, and no prior plan had actually run the pipeline against real data to trigger it.
- **Fix:** Added `data/processed/features.parquet` to `.gitignore` (directory itself, and the small tidy `holdout_predictions.parquet`, remain tracked).
- **Files modified:** `.gitignore`
- **Verification:** `git status --short` after a real run confirms `features.parquet` is no longer listed as untracked/stageable; `models/*.json` and `holdout_predictions.parquet` remain tracked.
- **Committed in:** `0593e64` (Task 1 commit)

---

**Total deviations:** 2 auto-fixed (1 missing critical functionality, 1 repo-hygiene fix closing a previously-flagged, previously-unfixed gap)
**Impact on plan:** Both were necessary for the plan's own stated verification criteria to actually hold on a real run; no scope creep beyond what the plan's Output/Verification sections already required.

## TDD Gate Compliance

Task 3 (`tests/test_train.py`) carried `tdd="true"` in the plan but had no `<implementation>` block -- only `<behavior>` and `<action>` -- and was sequenced after Tasks 1-2, which already fully implemented `train.py`. This is a test-after pattern, not a RED-first TDD cycle: no `test(...)` commit preceded a `feat(...)` commit for this plan's functionality (the reverse order: `feat` x2 then `test`). All 5 new tests passed immediately on first run against the existing implementation (no failing-red-then-green iteration was possible or needed, since the code under test already existed). This mirrors how `tests/test_baseline.py` and `tests/test_xgboost_model.py` were structured in this phase's precedent (though those were written within the same-plan tdd cycle as their implementation, per Plan 02-03's own two-tdd-task structure). Flagged here for visibility; no gate was skipped that the plan's own task structure required.

## Issues Encountered
- `data/raw/train.csv` is gitignored and therefore was absent in this worktree (each git worktree only carries tracked files); copied it in locally from the main checkout to run the real end-to-end verification the plan's `<verification>` section requires. This copy was not committed (still gitignored) and does not appear in any task commit.
- Windows/Git Bash background-process output buffering meant the first `python -m forecasting.models.train` invocation initially appeared to produce empty output; re-running with explicit output redirection to a file confirmed the run succeeded and just hadn't flushed to the tool's live capture in time.

## User Setup Required

None - no external service configuration required. (The real Kaggle dataset must exist at `data/raw/train.csv`, exactly as documented by Phase 1's `ingest` command, for a real `train` run to materialize artifacts from scratch; this is pre-existing project setup, not new to this plan.)

## Next Phase Readiness

- `data/processed/holdout_predictions.parquet` (tidy `date, store, item, actual, baseline_lag7_pred, baseline_lag364_pred, xgboost_pred`, 46,000 rows) is ready for Phase 3's evaluation/reporting stage to consume directly -- no further row-alignment work needed.
- `models/xgboost_model.json` and `models/baseline_params.json` are committed, native-format artifacts ready for Phase 3/4 to load without retraining.
- The verified headline ("XGBoost improves next-day demand forecast WAPE by 34.7% over a seasonal-naive (lag_7) baseline on a 3-month holdout") is ready to feed Phase 3's report and Phase 4's README, using the exact D-02-locked wording.
- No blockers identified for downstream plans.

---
*Phase: 02-baseline-xgboost-models-with-walk-forward-validation*
*Completed: 2026-07-18*

## Self-Check: PASSED

- FOUND: src/forecasting/models/train.py
- FOUND: tests/test_train.py
- FOUND: models/baseline_params.json
- FOUND: models/xgboost_model.json
- FOUND: data/processed/holdout_predictions.parquet
- FOUND commit: 0593e64 (feat)
- FOUND commit: 102e535 (feat)
- FOUND commit: e9520f1 (test)
