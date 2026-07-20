---
phase: 04-dashboard-deployment-documentation
plan: 01
subsystem: infra
tags: [streamlit, plotly, requirements, pyproject, deployment, git-artifacts]

# Dependency graph
requires:
  - phase: 03-evaluation-report-testing-ci
    provides: reports/metrics.json, reports/evaluation.md, reports/figures/*.png (evaluation artifacts to commit)
  - phase: 02-baseline-xgboost-models-with-walk-forward-validation
    provides: data/processed/predictions.parquet (holdout predictions to commit)
provides:
  - Slim D-01 requirements.txt (streamlit, plotly, pandas, pyarrow only) for Streamlit Community Cloud deploy
  - pyproject.toml with streamlit+plotly as first-class deps and tightened pyarrow bound
  - .streamlit/config.toml theme (steelblue accent, locked UI-SPEC colors)
  - Git-tracked dashboard artifacts (predictions.parquet, metrics.json, evaluation.md, 4 figure PNGs)
affects: [04-02, 04-03, 04-04, deployment]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "requirements.txt is the deploy-time dependency manifest (Streamlit Cloud reads it before pyproject.toml); kept intentionally slim/divergent from pyproject.toml's full pipeline dep list"

key-files:
  created:
    - .streamlit/config.toml
  modified:
    - requirements.txt
    - pyproject.toml

key-decisions:
  - "requirements.txt fully replaced (not appended) with the 4-line D-01 slim list per RESEARCH.md Pitfall 1"
  - "streamlit/plotly added to pyproject.toml [project].dependencies (first-class), not [project.optional-dependencies].dev"
  - "pyarrow bound tightened to >=13.0.0,<25 in both files per RESEARCH.md Pitfall 5"

patterns-established:
  - "Dashboard artifacts (predictions.parquet, reports/) are committed explicitly by path, never via blanket `git add reports/` or `git add -A`, to avoid sweeping in unrelated files"

requirements-completed: [DASH-06, DEPL-02]

# Metrics
duration: 3min
completed: 2026-07-20
---

# Phase 4 Plan 1: Deploy-Readiness Fixes Summary

**Slimmed requirements.txt to the D-01 four-package Streamlit Cloud manifest, added streamlit/plotly to pyproject.toml, created the steelblue theme config, and committed the previously-untracked dashboard artifacts (predictions.parquet + reports/ tree) so a deploy-from-main has data to render.**

## Performance

- **Duration:** 3 min
- **Started:** 2026-07-20T17:06:26Z
- **Completed:** 2026-07-20T17:08:40Z
- **Tasks:** 3
- **Files modified:** 9 (requirements.txt, pyproject.toml, .streamlit/config.toml created, plus 7 dashboard artifact files newly tracked)

## Accomplishments
- `requirements.txt` now lists exactly `streamlit>=1.56.0`, `plotly>=6.9.0`, `pandas==3.0.3`, `pyarrow>=13.0.0,<25` — no xgboost/kaggle/pandera/scikit-learn bloat for the Streamlit Cloud build
- `pyproject.toml` gained streamlit+plotly as first-class product dependencies (not dev-only) with the pyarrow upper bound tightened to match
- `.streamlit/config.toml` created with the locked UI-SPEC theme (`#4682B4` primary, `#FFFFFF` background, `#F0F2F6` secondary background, `#31333F` text)
- All previously-untracked dashboard artifacts (`data/processed/predictions.parquet`, `reports/metrics.json`, `reports/evaluation.md`, and the four `reports/figures/*.png`) are now git-tracked, giving a deploy-from-main something to render

## Task Commits

Each task was committed atomically:

1. **Task 1: Replace requirements.txt with slim D-01 list and extend pyproject.toml** - `aca6878` (chore)
2. **Task 2: Create .streamlit/config.toml theme** - `fd26b05` (feat)
3. **Task 3: Commit the untracked dashboard artifacts to git** - `5331526` (chore)

**Plan metadata:** (this commit, docs: complete plan)

## Files Created/Modified
- `requirements.txt` - Fully replaced with the 4-line slim D-01 deploy manifest
- `pyproject.toml` - Added streamlit/plotly to `[project].dependencies`, tightened pyarrow bound
- `.streamlit/config.toml` - New Streamlit theme config with steelblue accent
- `data/processed/predictions.parquet` - Now git-tracked (was untracked)
- `reports/metrics.json` - Now git-tracked (was untracked)
- `reports/evaluation.md` - Now git-tracked (was untracked)
- `reports/figures/error_by_segment.png` - Now git-tracked (was untracked)
- `reports/figures/feature_importance.png` - Now git-tracked (was untracked)
- `reports/figures/residuals.png` - Now git-tracked (was untracked)
- `reports/figures/worst_series.png` - Now git-tracked (was untracked)

## Decisions Made
- Replaced (not appended to) `requirements.txt` — the deployed cloud env should only see dashboard-relevant packages, keeping install time and footprint minimal on the free tier.
- Added streamlit/plotly to `pyproject.toml`'s main `dependencies` list rather than `[project.optional-dependencies].dev`, since the dashboard is a first-class deliverable, not a dev-only tool.
- Left the stale legacy `data/processed/holdout_predictions.parquet` untouched and tracked as-is per plan instruction — the app never reads it.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- `requirements.txt`, `pyproject.toml`, and `.streamlit/config.toml` are ready for the dashboard app build-out (plan 02) and eventual Streamlit Community Cloud deploy (later plan in this phase).
- Dashboard data artifacts are committed to the local branch; push to origin is deferred to the deploy plan per this plan's scope boundary.

---
*Phase: 04-dashboard-deployment-documentation*
*Completed: 2026-07-20*

## Self-Check: PASSED

All created files found on disk (.streamlit/config.toml, requirements.txt, data/processed/predictions.parquet) and all task commits (aca6878, fd26b05, 5331526) found in git log.
