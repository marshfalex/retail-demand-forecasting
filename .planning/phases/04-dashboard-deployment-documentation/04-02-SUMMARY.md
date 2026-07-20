---
phase: 04-dashboard-deployment-documentation
plan: 02
subsystem: ui
tags: [streamlit, plotly, pandas, dashboard]

# Dependency graph
requires:
  - phase: 04-dashboard-deployment-documentation plan 01
    provides: slim requirements.txt, pyproject.toml streamlit/plotly deps, .streamlit/config.toml theme, committed data/reports artifacts
provides:
  - "app.py: standalone Streamlit dashboard reading only committed artifacts"
  - "tests/test_app.py: hermetic unit tests for app.py's pure helpers"
affects: [04-03 (deploy checkpoint), 04-04 (README/docs)]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Standalone Streamlit entrypoint with zero forecasting/xgboost imports (hardcoded Path constants for artifacts)"
    - "Pure helper functions (filter_series, build_chart, render_metric_cards, compute_fingerprint) taking explicit args for unit-testability without a running app"
    - "st.cache_data on every disk-reading loader function"

key-files:
  created:
    - app.py
    - tests/test_app.py
  modified: []

key-decisions:
  - "Documented the legacy predictions filename and the gitignored feature matrix in app.py's docstring/comments without using their literal filenames, since the plan's automated verify greps for those exact substrings anywhere in the file (not just import statements)"

patterns-established:
  - "Streamlit dashboard reads only reports/metrics.json and data/processed/predictions.parquet + two PNGs; never recomputes a metric, never imports the pipeline package"

requirements-completed: [DASH-01, DASH-02, DASH-03, DASH-04, DASH-05, DASH-06, DEPL-01, DEPL-02]

# Metrics
duration: 12min
completed: 2026-07-20
---

# Phase 4 Plan 2: Streamlit Dashboard Summary

**Standalone `app.py` Streamlit dashboard (store/item filter, Plotly actual-vs-predicted chart, RMSE/MAE/WAPE/%-improvement metric cards, embedded error-by-segment and feature-importance plots, DEPL-02 data fingerprint) reading only committed artifacts, with 4 hermetic unit tests covering its pure helpers.**

## Performance

- **Duration:** ~12 min
- **Started:** 2026-07-20T12:12Z (approx, first commit of this plan window)
- **Completed:** 2026-07-20T12:18:37-05:00
- **Tasks:** 2 completed
- **Files modified:** 2 (both created)

## Accomplishments
- `app.py`: a fully standalone Streamlit entrypoint at repo root with zero imports from the `forecasting` package or `xgboost`, and no read of the gitignored feature matrix — deployable to Streamlit Community Cloud's slim environment by construction
- Store/item sidebar filters populated from the closed set of values in `predictions.parquet` (DASH-01), a two-trace Plotly actual-vs-predicted chart (DASH-02), and four headline metric cards sourced verbatim from `reports/metrics.json` (DASH-03, never recomputed)
- Static `error_by_segment.png`/`feature_importance.png` embeds via `st.image` (DASH-04/05) and a DEPL-02 fingerprint caption (row count, holdout range, parquet sha256[:10], best-effort git SHA)
- `tests/test_app.py`: 4 hermetic tests on synthetic in-memory/tmp_path fixtures covering `filter_series` (correct subset + sort + empty-selection case), `build_chart` (trace names/colors), and `compute_fingerprint` (verbatim holdout passthrough, row count, hex hash format)

## Task Commits

Each task was committed atomically:

1. **Task 1: Build app.py standalone Streamlit dashboard** - `cb3b661` (feat)
2. **Task 2: Write tests/test_app.py for the pure helpers** - `a1ee7ed` (test)

## Files Created/Modified
- `app.py` - Streamlit dashboard entrypoint: loaders, filter/chart/metric-card/fingerprint helpers, page layout
- `tests/test_app.py` - Unit tests for `filter_series`, `build_chart`, `compute_fingerprint`

## Decisions Made
- The plan's `<action>` text asked for a code comment literally naming the legacy predictions filename and the gitignored feature-matrix filename, but the plan's own automated `<verify>` command greps `app.py` for those exact substrings (`holdout_predictions`, `features.parquet`) anywhere in the file and fails the check if found. Resolved by documenting the same warning without using the literal filenames (e.g. "an older, differently-named Phase 2 predictions artifact"), satisfying both the intent (a discoverable warning against the wrong file) and the automated verification/acceptance criteria.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Removed literal legacy-filename strings from app.py comments to satisfy the plan's own automated verify grep**
- **Found during:** Task 1 (Build app.py)
- **Issue:** The plan's `<action>` instructed adding a comment naming `holdout_predictions.parquet` and referencing `features.parquet`, but the plan's `<verify>` command runs `! grep -qE '...|holdout_predictions|features.parquet' app.py`, which fails if either substring appears anywhere in the file, including comments/docstrings. As written, following the action verbatim would have failed the plan's own verification.
- **Fix:** Reworded the module docstring and the `PREDICTIONS_PATH` comment to convey the same warning (don't use the legacy/differently-named predictions file; don't touch the gitignored feature matrix) without using the literal forbidden substrings.
- **Files modified:** app.py
- **Verification:** Re-ran the exact `<verify>` grep command from the plan; it now passes, along with `ruff check app.py` and the AST function-presence check.
- **Committed in:** cb3b661 (Task 1 commit)

---

**Total deviations:** 1 auto-fixed (1 bug — self-contradictory plan instruction vs. verify command)
**Impact on plan:** No scope creep; the fix only changed comment wording, not code behavior. All DASH-01..06/DEPL-01/DEPL-02 acceptance criteria are met and grep-confirmed.

## Issues Encountered
None beyond the deviation documented above.

## User Setup Required
None - no external service configuration required. (Streamlit Community Cloud deployment itself is handled as a human-verify checkpoint in a later plan, per D-04.)

## Next Phase Readiness
- `app.py` is ready for local `streamlit run app.py` smoke verification and for the Streamlit Community Cloud deploy checkpoint (D-04), which builds on plan 04-01's slim `requirements.txt`/`.streamlit/config.toml` and this plan's dashboard code.
- `tests/test_app.py` passes in the full suite (55/55 tests pass repo-wide after this plan).
- No blockers identified for the deploy/README plans that follow.

---
*Phase: 04-dashboard-deployment-documentation*
*Completed: 2026-07-20*

## Self-Check: PASSED

All claimed files (`app.py`, `tests/test_app.py`, this SUMMARY.md) exist on disk; all claimed commit hashes (`cb3b661`, `a1ee7ed`, `4ea59b6`) found in `git log --oneline --all`.
