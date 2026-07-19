---
phase: 03-evaluation-report-testing-ci
reviewed: 2026-07-18T00:00:00Z
depth: standard
files_reviewed: 17
files_reviewed_list:
  - .github/workflows/ci.yml
  - .gitignore
  - README.md
  - config.yaml
  - pyproject.toml
  - src/forecasting/__main__.py
  - src/forecasting/cli.py
  - src/forecasting/config.py
  - src/forecasting/evaluation/metrics.py
  - src/forecasting/evaluation/render.py
  - src/forecasting/evaluation/report.py
  - src/forecasting/models/train.py
  - tests/test_cli.py
  - tests/test_metrics.py
  - tests/test_render.py
  - tests/test_report.py
  - tests/test_train.py
findings:
  critical: 0
  warning: 4
  info: 8
  total: 12
status: issues_found
---

# Phase 3: Code Review Report

**Reviewed:** 2026-07-18
**Depth:** standard
**Files Reviewed:** 17
**Status:** issues_found

## Summary

Reviewed the Phase 3 deliverables (unified CLI, evaluation metrics/report/render modules, holdout scoring changes, test suite, CI workflow) at standard depth, cross-referencing the called modules (`data/ingest.py`, `data/clean.py`, `models/xgboost_model.py`, `tests/conftest.py`). The shared conventions tool (`gsd-tools.cjs verify conventions --check`) was run against all changed files and returned zero findings (`skipped: false`, empty findings array) — expected, since its rule packs cover JS/TS-family files only and skip gracefully on a Python codebase; no CONVENTION-tier findings result.

Core evaluation logic is sound: WAPE/MAE/RMSE/floor-guarded MAPE are correctly implemented and tested against hand-computed values; the D-05 gate fails closed on NaN (`NaN < x` is `False`); the D-04 headline denominator is pinned to lag_7 and locked by a test that distinguishes it from lag_364; `score_holdout`'s inner-merge row-count check enforces MODL-03; native XGBoost JSON serialization is used throughout (no pickle); CI pins match CLAUDE.md (Python 3.12, checkout@v6, setup-python@v6, `pip install -e ".[dev]"`). No security issues found — no secrets, no shell interpolation (`subprocess.run` uses list args), no eval/unsafe deserialization.

The defects found are robustness and consistency gaps: the CLI's error handling only covers `RuntimeError` while the stage functions it wraps raise `FileNotFoundError`/XGBoost errors for the most likely user mistakes (running stages out of order, running from the wrong directory), which produces the raw tracebacks the project's own convention explicitly forbids; and the old per-module Typer apps were retained alongside the new unified CLI, contrary to the pattern map's retirement directive, creating divergent duplicate command surfaces.

## Warnings

### WR-01: CLI commands catch only `RuntimeError`; out-of-order stage runs surface raw tracebacks

**File:** `src/forecasting/cli.py:47-52, 62-64, 72-77` (and `src/forecasting/evaluation/report.py:177,192`, `src/forecasting/evaluation/render.py:120-122`, `src/forecasting/data/clean.py:30`)
**Issue:** Every command wraps its stage call in `except RuntimeError`, but the most likely failures raise other exception types, so the user sees a raw traceback — violating the project's own curated-error convention (documented in `ingest.fetch`'s docstring and the Phase 3 pattern map: "never let a raw traceback surface to the CLI user"):
- `forecast report` before `forecast train`: `report.run` does `pd.read_parquet(cfg.processed_dir / "predictions.parquet")` → `FileNotFoundError`; `load_xgboost` on a missing `models/xgboost_model.json` → `XGBoostError`; `render.run`'s `metrics_path.open()` → `FileNotFoundError`.
- `forecast features` before `forecast ingest`: `clean.run` does `pd.read_csv(cfg.raw_path)` → `FileNotFoundError`.

**Fix:** Either broaden the CLI catch (e.g., `except (RuntimeError, FileNotFoundError) as exc:`) or, better, add friendly precondition checks in the stage `run()` functions so they raise `RuntimeError` with a next-step message, matching the existing convention:
```python
# report.py run()
predictions_path = cfg.processed_dir / "predictions.parquet"
if not predictions_path.exists():
    raise RuntimeError(
        f"{predictions_path} not found -- run `forecast train` first to produce holdout predictions."
    )
```

### WR-02: `load_config()` is outside every `try` block and resolves `config.yaml` (and all artifact paths) against the current working directory

**File:** `src/forecasting/config.py:41-43`; `src/forecasting/cli.py:34, 46, 59, 71, 89`
**Issue:** `forecast` is an installed console script (`[project.scripts]`), so it can be invoked from any directory. `load_config(path="config.yaml")` reads a cwd-relative path with no existence check, and it is called before each command's `try` block — running `forecast run` outside the repo root produces an unhandled `FileNotFoundError` traceback. Worse, if a `config.yaml` happens to exist in another cwd, all relative paths (`data/`, `models/`, `reports/`) silently resolve there and artifacts are written to the wrong tree.
**Fix:** Fail fast with a friendly message and move the call inside the guarded region (or anchor paths to the config file's parent):
```python
def load_config(path: str = "config.yaml") -> Config:
    config_path = Path(path)
    if not config_path.exists():
        raise RuntimeError(
            f"{config_path.resolve()} not found -- run `forecast` from the repository root."
        )
    raw = yaml.safe_load(config_path.read_text())
    ...
```
and in each CLI command, include `load_config()` inside the `try:` so the `RuntimeError` path handles it.

### WR-03: Superseded per-module Typer apps retained alongside the unified CLI, with divergent behavior

**File:** `src/forecasting/models/train.py:32, 238-268`; `src/forecasting/data/ingest.py:38, 109-124`
**Issue:** REPO-01 introduced `cli.py` as the single flat app, and the phase pattern map (03-PATTERNS.md, cli.py section) explicitly states the existing `train.py`/`ingest.py` `app` objects "should be retired in favor of `cli.py`'s single app." Both were retained. This leaves two divergent CLI paths for the same stages: `python -m forecasting.models.train train` prints gate WAPEs and the headline sentence, while the documented `forecast train` prints only "Training complete." The duplicated command bodies (identical `try/except RuntimeError` wrappers, duplicated headline echo) will drift as behavior changes land in only one copy.
**Fix:** Delete `app = typer.Typer()`, the `@app.command() train()` function, and the `if __name__ == "__main__": app()` footer from `train.py` (moving the detailed echo output into `cli.py`'s `train_cmd` if it should be preserved); likewise remove the `app`/`ingest` command/footer from `ingest.py`, keeping only `fetch()`.

### WR-04: Unguarded NaN/zero propagation into `metrics.json` and the headline percentage

**File:** `src/forecasting/models/train.py:134-140`; `src/forecasting/evaluation/report.py:64-66, 84-85`
**Issue:** `wape()` deliberately returns `NaN` when actuals sum to zero, but the consumers added this phase do not guard it: `compute_headline_improvement` divides by `baseline_lag7_wape` with no zero/NaN check (returns `NaN` or raises `ZeroDivisionError` on degenerate input), and `compute_holdout_metrics` → `write_metrics` passes any NaN straight into `json.dump`, which with the default `allow_nan=True` emits a bare `NaN` literal — not valid strict JSON. `render.py` would then format the headline as "improves ... by nan%" with no error. The pipeline would silently publish a nonsensical report instead of failing loudly.
**Fix:** Guard at the headline computation and serialize strictly:
```python
def compute_headline_improvement(baseline_lag7_wape: float, xgboost_wape: float) -> float:
    if not math.isfinite(baseline_lag7_wape) or baseline_lag7_wape == 0:
        raise RuntimeError(
            f"Cannot compute headline improvement: lag_7 holdout WAPE is {baseline_lag7_wape!r}."
        )
    return (baseline_lag7_wape - xgboost_wape) / baseline_lag7_wape * 100
```
and in `write_metrics`, use `json.dump(metrics, f, indent=2, allow_nan=False)` so a NaN metric fails the run instead of corrupting the artifact.

## Info

### IN-01: `test_run_is_callable_and_chains_every_stage` asserts source text, not behavior

**File:** `tests/test_cli.py:21-33`
**Issue:** The test uses `inspect.getsource(run)` and substring assertions (`"ingest.fetch" in source`). It cannot detect wrong call ordering, calls placed outside the `try`, or a stage accidentally commented into a string/docstring, and it breaks on harmless refactors (e.g., `from forecasting.data.ingest import fetch`).
**Fix:** Monkeypatch the six stage functions with recording stubs and call `run()` directly, asserting call order — same offline/no-network constraint, but behavior-based.

### IN-02: README still documents the superseded ingest entrypoint; Reproduce/Methodology sections are empty

**File:** `README.md:21, 27-29`
**Issue:** Setup step 4 says `python -m forecasting.data.ingest` — the pre-REPO-01 per-module entrypoint — instead of the unified `forecast ingest` / `python -m forecasting ingest`. `## Reproduce` and `## Methodology` are empty headings. The pattern map scopes the full README rewrite to Phase 4, so this is advisory, but the stale command actively points users at the CLI surface WR-03 recommends deleting.
**Fix:** Update step 4 to `forecast ingest` now (one-line change); fill the empty sections in Phase 4 as planned.

### IN-03: `.gitignore` missing coverage artifacts

**File:** `.gitignore:14-21`
**Issue:** CI and the dev workflow run `pytest --cov=forecasting` (pytest-cov is a dev dependency), which writes a `.coverage` file (and `htmlcov/` for HTML reports) into the repo root locally; neither is ignored, so they are one `git add -A` away from being committed.
**Fix:** Add `.coverage`, `htmlcov/`, and `coverage.xml` to the Python section.

### IN-04: `pytest-cov` is the only unpinned dev dependency

**File:** `pyproject.toml:32`
**Issue:** Every other dependency is pinned exactly or bounded (`ruff==0.15.21`, `pre-commit==4.6.0`, `pytest>=9.0,<10`), per the project's reproducibility discipline; `pytest-cov` has no constraint, so a future major release with breaking pytest-plugin changes could silently break CI.
**Fix:** Bound it, e.g. `"pytest-cov>=6.0,<8"` (or pin exactly, matching the rest of the file's style).

### IN-05: Headline sentence duplicated verbatim in two modules and hardcodes config-driven facts

**File:** `src/forecasting/evaluation/render.py:22-25`; `src/forecasting/models/train.py:260-264`
**Issue:** The exact headline sentence exists both as `HEADLINE_TEMPLATE` in `render.py` and as an inline f-string in `train.py`'s `train()` echo — editing one and not the other makes the CLI and the published report disagree. The template also hardcodes "3-month holdout" while the holdout window comes from `config.yaml`, and a negative improvement renders as "improves ... by -X.X%", which reads as a claim of improvement while stating a regression.
**Fix:** Define the template once (e.g., in `render.py` or `metrics.py`) and import it in `train.py`; derive "3-month" from the config dates or drop it; optionally branch the wording on sign.

### IN-06: CI runs duplicate builds for PR branches

**File:** `.github/workflows/ci.yml:3-5`
**Issue:** Unfiltered `on: push` plus `pull_request` triggers two identical runs for every commit on a PR branch, doubling CI minutes and badge noise.
**Fix:** Filter pushes (`push: branches: [main]`) or add a `concurrency` group with `cancel-in-progress: true`.

### IN-07: `from pathlib import Path` repeated inside four test functions

**File:** `tests/test_render.py:34, 48, 60, 74`
**Issue:** The same stdlib import is duplicated function-locally in four tests instead of appearing once at module top, inconsistent with every other module/test file in the repo (top-level stdlib imports, `I`-sorted by ruff).
**Fix:** Move `from pathlib import Path` to the module's import block and delete the four local copies.

### IN-08: `mape_floor_guarded` does not validate `floor > 0`

**File:** `src/forecasting/evaluation/metrics.py:39-53`
**Issue:** The function exists to prevent division-by-near-zero, but a config typo (`mape_floor: 0`) reintroduces exactly that: `np.maximum(np.abs(y_true), 0)` is a no-op on zero actuals, producing `inf`/`nan` that flows into `metrics.json` (compounding WR-04). `cfg.mape_floor` is user-editable config, not a code constant.
**Fix:** `if floor <= 0: raise ValueError("floor must be > 0")` at the top of the function.

---

_Reviewed: 2026-07-18_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
