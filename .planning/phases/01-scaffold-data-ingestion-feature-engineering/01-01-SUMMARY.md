---
phase: 01-scaffold-data-ingestion-feature-engineering
plan: 01
subsystem: infra
tags: [python, pyproject, ruff, pre-commit, pyyaml, config, dataclass, gitignore]

# Dependency graph
requires: []
provides:
  - Installable src/forecasting/ package (src-layout) with data/ and features/ subpackages
  - pyproject.toml with exact dependency pins mirrored from CLAUDE.md
  - requirements.txt for Streamlit Cloud compatibility
  - .gitignore excluding kaggle.json, .kaggle/, data/raw/, data/interim/ from the first commit
  - config.yaml single source of truth for paths, lag_days, rolling_windows, split cutoffs
  - src/forecasting/config.py frozen Config dataclass + load_config(path) -> Config
  - ruff lint/format config (line-length 100, py312, E/F/I/UP/B) in pyproject.toml
  - .pre-commit-config.yaml pinned to ruff-pre-commit v0.15.21 (ruff-check before ruff-format), hook installed
affects: [01-02, 01-03, 01-04, 01-05, phase-2-models, phase-3-evaluation, phase-4-dashboard]

# Tech tracking
tech-stack:
  added: [pandas==3.0.3, pyarrow>=13.0.0, "pandera[pandas]==0.32.1", pyyaml>=6.0, kagglehub>=0.3.1, kaggle==2.2.3, typer>=0.15, ruff==0.15.21, pre-commit==4.6.0, "pytest>=9.0,<10", pytest-cov]
  patterns: ["src-layout installable package", "config.yaml + typed frozen dataclass loader (single source of truth for cutoffs)", "ruff-check before ruff-format hook ordering"]

key-files:
  created: [pyproject.toml, requirements.txt, .gitignore, README.md, src/forecasting/__init__.py, src/forecasting/data/__init__.py, src/forecasting/features/__init__.py, data/processed/.gitkeep, config.yaml, src/forecasting/config.py, .pre-commit-config.yaml]
  modified: []

key-decisions:
  - "Ruff select set limited to E/F/I/UP/B per plan spec — no additional rule categories added"
  - "pre-commit installed via `pre-commit install` so .git/hooks/pre-commit is registered, not just configured (executor note)"
  - "Installed with `pip install -e \".[dev]\"` so ruff/pre-commit/pytest are available for this and later plans' verify steps (executor note)"

patterns-established:
  - "Config.yaml + frozen dataclass loader: load_config() is the only place cutoff date strings become date objects; grep for `2017-` in src/ must stay at zero matches"
  - "Stage packages (data/, features/) start as empty __init__.py — later plans add ingest.py, clean.py, schema.py, build_features.py, split.py without restructuring"

requirements-completed: [REPO-04]

# Metrics
duration: 6min
completed: 2026-07-15
---

# Phase 1 Plan 1: Scaffold, Config, and Lint Hygiene Summary

**src-layout `forecasting` package installed editable with pinned deps, a single `config.yaml` + frozen `Config` dataclass loader for split cutoffs, and ruff/pre-commit hooks passing clean on the scaffold.**

## Performance

- **Duration:** 6 min
- **Started:** 2026-07-15T17:09:00-05:00
- **Completed:** 2026-07-15T17:11:07-05:00
- **Tasks:** 3
- **Files modified:** 11 created

## Accomplishments
- Installable `src/forecasting/` package (data/, features/ subpackages) with dependency pins copied exactly from CLAUDE.md — `pip install -e ".[dev]"` succeeds and all three subpackages import cleanly
- `config.yaml` + `src/forecasting/config.py` establish the single source of truth for the D-01/D-02/D-03 split cutoffs (train_end 2017-06-30, validation Jul-Sep, holdout Oct-Dec) — zero date literals elsewhere in `src/`
- ruff (line-length 100, py312, E/F/I/UP/B) and pre-commit (ruff-check before ruff-format, pinned v0.15.21) both pass clean, with the git hook actually registered

## Task Commits

Each task was committed atomically:

1. **Task 1: Scaffold installable package, pins, and gitignore** - `d8d123a` (feat)
2. **Task 2: config.yaml + typed Config loader (D-04)** - `b39901a` (feat)
3. **Task 3: ruff config + pre-commit hooks (REPO-04)** - `4f1442d` (feat)

_Note: this is a worktree-isolated plan — STATE.md/ROADMAP.md metadata commit is owned by the orchestrator after merge, not created here._

## Files Created/Modified
- `pyproject.toml` - Package metadata, exact dependency pins, `[tool.ruff]`, `[tool.pytest.ini_options]`
- `requirements.txt` - Runtime pins mirrored for Streamlit Cloud
- `.gitignore` - Excludes `kaggle.json`, `.kaggle/`, `data/raw/`, `data/interim/`; `data/processed/` stays tracked
- `README.md` - H1 title, one-line description, empty `## Setup`/`## Reproduce`/`## Methodology` sections
- `src/forecasting/__init__.py`, `src/forecasting/data/__init__.py`, `src/forecasting/features/__init__.py` - Package/subpackage markers
- `data/processed/.gitkeep` - Keeps the tracked processed output dir present
- `config.yaml` - paths, lag_days `[1,7,14,28,365]`, rolling_windows `[7,28]`, split cutoffs (quoted verbatim)
- `src/forecasting/config.py` - Frozen `Config` dataclass + `load_config(path="config.yaml") -> Config`
- `.pre-commit-config.yaml` - `astral-sh/ruff-pre-commit` at `v0.15.21`, `ruff-check` then `ruff-format`

## Decisions Made
- Followed the executor note: installed with `pip install -e ".[dev]"` (not plain `pip install -e .`) so ruff/pre-commit/pytest are present for this and subsequent plans' verify steps.
- Followed the executor note: ran `pre-commit install` after writing `.pre-commit-config.yaml` so the git hook is registered in `.git/hooks/pre-commit`, not merely declared in config.
- Did not add `models/` or `evaluation/` package directories — plan explicitly scoped those to later phases.

## Deviations from Plan

None - plan executed exactly as written (the two executor-note items were pre-accepted plan gaps, not deviations).

## Issues Encountered

None. All acceptance criteria verified directly:
- `pip install -e .` / `import forecasting` — passes
- `pyproject.toml` contains `pandas==3.0.3` and `requires-python = ">=3.12,<3.13"` — confirmed
- `git check-ignore data/raw/train.csv` and `git check-ignore kaggle.json` both print the path — confirmed
- `git check-ignore data/processed/.gitkeep` prints nothing (exit 1) — confirmed
- `README.md` contains `## Setup` and `## Methodology` — confirmed
- `load_config()` returns `train_end == date(2017, 6, 30)`, `lag_days == [1,7,14,28,365]`, `rolling_windows == [7,28]`, `holdout_end == date(2017, 12, 31)` — confirmed
- `grep 2017-` across `src/` returns zero matches — confirmed
- `ruff check .` and `ruff format --check .` both exit 0 — confirmed
- `.pre-commit-config.yaml` pins `astral-sh/ruff-pre-commit` at `rev: v0.15.21` with `ruff-check` before `ruff-format` — confirmed
- `pre-commit run --all-files` passes both hooks — confirmed

## User Setup Required

None - no external service configuration required. (Kaggle credential setup is scoped to a later plan's data-ingestion task.)

## Next Phase Readiness

- `src/forecasting/` package, `config.py`/`config.yaml`, and ruff/pre-commit hygiene are in place for Plan 02 (data ingestion) and Plan 03+ (feature engineering) to build directly on without restructuring.
- No blockers. `data/raw/` and `data/interim/` directories exist locally but are empty and gitignored — the next plan's ingest step will populate `data/raw/train.csv`.
- Data/date-range verification (Pitfall 5 in RESEARCH.md — confirm store/item bounds and true dataset date range) is deferred to the ingestion plan's first real load, as intended.

---
*Phase: 01-scaffold-data-ingestion-feature-engineering*
*Completed: 2026-07-15*

## Self-Check: PASSED

All 11 created files verified present on disk; all 3 task commits (`d8d123a`, `b39901a`, `4f1442d`) plus the plan-completion commit (`e354c2e`) verified present in git log.
