---
phase: 02-baseline-xgboost-models-with-walk-forward-validation
reviewed: 2026-07-18T06:46:50Z
depth: standard
files_reviewed: 16
files_reviewed_list:
  - .gitignore
  - config.yaml
  - pyproject.toml
  - requirements.txt
  - src/forecasting/config.py
  - src/forecasting/evaluation/__init__.py
  - src/forecasting/evaluation/metrics.py
  - src/forecasting/models/__init__.py
  - src/forecasting/models/baseline.py
  - src/forecasting/models/train.py
  - src/forecasting/models/xgboost_model.py
  - tests/conftest.py
  - tests/test_baseline.py
  - tests/test_metrics.py
  - tests/test_train.py
  - tests/test_xgboost_model.py
findings:
  critical: 0
  warning: 4
  info: 7
  convention: 2
  total: 13
status: issues_found
---

# Phase 2: Code Review Report

**Reviewed:** 2026-07-18T06:46:50Z
**Depth:** standard
**Files Reviewed:** 16
**Status:** issues_found

## Summary

Reviewed the Phase 2 baseline/XGBoost training stack: metrics helpers, seasonal-naive baseline, XGBoost training with walk-forward `TimeSeriesSplit` CV, the `train.py` orchestrator (D-05 gate, MODL-03 identical-row holdout scoring), config extensions, and five test files. Cross-referenced against the Phase 1 modules they import (`build_features.py`, `split.py`, `clean.py`) — all imported symbols (`GROUP_COLS`, `add_lag_features`, `train_val_holdout_split`, `clean.run`) exist with matching signatures.

No security issues found: `yaml.safe_load` is used, no secrets, no shell/eval, model persistence uses XGBoost native JSON (never pickle), and file paths come exclusively from `Config`. The leakage discipline is genuinely sound — `date`/`sales` are excluded from the feature matrix at both fit and predict sites, lag_364 (not lag_365) is used for the yearly baseline, and the holdout is only scored after the validation gate passes.

Four warnings remain: a runtime data-validation `assert` that disappears under `python -O`, hyperparameter search ranked by R² instead of the project's MAE/WAPE objective, a count-only MODL-03 guard that duplicate keys can defeat, and a rows-vs-days unit mismatch on the CV `gap` parameter. None is a shipping blocker for the current dataset and config values, but all four are latent correctness traps.

The deterministic convention check (`gsd-tools.cjs verify conventions --check`) ran against all changed files and returned zero findings (its JS/TS rule packs skip gracefully on this Python codebase, consistent with the note in 02-PATTERNS.md). The two CONVENTION items below were derived manually from the Phase 1 convention table in 02-PATTERNS.md.

## Narrative Findings (AI reviewer)

## Warnings

### WR-01: Runtime data validation uses `assert`, which is stripped under `python -O`

**File:** `src/forecasting/models/xgboost_model.py:55-58`
**Issue:** `make_cv` enforces the panel-density invariant — the foundation of the entire days-to-rows `test_size` conversion — with a bare `assert`. Assertions are compiled out when Python runs with `-O`/`-OO` or `PYTHONOPTIMIZE`, in which case a sparse panel silently produces a wrong `test_size` and misaligned CV folds instead of failing loudly. `tests/test_xgboost_model.py:99` (`pytest.raises(AssertionError)`) codifies this anti-pattern as the contract.
**Fix:**
```python
rows_per_date = train_pool_sorted.groupby("date").size()
if rows_per_date.nunique() != 1:
    raise ValueError(
        "panel density assumption violated: not every date has the same "
        "row count -- recompute test_size for a sparse panel"
    )
```
Update `test_make_cv_rejects_sparse_panel` to expect `ValueError`.

### WR-02: Hyperparameter search ranks candidates by R², not the project's MAE/WAPE objective

**File:** `src/forecasting/models/xgboost_model.py:93-100`
**Issue:** `RandomizedSearchCV` is constructed without a `scoring` argument, so candidate ranking across the walk-forward folds uses `XGBRegressor.score()` — R². The project's objective is WAPE (headline) with MAE for early stopping (`config.yaml` `model.eval_metric: "mae"`). The result is an internally inconsistent selection loop: each fold early-stops on MAE against the fixed eval set, but the winning parameter combination is chosen by R² on fold test windows. R² is variance-sensitive and can prefer a different candidate than MAE/WAPE would, quietly costing headline percentage points.
**Fix:**
```python
search = RandomizedSearchCV(
    model,
    param_distributions=cfg.model_param_distributions,
    n_iter=cfg.model_n_iter,
    scoring="neg_mean_absolute_error",
    cv=make_cv(train_pool_sorted, cfg),
    n_jobs=1,
    random_state=cfg.model_random_state,
)
```

### WR-03: MODL-03 identical-row guard checks only row counts; duplicate keys can defeat it

**File:** `src/forecasting/models/train.py:103-112` (same pattern at `train.py:166-173`)
**Issue:** The guard after the inner merge compares `len(merged)` against `len(holdout_features)` and `len(holdout_baseline)`. Counts are a necessary but not sufficient condition for identical key sets: if the features side contains a duplicated `(date, store, item)` key while the baseline side contains a key the features side lacks, the duplicate match inflates the merge back to the same length and the check passes — silently scoring one row twice and dropping another. Upstream `clean`/`schema` make duplicates unlikely today, but this guard exists precisely to enforce the invariant independently, and it doesn't.
**Fix:** Let pandas prove key uniqueness and 1:1 coverage at the merge itself:
```python
merged = holdout_features.merge(
    baseline_renamed, on=["date", "store", "item"], how="inner", validate="one_to_one"
)
```
Keep the length check for the coverage message; `validate="one_to_one"` closes the duplicate-key hole. Apply to both the holdout merge and the validation merge.

### WR-04: CV `gap` is passed in row units while the rest of the `cv` config is day-based

**File:** `src/forecasting/models/xgboost_model.py:59-60`; `config.yaml:20-23`
**Issue:** `make_cv` correctly converts `cfg.cv_test_window_days` (days) into rows by multiplying by the panel density, but passes `cfg.cv_gap` straight through to `TimeSeriesSplit(gap=...)`, which counts **rows**. Today `gap: 0` makes this invisible, but the config section is otherwise day-denominated (`test_window_days`), so the first person who sets `gap: 7` to add a one-week embargo will actually get a 7-row gap — a fraction of a single day in the 500-rows/day real panel. Classic latent unit bug.
**Fix:**
```python
test_size = cfg.cv_test_window_days * int(rows_per_date.iloc[0])
gap = cfg.cv_gap * int(rows_per_date.iloc[0])
return TimeSeriesSplit(n_splits=cfg.cv_n_splits, test_size=test_size, gap=gap)
```
And rename the config key to `gap_days` so the unit is explicit.

## Info

### IN-01: Validation block is reused for both early stopping and the D-05 gate score

**File:** `src/forecasting/models/train.py:179-187`; `src/forecasting/models/xgboost_model.py:101-107`
**Issue:** `train_xgboost` early-stops every candidate against the Jul-Sep validation block (`eval_set`), and `train_and_evaluate` then scores that same block for the D-05 pass/fail gate. The model's tree count was selected to minimize MAE on exactly the data the gate measures, so the gate is optimistically biased — it is not an independent sanity check. This is a documented design decision (RESEARCH Pitfall 3 forces `eval_set` as a fit-param) and the holdout remains untouched, so the headline number is unaffected; recording the residual risk here so it isn't mistaken for an unbiased gate later.
**Fix:** None required for v1. If the gate ever fails marginally, do not "fix" it by loosening the threshold — the gate is already tilted in XGBoost's favor.

### IN-02: `baseline.run` performs a full lag computation whose result is discarded, and the interim parquet is read twice

**File:** `src/forecasting/models/baseline.py:55-56`; `src/forecasting/models/train.py:154-158`
**Issue:** `baseline.run(cfg)` reads `cfg.interim_path` and calls `compute_baseline_lags(df)` purely as a "validates the baseline computes cleanly" smoke check, discarding the result; `train_and_evaluate` then re-reads the same parquet and recomputes the same lags via `predict_baseline`. The discarded call proves little (lag shift rarely fails) at the cost of a full-frame groupby-shift pass and a duplicate disk read on the ~900k-row real dataset.
**Fix:** Have `run` only write `baseline_params.json`, or restructure so `train_and_evaluate` passes its already-computed `baseline_df` in and `run` becomes the pure metadata writer.

### IN-03: NaN/zero edge cases are unhandled in the gate and headline math

**File:** `src/forecasting/models/train.py:76-77, 134-140`; `src/forecasting/evaluation/metrics.py:14-26`
**Issue:** Three related edges: (1) `wape` returns NaN if predictions contain NaN (NaN propagates through `np.sum`) — only the zero-denominator case is documented; (2) `min(nan, x)` in `run_validation_gate` is order-dependent in Python, and `xgb < nan` is `False`, so NaN inputs surface as a confusing "did not beat best naive (nan)" gate failure rather than pointing at bad predictions; (3) `compute_headline_improvement` raises `ZeroDivisionError` if `baseline_lag7_wape` is 0. None fires on the dense Kaggle panel, but the failure messages would misdirect debugging.
**Fix:** In `run_validation_gate`, fail fast with an explicit message if any WAPE is NaN (`math.isnan`) before comparing; optionally guard the headline denominator.

### IN-04: `numpy` is imported directly but not declared as a dependency

**File:** `src/forecasting/evaluation/metrics.py:10`; `pyproject.toml:10-20`; `requirements.txt`
**Issue:** `metrics.py` (and `tests/test_xgboost_model.py`) import `numpy` directly, but neither `pyproject.toml` nor `requirements.txt` declares it. It arrives transitively via pandas/scikit-learn today, but a directly-imported package should be a direct, pinned dependency — especially given CLAUDE.md's explicit NumPy 2.5.x/Python 3.12 compatibility constraints.
**Fix:** Add `numpy>=2.5,<3` (or the project's chosen pin) to both dependency files.

### IN-05: `logger.info` diagnostics are invisible — logging is never configured in the CLI

**File:** `src/forecasting/models/train.py:30, 41-48, 188-195, 216-225`
**Issue:** `train.py` logs the gate WAPEs, holdout metrics, and artifact-materialization steps at INFO level, but neither the `train()` command nor `__main__` calls `logging.basicConfig`. Python's default root level is WARNING, so every one of these messages is silently dropped in a normal CLI run — the "materializing via clean.run" progress messages, in particular, vanish during the slowest part of a fresh-clone run.
**Fix:** Add `logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")` at the top of the `train()` command (or in `if __name__ == "__main__":`).

### IN-06: Dead fixture `synthetic_sales_long_df` — docstring claims Phase 2 tests need it, but nothing uses it

**File:** `tests/conftest.py:46-63`
**Issue:** `synthetic_sales_long_df` was added with a docstring stating it is "needed by Phase 2's baseline/XGBoost/CV tests (Wave 2)", but no test references it (verified by grep across `tests/`): `test_baseline.py` builds its own `_dense_multi_year_df()` and `test_xgboost_model.py` builds `_dense_panel()`. It is dead code with an actively misleading docstring.
**Fix:** Delete the fixture, or migrate `test_baseline.py` to use it (see CN-02).

### IN-07: Broad `except Exception` re-wraps every training failure with a speculative diagnosis

**File:** `src/forecasting/models/xgboost_model.py:101-113`
**Issue:** The catch-all around `search.fit` re-raises everything — invalid hyperparameter values, dtype errors, an out-of-memory in a fold — as "Verify the training pool forms a dense (store, item, date) panel...". The chained `from exc` preserves the real traceback, but the curated message asserts one specific cause for any failure, which will misdirect an operator whose actual problem is, e.g., a bad `param_distributions` entry in `config.yaml`.
**Fix:** Narrow the catch to `ValueError` (the documented Pitfall-3 failure mode) or make the message conditional/neutral: "XGBoost walk-forward training failed (see chained exception). Common causes: sparse panel, mismatched X_val columns, invalid param_distributions."

## Conventions

### CN-01: `test_metrics.py` omits `from __future__ import annotations`

**File:** `tests/test_metrics.py:1-8`
**Deviation:** Every other new Phase 2 file (`metrics.py`, `baseline.py`, `xgboost_model.py`, `train.py`, `conftest.py`, `test_baseline.py`, `test_train.py`, `test_xgboost_model.py`) includes `from __future__ import annotations`; `test_metrics.py` alone does not.
**Convention:** 02-PATTERNS.md conventions table: the future-annotations import is the dominant style (6/8 Phase 1 files) and is designated the preferred style for all new files.
**Suggested fix:** Add `from __future__ import annotations` after the module docstring. Advisory only — no behavioral impact.

### CN-02: `test_baseline.py` duplicates fixture construction instead of reusing conftest fixtures

**File:** `tests/test_baseline.py:21-30`
**Deviation:** `_dense_multi_year_df()` re-implements the deterministic-ramp, two-series construction that `conftest.py` centralizes (`synthetic_sales_long_df` uses the identical `(1,1,100)/(2,5,500)` bands and `pd.date_range` ramp; only the length differs: 1826 vs 800 rows).
**Convention:** 02-PATTERNS.md "Test fixture reuse over fixture duplication": extend `conftest.py` with any new shared fixture rather than redefining synthetic data inline in each test file.
**Suggested fix:** Either lengthen `synthetic_sales_long_df` (or parameterize its length) and consume it from `test_baseline.py`, or accept the local builder and delete the unused conftest fixture (IN-06). Advisory only — the local builder's comment does justify needing the full 2013-2017 range.

---

_Reviewed: 2026-07-18T06:46:50Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
