---
phase: 01-scaffold-data-ingestion-feature-engineering
plan: 02
subsystem: data
tags: [kaggle, kagglehub, ingestion, typer, pandas]

# Dependency graph
requires:
  - phase: 01-scaffold-data-ingestion-feature-engineering (plan 01)
    provides: Config/load_config with raw_path, project scaffold, ruff/pre-commit hygiene
provides:
  - "One-command Kaggle fetch (src/forecasting/data/ingest.py): kagglehub primary, kaggle CLI fallback, skip-if-exists, credential-safe error UX"
  - "README ## Setup documenting the one-time Kaggle token + competition-rules acceptance and the fetch command"
  - "Real dataset bounds recorded for Plan 03's pandera schema: store 1-10, item 1-50, date 2013-01-01..2017-12-31, 913,000 rows"
affects: [01-03-clean-and-validate, 01-04-feature-engineering]

# Tech tracking
tech-stack:
  added: [kagglehub, kaggle (CLI/API), typer]
  patterns:
    - "fetch(cfg, force=False) -> Path is the sole Kaggle-talking function; callers never touch kagglehub/kaggle directly"
    - "typer.Typer() app wrapping a single `ingest` command as the documented CLI entry point (python -m forecasting.data.ingest)"
    - "Credential-missing paths raise a single curated RuntimeError message naming both setup steps, never a raw stack trace or logged secret"

key-files:
  created: [src/forecasting/data/ingest.py]
  modified: [README.md, .gitignore]

key-decisions:
  - "Kaggle's credential flow changed to a single API token at ~/.kaggle/access_token (or KAGGLE_API_TOKEN env var); legacy kaggle.json / KAGGLE_USERNAME+KAGGLE_KEY still supported as fallback — ingest.py's error message and README document both paths"
  - "Real dataset bounds match the A1 assumption exactly: no schema/config adjustment needed for Plan 03"

patterns-established:
  - "Single fetch() choke point for all external data acquisition, with skip-if-exists idempotency and a two-tier (kagglehub -> kaggle CLI) fallback"

requirements-completed: [DATA-01]

# Metrics
duration: 10min
completed: 2026-07-16
---

# Phase 01 Plan 02: Kaggle Data Ingestion Summary

**One-command Kaggle fetch (kagglehub primary, kaggle CLI fallback) verified end-to-end against the real Store Item Demand Forecasting Challenge dataset — bounds match the A1 assumption exactly (10 stores, 50 items, 2013-01-01 to 2017-12-31, 913,000 rows).**

## Performance

- **Duration:** ~10 min (continuation run — Task 1 automation was already committed; this run resumed at Task 2's post-approval steps)
- **Started:** 2026-07-16T13:05:00Z (approx, continuation resume)
- **Completed:** 2026-07-16T13:15:00Z
- **Tasks:** 2 (Task 1 previously committed; Task 2 checkpoint resolved and finished this run)
- **Files modified:** 0 new (SUMMARY.md is the only new file this run; ingest.py/README.md were already committed in Task 1)

## Accomplishments
- Verified the documented fetch command (`PYTHONPATH=src python -m forecasting.data.ingest`) succeeds in a fresh worktree using kagglehub's cache, with credentials and competition-rules acceptance already in place from the human checkpoint
- Confirmed `data/raw/train.csv` (17,333,449 bytes, matching Kaggle's listed size) is present locally and correctly gitignored — `git status --porcelain` shows no untracked data or credential files
- Inspected the real dataset with pandas and recorded concrete bounds for Plan 03's pandera schema (see below)
- Confirmed the real bounds match the Assumptions Log A1 estimate exactly — no config.yaml date-cutoff or schema-range adjustment is needed in Plan 03

## Real Dataset Bounds (for Plan 03)

Inspected via `pandas.read_csv("data/raw/train.csv")`:

| Field | Value |
|-------|-------|
| Row count (`len(df)`) | 913,000 |
| `store` range | 1 – 10 (10 unique stores) |
| `item` range | 1 – 50 (50 unique items) |
| `date` range | 2013-01-01 – 2017-12-31 |
| `date` dtype | `str` (pandas 3.0 string dtype on read; requires `pd.to_datetime` conversion — not yet parsed as datetime by `read_csv` defaults) |
| `store` dtype | `int64` |
| `item` dtype | `int64` |
| `sales` dtype | `int64` |

**A1 assumption comparison: MATCH.** The assumed values (store 1-10, item 1-50, dates 2013-01-01..2017-12-31, ~913K rows) are exactly correct — actual row count is precisely 913,000, and all ranges match with no deltas. Plan 03 can use these bounds directly in its pandera schema and does not need to adjust `config.yaml` date cutoffs per D-03.

Note for Plan 03: `date` is read by pandas as a plain string column (pandas 3.0's default string dtype), not auto-parsed as datetime — the clean/validate stage will need an explicit `pd.to_datetime(df["date"])` conversion before any date-based validation or feature engineering.

## Task Commits

Each task was committed atomically:

1. **Task 1: Kaggle fetch module (kagglehub primary, kaggle CLI fallback)** - `37d8284` (feat) — original implementation
2. **Task 1 (fix): Document Kaggle access-token auth flow** - `ebecabf` (fix) — updated README/error message for Kaggle's new single-token credential flow
3. **Task 2: checkpoint:human-verify** - resolved by user (Kaggle token setup + competition rule acceptance + successful fetch, verified train.csv size 17,333,449 bytes matches Kaggle's listing); this continuation run re-ran the fetch in a fresh worktree and recorded the real bounds — no new source commits required, only this SUMMARY.md

**Plan metadata:** (this commit) - `docs(01-02): complete plan`

## Files Created/Modified
- `src/forecasting/data/ingest.py` - `fetch(cfg, force=False)` (kagglehub primary, kaggle CLI fallback, skip-if-exists, credential-safe error UX) and a `typer` `ingest` CLI command — committed in Task 1 (37d8284, ebecabf), verified working this run
- `README.md` - `## Setup` section documenting the Kaggle single-token auth flow, legacy kaggle.json/env-var fallback, competition rule acceptance, and the fetch command — committed in Task 1 (37d8284, ebecabf)
- `data/raw/train.csv` - real dataset fetched this run (17,333,449 bytes); gitignored, not committed

## Decisions Made
- Kaggle changed its credential flow to a single API token at `~/.kaggle/access_token` (or `KAGGLE_API_TOKEN` env var) since this plan was originally researched; `kagglehub` 1.0.2 and `kaggle` 2.2.3 (the versions in use) support this natively alongside the legacy `kaggle.json`/`KAGGLE_USERNAME`+`KAGGLE_KEY` path. `ingest.py`'s `CREDENTIAL_HELP` message and the README document both paths so either credential style works.
- Real dataset bounds match the A1 assumption exactly (see table above) — no schema-range or `config.yaml` date-cutoff adjustment is needed for Plan 03; the pandera schema can hardcode/validate against store 1-10, item 1-50, date 2013-01-01..2017-12-31.

## Deviations from Plan

None - Task 1's automation and Task 2's human checkpoint were both already resolved before this continuation run. This run completed the remaining automation (re-running the fetch in a fresh worktree, inspecting the data, recording bounds) exactly as specified in the plan's resume instructions.

## Issues Encountered

None. The fetch completed via kagglehub's cache near-instantly (credentials and rule acceptance were already configured from the prior checkpoint resolution), and the downloaded file size (17,333,449 bytes) matched Kaggle's listed size exactly.

## User Setup Required

None further - the one-time Kaggle token setup and competition rule acceptance were already completed by the user during the Task 2 checkpoint. Future clones only need to follow README `## Setup` steps 2-4.

## Next Phase Readiness
- Plan 03 (clean and validate) can proceed immediately with a finalized pandera schema using the exact bounds recorded above: store 1-10, item 1-50, date 2013-01-01..2017-12-31, 913,000 rows, with `date` requiring explicit `pd.to_datetime` conversion since it arrives as a string column.
- No blockers.

---
*Phase: 01-scaffold-data-ingestion-feature-engineering*
*Completed: 2026-07-16*
