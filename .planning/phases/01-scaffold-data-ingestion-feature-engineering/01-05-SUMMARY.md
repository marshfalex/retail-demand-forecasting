---
phase: 01-scaffold-data-ingestion-feature-engineering
plan: 05
subsystem: testing
tags: [pytest, leakage-testing, synthetic-fixtures, time-series-split]

# Dependency graph
requires:
  - phase: 01-04
    provides: "train_val_holdout_split(df, cfg) and build_features(df, cfg) — the modules under test"
provides:
  - "Synthetic multi-(store,item) fixture (tests/conftest.py) with disjoint sales value bands"
  - "Four FEAT-03 leakage proofs: no cross-series contamination, lag_k alignment, NaN-count alignment, rolling strictly past-only"
  - "Split disjointness/cutoff-correctness verification (FEAT-02), sourced only from Config"
affects: [phase-02-models, phase-03-evaluation]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Shared pytest fixtures in tests/conftest.py: synthetic_sales_df (two disjoint-valued (store,item) series) and test_config (real Config via load_config())"
    - "build_features_no_dropna test helper composes the same calendar/lag/rolling stages as build_features() without the final dropna, to inspect pre-dropna NaN counts without modifying production code"
    - "Test date construction derived from cfg cutoffs (train_end/holdout_start/holdout_end +/- offsets), never literal date strings, per Pitfall 4"

key-files:
  created:
    - tests/conftest.py
  modified:
    - tests/test_build_features.py
    - tests/test_split.py

key-decisions:
  - "build_features_no_dropna lives in tests/conftest.py (not src/) since the plan's files_modified scope excludes src/ — it composes the existing exported pure functions (add_calendar_features, add_lag_features, add_rolling_features) rather than adding a new src-side code path"
  - "Refactored test_split.py's date-construction helpers to derive entirely from cfg cutoffs (Timestamp +/- Timedelta) instead of literal 2017- dates, satisfying Pitfall 4 for the whole file, not just the new tests"

patterns-established:
  - "Pattern: leakage-proof tests compare against hand-computed expected values (exact equality for lag_k, <1e-9 tolerance for rolling mean/std) rather than re-deriving via the same pandas rolling call, so a bug in the implementation can't accidentally match a bug in the test"

requirements-completed: [FEAT-03]

# Metrics
duration: 20min
completed: 2026-07-16
---

# Phase 01 Plan 05: Leakage-Proof Test Suite Summary

**Synthetic-fixture pytest suite proving build_features() has zero cross-series leakage, correct lag_k alignment, NaN counts matching group starts, and strictly past-only rolling windows, plus split disjointness/cutoff tests verifying train_val_holdout_split() against Config alone.**

## Performance

- **Duration:** ~20 min
- **Started:** 2026-07-16T18:23:00Z (approx)
- **Completed:** 2026-07-16T18:43:01Z
- **Tasks:** 3/3
- **Files modified:** 3 (1 created, 2 extended)

## Accomplishments
- `tests/conftest.py` provides a deterministic two-series fixture (store=1/item=1 sales in 100-499, store=2/item=5 sales in 500-899), 400 rows each, exercising `lag_28` fully and giving `lag_365` a defined boundary (35 non-NaN rows per group)
- All four CONTEXT-required FEAT-03 leakage properties are now proven by dedicated tests: cross-series value-band separation, `lag_k` == same-group value at `t-k`, NaN count == lag offset at each group's start (pre-dropna), and `rolling_mean_7`/`rolling_std_7` match a hand-computed strictly-past-only window
- A guard test confirms zero NaN in any generated lag/rolling column after `build_features`'s dropna (D-07)
- `tests/test_split.py` extended with disjointness (pairwise-empty + full coverage), train-cutoff, and holdout-window tests — all cutoffs sourced from `cfg`, zero `2017-` literals anywhere in the file (existing `_sample_df` helper refactored to derive dates from `cfg.train_end`/`cfg.holdout_start` instead of hardcoded strings)
- All 7 pre-existing Plan 01-04 tests still pass unchanged in behavior (test_split.py's 3 pre-existing tests now take `cfg` as a parameter to `_sample_df`, same assertions)

## Task Commits

Each task was committed atomically:

1. **Task 1: conftest.py — deterministic multi-group synthetic fixture** - `5e2dd54` (test)
2. **Task 2: test_build_features.py — the four FEAT-03 leakage proofs** - `7d9d613` (test)
3. **Task 3: test_split.py — disjoint, cutoff-correct partitions (FEAT-02 verification)** - `5e1e562` (test)

**Plan metadata:** (this commit, to follow)

_Note: This is a test-only plan; all three tasks are `test` commits, no `feat`/`fix` commits needed since no production code changed._

## Files Created/Modified
- `tests/conftest.py` - `synthetic_sales_df` (two disjoint-valued series fixture), `test_config` (real Config fixture), `build_features_no_dropna` (pre-dropna helper for NaN-count inspection)
- `tests/test_build_features.py` - Added 5 new tests (4 FEAT-03 leakage proofs + 1 dropna guard) on top of the 5 pre-existing Plan 01-04 tests; 9 tests total
- `tests/test_split.py` - Added 3 new tests (disjointness, train-cutoff, holdout-window) using a full-range fixture; refactored the pre-existing 3 tests' `_sample_df` helper to derive dates from `cfg` instead of literals; 6 tests total

## Decisions Made
- Kept `build_features_no_dropna` as a plain module-level function (not a fixture) in `conftest.py`, imported directly by `test_build_features.py` via `from conftest import build_features_no_dropna` — pytest's default "prepend" import mode makes this resolve correctly since `tests/` has no `__init__.py`
- Refactored `test_split.py`'s date-literal-based `_sample_df` to accept `cfg` and compute its date range via `Timestamp(cfg.train_end) - Timedelta(...)`, eliminating all `2017-` literals from the file (not just the new tests) to fully satisfy Pitfall 4 and the plan's acceptance criteria, which checks the whole file

## Deviations from Plan

None - plan executed exactly as written. The refactor of `test_split.py`'s pre-existing `_sample_df` helper (adding a `cfg` parameter, removing literal dates) is within the plan's explicit allowance to "refactor them onto shared fixtures only if the plan calls for it and they still pass" — required here because the plan's own acceptance criterion ("contain no `2017-` literal") applies to the whole file, and all 3 pre-existing tests still pass unchanged in assertions after the refactor.

## Issues Encountered
None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- FEAT-03 is fully satisfied: Phase 2 (models) can trust `build_features()` output is leakage-free, proven on synthetic fixtures independent of the real Kaggle dataset
- FEAT-02 is verified end-to-end: `train_val_holdout_split()` is confirmed disjoint and cutoff-correct against `Config` alone
- Test suite is Kaggle-data-independent, satisfying the Phase 3 CI-without-Kaggle requirement early
- No blockers identified

---
*Phase: 01-scaffold-data-ingestion-feature-engineering*
*Completed: 2026-07-16*

## Self-Check: PASSED

All created/modified files verified present on disk (tests/conftest.py, tests/test_build_features.py, tests/test_split.py, 01-05-SUMMARY.md); all referenced commit hashes (5e2dd54, 7d9d613, 5e1e562, a3dd2bd) verified present in git log.
