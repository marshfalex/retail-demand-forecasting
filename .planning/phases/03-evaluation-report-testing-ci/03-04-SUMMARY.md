---
phase: 03-evaluation-report-testing-ci
plan: 04
subsystem: cli-and-report-assembly
tags: [typer, cli, markdown-report, render]
requires: [03-01, 03-03]
provides: [unified-cli, evaluation-report-markdown]
key-files:
  created:
    - src/forecasting/evaluation/render.py
    - src/forecasting/cli.py
    - src/forecasting/__main__.py
    - tests/test_render.py
    - tests/test_cli.py
  modified:
    - pyproject.toml
duration: resumed session
completed: 2026-07-18
---

# Phase 03 Plan 04: CLI + Report Assembly Summary

Wired the pipeline together with a single top-level Typer app (`forecast` /
`python -m forecasting`) exposing flat `ingest`/`features`/`train`/`report`/`run`
subcommands, where `run` always recomputes every stage end-to-end with no
output-file caching (D-07). `render.py` assembles `reports/evaluation.md` from
`metrics.json` and the four Plan-03 figures using plain f-string templating
(no Jinja2), embedding the locked headline sentence with the auto-filled
improvement percentage, a per-model metric table, an explicit MAPE-floor
disclosure caption, and relative image embeds so GitHub renders the figures.
Both render.py and cli.py are covered by fully offline tests (no Kaggle, no
network, no full-pipeline execution).

## Tasks

| Task | Description | Commit |
|------|-------------|--------|
| Task 1 | render.py — assemble reports/evaluation.md | 5831c1e |
| Task 2 | cli.py + __main__.py + [project.scripts] | 8799940 |
| Task 3 | test_render.py + test_cli.py | 7b827fe |

## Deviations from Plan

### Session resumption

This plan was executed across two sessions after an interruption during
Task 3. Tasks 1 and 2 were already committed (5831c1e, 8799940) when this
session began. `tests/test_render.py` was found untracked in the worktree,
left over from the interrupted session's partial work on Task 3.

**1. [Rule 1 - Bug] Fixed `build_markdown` call with `None` path arguments in the recovered test_render.py**
- **Found during:** Task 3 verification (`pytest tests/test_render.py`)
- **Issue:** The recovered `test_build_markdown_contains_headline_sentence_with_filled_pct` test called
  `build_markdown(metrics, figures_dir=None, reports_dir=None)`, but `render.build_markdown` unconditionally
  calls `os.path.relpath(figures_dir, reports_dir)` to compute the relative image-embed path, which raised
  `TypeError: expected str, bytes or os.PathLike object, not NoneType`.
- **Fix:** Changed the test to pass real `Path("reports/figures")` / `Path("reports")` arguments, matching the
  other three `build_markdown` tests in the same file.
- **Files modified:** tests/test_render.py
- **Commit:** 7b827fe

**2. [Rule 3 - Blocking] Ran `ruff format` to fix line-length violations introduced by the Rule 1 fix**
- **Found during:** Task 3 verification (`ruff check tests/test_render.py`)
- **Issue:** The corrected `build_markdown(...)` call lines exceeded the 100-character line-length limit
  (E501) in four places (one per `build_markdown`-calling test).
- **Fix:** Ran `ruff format tests/test_render.py`, which wrapped the long calls across multiple lines;
  re-ran `ruff check` and `ruff format --check` to confirm both pass.
- **Files modified:** tests/test_render.py
- **Commit:** 7b827fe

`tests/test_cli.py` was created fresh this session per the plan spec: a
structural check that `cli.app.registered_commands` equals exactly
`{"ingest", "features", "train", "report", "run"}`, plus a source-level smoke
check (via `inspect.getsource`) that `run()`'s body references every stage
call (`ingest.fetch`, `clean.run`, `build_features.run`,
`train.train_and_evaluate`, `report.run`, `render.run`) without actually
invoking the pipeline.

## Self-Check

- `pytest tests/test_render.py tests/test_cli.py -q` → **7 passed**
- `pytest -q` (full suite) → **51 passed, 2 warnings** (warnings are pre-existing
  `RandomizedSearchCV` param-space-size warnings in `test_xgboost_model.py`,
  unrelated to this plan)
- `ruff check tests/test_render.py tests/test_cli.py` → **All checks passed**
- `ruff format --check tests/test_render.py tests/test_cli.py` → **2 files already formatted**
- `python -m forecasting --help` → lists exactly the five flat commands
  (`ingest`, `features`, `train`, `report`, `run`), no nested groups
- `git diff --diff-filter=D --name-only HEAD~1 HEAD` after the Task 3 commit → **no output** (no unexpected deletions)

## Self-Check: PASSED
