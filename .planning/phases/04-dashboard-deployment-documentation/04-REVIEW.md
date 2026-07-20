---
phase: 04-dashboard-deployment-documentation
reviewed: 2026-07-20T23:33:33Z
depth: standard
files_reviewed: 6
files_reviewed_list:
  - app.py
  - tests/test_app.py
  - requirements.txt
  - pyproject.toml
  - .streamlit/config.toml
  - README.md
findings:
  critical: 1
  warning: 2
  info: 2
  total: 5
status: issues_found
---

# Phase 04: Code Review Report

**Reviewed:** 2026-07-20T23:33:33Z
**Depth:** standard
**Files Reviewed:** 6
**Status:** issues_found

## Summary

Reviewed the standalone Streamlit dashboard (`app.py`), its test suite, the two dependency manifests (`requirements.txt`, `pyproject.toml`), the theme config, and `README.md`. The pure-helper functions (`filter_series`, `build_chart`, `compute_fingerprint`) are small, deterministic, and well-tested in isolation, and the dashboard's isolation strategy (never importing the `forecasting` package, reading only committed artifacts) is followed correctly throughout `app.py`.

However, `tests/test_app.py` does not actually pass in CI as configured. I reproduced this directly: running the exact command in `.github/workflows/ci.yml` (`pytest --cov=forecasting`) fails to collect `tests/test_app.py` with `ModuleNotFoundError: No module named 'app'`, because `app.py` lives at the repo root and `pyproject.toml`'s `pythonpath = ["src"]` never puts the repo root on `sys.path`. Running via `python -m pytest` masks this (Python auto-adds cwd to `sys.path` for `-m` invocations), which is presumably how this was validated locally — but that isn't what CI runs. This is a build-breaking regression and is filed as Critical.

Two Warnings and two Info items round out the review: an inconsistent artifact-existence guard that can crash the app with a raw stack trace instead of the friendly error message the code otherwise provides, missing README instructions for running the dashboard locally (the project's stated core deliverable), and a couple of code-quality/robustness nits around uncached, duplicated I/O and unchecked dict-key access.

## Critical Issues

### CR-01: `tests/test_app.py` fails to collect under the CI's actual test command

**File:** `tests/test_app.py:14` (root cause: `pyproject.toml:49`, exposed by `.github/workflows/ci.yml:26`)
**Issue:** `tests/test_app.py` does `from app import build_chart, compute_fingerprint, filter_series`, relying on the repo root being on `sys.path`. `pyproject.toml`'s `[tool.pytest.ini_options]` only sets `pythonpath = ["src"]`, and there is no root-level `conftest.py` to add the repo root. CI invokes `pytest --cov=forecasting` (not `python -m pytest`), so cwd is never auto-added to `sys.path`.

Verified by reproduction — running CI's exact command from the repo root:
```
$ pytest --cov=forecasting -q
ERROR collecting tests/test_app.py
ModuleNotFoundError: No module named 'app'
Interrupted: 1 error during collection
```
This means the CI workflow in its current state will fail on this branch, breaking the "CI badge" the README advertises and blocking any PR/merge gate that depends on `pytest` succeeding. `python -m pytest tests/test_app.py` passes locally only because `-m` invocations implicitly prepend cwd to `sys.path` — a false-positive local signal that doesn't match what CI actually runs.

**Fix:** Add the repo root to the pytest path resolution, e.g.:
```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src", "."]
```
I confirmed this fix resolves the failure — re-running `pytest --cov=forecasting -q` with `pythonpath = ["src", "."]` collects and passes all 4 tests in `tests/test_app.py`. (Alternatively: add a root `conftest.py` that inserts the repo root into `sys.path`, or move `app.py` into an importable package location — but the `pythonpath` change is the smallest fix consistent with the existing pattern.)

## Warnings

### WR-01: Figure images rendered without an existence guard, unlike predictions/metrics

**File:** `app.py:119-125, 152-155`
**Issue:** `main()` checks `PREDICTIONS_PATH.exists()` and `METRICS_PATH.exists()` up front and shows a friendly `st.error(...)` + `st.stop()` if either is missing (lines 119-125). But `ERROR_BY_SEGMENT_PATH` and `FEATURE_IMPORTANCE_PATH` are never checked before being passed straight into `st.image(...)` at lines 153 and 155. If either PNG is missing (e.g. a partial `forecast run`, a report regeneration that changes filenames, or a deploy that only committed some artifacts), the app raises an unhandled exception at render time instead of the clean, documented error message the rest of `main()` clearly intends to provide for exactly this class of failure.
**Fix:** Extend the existence check to cover all four artifact paths, or guard each `st.image` call individually:
```python
required = [PREDICTIONS_PATH, METRICS_PATH, ERROR_BY_SEGMENT_PATH, FEATURE_IMPORTANCE_PATH]
if not all(p.exists() for p in required):
    st.error("Dashboard data not found. ...")
    st.stop()
```

### WR-02: README has no instructions for running the dashboard locally

**File:** `README.md:43-61`
**Issue:** The project's stated Core Value is a live, clickable dashboard demo. The "Setup" section documents venv creation, Kaggle credentials, and `forecast run`, but never documents `streamlit run app.py` (or that `requirements.txt` is the slim manifest for that path). A reader who wants to run the dashboard locally — e.g. if the Streamlit Community Cloud demo link is asleep/down, or a reviewer wants to inspect it directly — has no documented path to do so, despite `app.py` and `requirements.txt` existing specifically for this purpose (per `app.py`'s own module docstring).
**Fix:** Add a "Run the dashboard locally" step to Setup/Reproduce, e.g.:
```
5. Run the dashboard locally (uses the slim `requirements.txt`, no ML deps required):
   pip install -r requirements.txt
   streamlit run app.py
```

## Info

### IN-01: `compute_fingerprint` is uncached and re-reads data already loaded by `load_predictions`

**File:** `app.py:99-109, 158`
**Issue:** `load_predictions()` is `@st.cache_data`-decorated and already loads the full predictions DataFrame into `predictions` (line 127). `compute_fingerprint` (called at line 158) independently re-reads the same file from disk (`predictions_path.read_bytes()` and a second `pd.read_parquet(predictions_path)` just to get `len(...)`), and is not itself cached — so on every Streamlit rerun triggered by a widget interaction (store/item selectbox change), the file is re-read from disk, re-hashed, and a `git rev-parse` subprocess is spawned again, unlike the two sibling loaders which cache correctly.
**Fix:** Reuse the already-loaded `predictions` DataFrame for the row count (`len(predictions)`) instead of re-reading the file, and/or wrap `compute_fingerprint` in `st.cache_data` since its output is a pure function of file contents + metrics that don't change within a session.

### IN-02: Metrics/predictions schema accessed without validation

**File:** `app.py:77, 131`
**Issue:** `render_metric_cards` (`metrics["models"]["xgboost"]`, `xgb['rmse']`, etc.) and `main()` (`metrics["headline_improvement_pct"]`) index directly into the parsed JSON with no schema check. The upstream artifact-existence guard (lines 119-125) only confirms the files exist, not that they contain the expected keys. A schema drift between the pipeline's `report.run` output and the dashboard's expectations (e.g. a future rename of `headline_improvement_pct`) would surface as a raw `KeyError` stack trace to the end user rather than the friendly message the app otherwise strives for.
**Fix:** Not urgent given metrics.json is a same-repo committed artifact produced by a coupled pipeline stage, but consider a light schema check (or a `try/except KeyError` around the `st.error(...)` early-exit block) so a future contract drift fails as gracefully as a missing file does today.

---

_Reviewed: 2026-07-20T23:33:33Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
