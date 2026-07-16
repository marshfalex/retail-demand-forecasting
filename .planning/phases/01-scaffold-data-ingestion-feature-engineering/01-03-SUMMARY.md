---
phase: 01-scaffold-data-ingestion-feature-engineering
plan: 03
subsystem: data
tags: [pandera, pandas, pyarrow, schema-validation, pytest]

# Dependency graph
requires:
  - phase: 01-scaffold-data-ingestion-feature-engineering (plan 02)
    provides: Real dataset bounds (store 1-10, item 1-50, date 2013-01-01..2017-12-31, 913,000 rows), Config/load_config
provides:
  - "src/forecasting/data/schema.py: RawSalesSchema (raw CSV contract, date as str) and InterimSalesSchema (typed interim contract, date as Timestamp, coerce=True), both strict=True with real-data store/item/sales bounds"
  - "src/forecasting/data/clean.py: clean(df) pure function (validate -> parse date -> dedup -> validate) and run(cfg) I/O wrapper (raw CSV -> interim parquet via pyarrow)"
  - "tests/test_clean.py: 4 tests on synthetic fixtures proving schema strictness, dtype coercion, dedup, and bound enforcement"
affects: [01-04-feature-engineering]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "clean(df) -> df is a pure function with zero disk I/O; run(cfg) is the thin I/O wrapper reading cfg.raw_path and writing cfg.interim_path"
    - "One pandera DataFrameModel pair (Raw/Interim) is the single dtype/bounds contract every downstream stage trusts without re-checking"

key-files:
  created: [src/forecasting/data/schema.py, src/forecasting/data/clean.py, tests/test_clean.py]
  modified: []

key-decisions:
  - "config.yaml left byte-identical to Plan 01 — Plan 02's real dataset bounds matched the A1 assumption exactly (store 1-10, item 1-50, date 2013-01-01..2017-12-31), so no D-03 cutoff adjustment was needed"
  - "pandera 0.32.1's strict-column-set violation raises the batched SchemaErrors (plural) rather than the singular SchemaError raised by field-level bound checks; test_clean_rejects_unexpected_columns asserts against (SchemaError, SchemaErrors) to match this version's actual exception hierarchy rather than the plan's SchemaError-only assumption"

patterns-established:
  - "Raw/Interim schema pair pattern: RawSalesSchema validates untrusted external shape (date as str) before any coercion; InterimSalesSchema (coerce=True) guarantees the typed output contract every later stage receives"

requirements-completed: [DATA-02]

# Metrics
duration: 15min
completed: 2026-07-16
---

# Phase 01 Plan 03: Schema Validation and Cleaning Stage Summary

**pandera Raw/Interim schema pair plus a pure clean() -> InterimSalesSchema-valid DataFrame function, with real-data-verified store/item bounds and a pyarrow parquet I/O wrapper.**

## Performance

- **Duration:** ~15 min
- **Started:** 2026-07-16T18:28:00Z
- **Completed:** 2026-07-16T18:43:00Z
- **Tasks:** 3
- **Files modified:** 3 (all new files)

## Accomplishments
- Defined `RawSalesSchema` and `InterimSalesSchema` in `src/forecasting/data/schema.py` with store/item/sales bounds taken directly from Plan 02's verified real dataset (store 1-10, item 1-50, sales >=0), both `strict=True`, interim schema additionally `coerce=True`
- Implemented `clean(df)` as a pure validate -> parse-date -> dedup -> validate function with zero disk I/O, and `run(cfg)` as the I/O wrapper reading `cfg.raw_path` CSV and writing `cfg.interim_path` parquet via `pyarrow`
- Wrote 4 synthetic-fixture unit tests in `tests/test_clean.py` covering dtype coercion, strict-column rejection, duplicate-key dedup, and negative-sales rejection — all pass, full repo test suite (11 tests) passes
- Confirmed `config.yaml` needed no changes (Plan 02's real bounds matched the A1 assumption exactly)

## Task Commits

Each task was committed atomically:

1. **Task 1: pandera raw + interim schemas (DATA-02 contract)** - `e43905d` (feat)
2. **Task 2: clean() pure function + run() I/O wrapper** - `2559337` (feat)
3. **Task 3: test_clean.py — schema, coercion, dedup on synthetic fixtures** - `a165e0c` (test)

**Plan metadata:** (this commit) - `docs(01-03): complete plan`

## Files Created/Modified
- `src/forecasting/data/schema.py` - `RawSalesSchema` (date: str, strict) and `InterimSalesSchema` (date: Timestamp, strict, coerce=True); store ge=1/le=10, item ge=1/le=50, sales ge=0, sourced from Plan 02's real-data bounds
- `src/forecasting/data/clean.py` - `clean(df)` pure function (RawSalesSchema.validate -> pd.to_datetime -> drop_duplicates(subset=["date","store","item"]) -> InterimSalesSchema.validate) and `run(cfg)` (pd.read_csv -> clean -> to_parquet engine="pyarrow")
- `tests/test_clean.py` - 4 pytest-9-style tests (`@pytest.fixture`, no yield/nose style) on a tiny synthetic raw-shaped DataFrame

## Decisions Made
- config.yaml left unchanged — Plan 02's recorded real bounds (store 1-10, item 1-50, date 2013-01-01..2017-12-31, 913,000 rows) match the A1 assumption exactly, so no D-03 cutoff adjustment applies
- Test for the strict-column-violation case accepts both `pandera.errors.SchemaError` and `pandera.errors.SchemaErrors` (see Deviations below) since pandera 0.32.1 raises the batched plural exception for strict-column mismatches specifically, while field-level bound checks (e.g. negative sales) raise the singular form

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Adjusted unexpected-column test to match pandera 0.32.1's actual exception type**
- **Found during:** Task 3 (test_clean.py)
- **Issue:** The plan's acceptance criteria and research example assumed a strict-column violation raises `pandera.errors.SchemaError` (singular). Running the test against the real pandera 0.32.1 install showed strict-column-set violations instead raise the batched `pandera.errors.SchemaErrors` (plural, a distinct, unrelated exception class — not a subclass of `SchemaError`), while field-level `Field(ge=..., le=...)` bound violations (e.g. negative sales) do raise the singular `SchemaError` as expected.
- **Fix:** Imported both `SchemaError` and `SchemaErrors` in `tests/test_clean.py`; `test_clean_rejects_unexpected_columns` now asserts `pytest.raises((SchemaError, SchemaErrors))` while `test_clean_rejects_negative_sales` still asserts the singular `SchemaError` exactly as planned. Both are pandera's "schema validation failed" signal, just at different validation levels.
- **Files modified:** tests/test_clean.py
- **Verification:** `pytest tests/test_clean.py -x -q` — 4/4 pass; full suite `pytest -q` — 11/11 pass
- **Committed in:** a165e0c (Task 3 commit)

---

**Total deviations:** 1 auto-fixed (1 bug fix, version-behavior correction)
**Impact on plan:** No scope creep — the fix only corrects a test's expected exception type to match the installed pandera version's real behavior; the strictness guarantee (unexpected columns are rejected) is unchanged and still verified.

## Issues Encountered

None beyond the deviation documented above.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- The interim contract (`date: Timestamp, store: int, item: int, sales: int, strict`) is fixed and ready for Plan 04's `build_features.py` to consume via `pd.read_parquet(cfg.interim_path)`
- `clean.run(cfg)` has not been exercised against the real `data/raw/train.csv` in this worktree (gitignored, absent by design — unit tests use synthetic fixtures per the plan). A manual sanity run (`PYTHONPATH=src python -c "from forecasting.config import load_config; from forecasting.data.clean import run; run(load_config())"`) against the real file is recommended before or during Plan 04 to confirm the interim parquet writes cleanly at full 913,000-row scale, but is not a blocker — `clean()`'s logic is fully covered by unit tests.
- No blockers.

---
*Phase: 01-scaffold-data-ingestion-feature-engineering*
*Completed: 2026-07-16*

## Self-Check: PASSED

All created files and commit hashes verified present:
- src/forecasting/data/schema.py: FOUND
- src/forecasting/data/clean.py: FOUND
- tests/test_clean.py: FOUND
- .planning/phases/01-scaffold-data-ingestion-feature-engineering/01-03-SUMMARY.md: FOUND
- e43905d: FOUND
- 2559337: FOUND
- a165e0c: FOUND
- dc4e4d2: FOUND
