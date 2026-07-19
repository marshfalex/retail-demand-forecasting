---
phase: 03-evaluation-report-testing-ci
plan: 05
subsystem: ci
tags: [github-actions, ci, ruff, pytest]

# Dependency graph
requires:
  - phase: 03-evaluation-report-testing-ci (plan 03)
    provides: evaluation report pipeline + pytest suite the CI workflow runs
  - phase: 03-evaluation-report-testing-ci (plan 04)
    provides: synthetic-fixture test coverage so CI needs no Kaggle credentials
provides:
  - ci-workflow
  - readme-ci-badge
affects: [04-dashboard, readme-rewrite]

# Tech tracking
tech-stack:
  added: [github-actions]
  patterns: ["least-privilege CI: top-level permissions contents: read", "CI lint invocations mirror pre-commit exactly (ruff check / ruff format --check)"]

key-files:
  created:
    - .github/workflows/ci.yml
  modified:
    - README.md

key-decisions:
  - "No Kaggle secrets or data-fetch steps in CI — suite runs on synthetic fixtures only (REPO-02)"
  - "No forecast run smoke step — unit suite already covers pipeline functions; keep CI fast and always-green (RESEARCH Open Question 3)"
  - "Badge slug marshfalex/retail-demand-forecasting used since no remote was configured at authoring time; verified correct at push time"

patterns-established:
  - "CI workflow: checkout@v6 + setup-python@v6 (3.12, pip cache) + pip install -e \".[dev]\" + ruff check/format + pytest --cov"

requirements-completed: [REPO-03]

# Metrics
duration: ~5min (tasks 1-2; checkpoint approval async)
completed: 2026-07-18
---

# Phase 3 Plan 05: CI Workflow & README Badge Summary

**GitHub Actions CI running ruff check, ruff format --check, and pytest --cov on every push/PR with least-privilege permissions, plus a native workflow-status badge in README — verified green on GitHub by the user**

## Performance

- **Duration:** ~5 min of execution (Tasks 1-2); Task 3 human-verify approved asynchronously
- **Completed:** 2026-07-18
- **Tasks:** 3/3 (2 auto + 1 human-verify checkpoint)
- **Files modified:** 2

## Accomplishments

- `.github/workflows/ci.yml`: one `lint-and-test` job on ubuntu-latest, triggered on push and pull_request, with top-level `permissions: contents: read` (T-03-PERM mitigation), pinned `actions/checkout@v6` and `actions/setup-python@v6` (Python "3.12", pip cache), `pip install -e ".[dev]"` (Pitfall 3 guard), then `ruff check .`, `ruff format --check .`, `pytest --cov=forecasting`
- No `KAGGLE_*` secret/env or data-download step anywhere in the workflow — CI runs on synthetic fixtures only (T-03-SEC mitigation, REPO-02)
- README.md now shows the native GitHub Actions badge `![CI](https://github.com/marshfalex/retail-demand-forecasting/actions/workflows/ci.yml/badge.svg)` between the intro line and `## Setup`; no other README section touched (full rewrite is Phase 4)

## Task Commits

Each task was committed atomically:

1. **Task 1: Create the CI workflow** - `d4694b2` (feat)
2. **Task 2: Add the CI badge to README** - `27dded7` (docs)
3. **Task 3: Human-verify checkpoint** - approved by user: CI workflow ran green on GitHub (ruff check, ruff format --check, pytest all passed) and the README badge renders "passing"

## Files Created/Modified

- `.github/workflows/ci.yml` - ruff + pytest CI on push/PR with pinned actions and least-privilege permissions
- `README.md` - CI workflow status badge added above `## Setup`

## Decisions Made

- Omitted the optional `forecast run` smoke step per the plan and RESEARCH Open Question 3 — the unit suite covers the pipeline functions; CI stays fast and always-green
- Used slug `marshfalex/retail-demand-forecasting` for the badge (no `origin` remote existed at authoring time); user pushed and confirmed the badge renders passing, so the slug is correct

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## User Setup Required

None beyond the checkpoint itself — the user created/pushed the GitHub remote as part of Task 3 verification.

## Next Phase Readiness

- Every future push/PR is gated by ruff + pytest against synthetic fixtures; Phase 4 (dashboard + README rewrite) inherits a green-badge baseline
- README rewrite in Phase 4 must preserve the badge line

## Self-Check: PASSED

- `.github/workflows/ci.yml` exists and the plan's embedded YAML structure assertion printed `ok` (pinned actions present, `.[dev]` install, ruff/pytest steps, `permissions.contents: read`, no KAGGLE references)
- `grep -q "actions/workflows/ci.yml/badge.svg" README.md` printed `ok`
- Commits `d4694b2` and `27dded7` verified present on master via `git log --oneline -5`
- Human-verify checkpoint approved by user: CI green on GitHub, badge shows passing

---
*Phase: 03-evaluation-report-testing-ci*
*Completed: 2026-07-18*
