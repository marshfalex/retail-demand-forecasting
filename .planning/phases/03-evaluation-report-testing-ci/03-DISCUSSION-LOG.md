# Phase 3: Evaluation Report, Testing & CI - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-07-18
**Phase:** 03-evaluation-report-testing-ci
**Areas discussed:** Report format & delivery, Pipeline CLI design

---

## Report format & delivery

### Q1: What form should the evaluation report take?

| Option | Description | Selected |
|--------|-------------|----------|
| Markdown + PNG plots (Recommended) | `reports/evaluation.md` with embedded PNGs; renders on GitHub with zero setup; README can deep-link | ✓ |
| Self-contained HTML | Prettier but GitHub won't render inline; weaker repo-browsing story | |
| Terminal summary + loose PNGs | Lightest to build; no single report artifact to link | |

**User's choice:** Markdown + PNG plots

### Q2: Committed to git or regenerated/gitignored?

| Option | Description | Selected |
|--------|-------------|----------|
| Commit report to git (Recommended) | Recruiter sees report and plots on GitHub without running anything; PNGs small; diffs show metric changes | ✓ |
| Gitignore, regenerate on demand | Cleaner hygiene but report invisible on GitHub; needs Kaggle data to regenerate | |
| Commit only markdown, ignore PNGs | Broken images on GitHub; rarely a good middle ground | |

**User's choice:** Commit report to git

### Q3: How should the report's narrative text work?

| Option | Description | Selected |
|--------|-------------|----------|
| Template with auto-filled numbers (Recommended) | Fixed narrative skeleton: locked headline sentence, metric tables, one-line plot captions; fully reproducible | ✓ |
| Generated core + hand-written analysis section | Preserved hand-authored Findings section; richer storytelling, more machinery + one manual step | |
| Fully mechanical, no narrative | Just tables and plots; misses stating the headline result | |

**User's choice:** Template with auto-filled numbers

### Q4: Predictions artifact layout for dashboard consumption?

| Option | Description | Selected |
|--------|-------------|----------|
| One wide file, all models (Recommended) | `predictions.parquet`: store, item, date, actual, pred_baseline_lag7, pred_baseline_lag364, pred_xgboost; one cached dashboard load | ✓ |
| One long/tidy file | store, item, date, model, actual, predicted; ~3× rows, repeats actuals | |
| Separate file per model | Dashboard must join to draw comparison charts | |

**User's choice:** One wide file, all models

---

## Pipeline CLI design

### Q1: How should the CLI be shaped?

| Option | Description | Selected |
|--------|-------------|----------|
| Subcommands + a `run` command (Recommended) | One typer app: `run` end-to-end (REPO-01) plus `ingest`/`features`/`train`/`report` individually runnable | ✓ |
| Single all-in-one command only | Simplest surface; report tweak forces full retrain | |
| Keep per-module entry points | Least refactoring; scrappier UX | |

**User's choice:** Subcommands + a `run` command

### Q2: Should `run` include the Kaggle data fetch?

| Option | Description | Selected |
|--------|-------------|----------|
| Fetch if missing, clear error if no auth (Recommended) | Skip if raw exists; attempt download if missing; fail fast with friendly pointer to documented one-time setup | ✓ |
| Assume data exists, separate fetch command | `run` errors if data/raw empty; two commands total | |
| Always re-download | Wasteful; breaks offline runs | |

**User's choice:** Fetch if missing, clear error if no auth

### Q3: Recompute every stage each time, or skip stages with existing outputs?

| Option | Description | Selected |
|--------|-------------|----------|
| Always recompute after ingest (Recommended) | Fresh clean → features → train → report every run; deterministic; subcommands cover fast iteration | ✓ |
| Skip stages with existing outputs, --force flag | Make-style caching; staleness bugs easy | |
| Cache only feature building | Middle ground; still staleness risk | |

**User's choice:** Always recompute after ingest

### Q4: How should the command be invoked?

| Option | Description | Selected |
|--------|-------------|----------|
| Both: `forecast run` + python -m (Recommended) | Console-script entry point plus `__main__.py`; short name for README, `-m` form always works | ✓ |
| `python -m forecasting run` only | Venv-proof but longer README string | |
| `forecast run` console script only | Breaks if package not pip-installed | |

**User's choice:** Both: `forecast run` + python -m

---

## Claude's Discretion

- **Report content choices** (area offered but not selected for discussion): error segments, worst-N series count, feature-importance type, residual plot styles
- **CI workflow scope** (area offered but not selected for discussion): exact workflow steps beyond ruff + pytest, coverage badge, trigger events
- `metrics.json` schema, report file naming, migration of `holdout_predictions.parquet` into the wide `predictions.parquet` contract
- Floor-guarded MAPE implementation details

## Deferred Ideas

None — discussion stayed within phase scope.
