---
phase: 02-baseline-xgboost-models-with-walk-forward-validation
verified: 2026-07-18T07:15:00Z
status: passed
score: 4/4 must-haves verified
has_blocking_gaps: false
overrides_applied: 0
---

# Phase 2: Baseline & XGBoost Models with Walk-Forward Validation Verification Report

**Phase Goal:** Users can train and honestly compare two forecasting models under identical, leakage-safe validation, producing a defensible headline "% improvement" number.
**Verified:** 2026-07-18T07:15:00Z
**Status:** passed
**Re-verification:** No — initial verification

## Goal Achievement

### Observable Truths

| # | Truth (ROADMAP Success Criteria) | Status | Evidence |
|---|---|---|---|
| 1 | The seasonal-naive baseline produces a forecast for every `(store, item)` series | VERIFIED | `src/forecasting/models/baseline.py::compute_baseline_lags/predict_baseline` compute `lag_7`/`lag_364` via Phase 1's leakage-tested `add_lag_features`. Real `data/processed/holdout_predictions.parquet` has 46,000 rows spanning all 10 stores x 50 items (500 series), zero NaN in `baseline_lag7_pred`/`baseline_lag364_pred`. `tests/test_baseline.py` (3 tests) locks weekday-correct `lag_364` (not `lag_365`) and zero-NaN coverage; all pass. |
| 2 | XGBoost trains using walk-forward validation (`TimeSeriesSplit`) with light tuning only, reusing the Phase 1 split function | VERIFIED | `src/forecasting/models/xgboost_model.py::make_cv` builds `TimeSeriesSplit(n_splits=cfg.cv_n_splits, test_size=..., gap=cfg.cv_gap)`; `train_xgboost` wraps it in `RandomizedSearchCV(n_iter=cfg.model_n_iter, n_jobs=1, ...)` (light tuning, config-driven, no literals). `train.py` imports and reuses `forecasting.features.split.train_val_holdout_split` (the single Phase 1 split owner) rather than reimplementing cutoffs. `models/xgboost_model.json` (3.5MB, 889 boosted rounds) exists as a real trained artifact. 5 tests in `test_xgboost_model.py` pass, including CV fold-count math and sparse-panel rejection. |
| 3 | Baseline and XGBoost are evaluated on identical holdout rows/dates | VERIFIED | `train.py::score_holdout` inner-joins baseline and XGBoost predictions on `(date, store, item)` and asserts row-count equality before writing, raising `RuntimeError` on mismatch (`tests/test_train.py::test_score_holdout_raises_on_mismatched_keys` proves the negative path). The committed `holdout_predictions.parquet` has exactly one row per (store, item, date) combination for Oct 1-Dec 31 2017 (46,000 = 500 series x 92 days), all 7 columns populated with zero NaN — both models scored on the same row set. Code review (WR-03) flagged the guard as count-only (duplicate keys could theoretically defeat it) — non-blocking on current data, documented below under Anti-Patterns. |
| 4 | The trained XGBoost model is serialized with native `save_model()` JSON (not pickle) and reloads correctly | VERIFIED | `xgboost_model.py::save_xgboost`/`load_xgboost` use `XGBRegressor.save_model()`/`.load_model()`; grep confirms zero `pickle`/`joblib` references in the file. Independently reloaded the real committed `models/xgboost_model.json` in this verification session via `XGBRegressor().load_model(...)` — succeeded, 889 boosted rounds. `tests/test_xgboost_model.py::test_save_xgboost_load_xgboost_roundtrip_predictions_match` asserts `np.allclose` prediction parity after a save/load cycle. |

**Score:** 4/4 truths verified

### Headline Number Independently Recomputed

Re-loaded `data/processed/holdout_predictions.parquet` and recomputed WAPE from scratch (own `wape()` implementation, not copy-pasted from source) outside any Claude-authored code path:

| Model | WAPE (recomputed) | WAPE (SUMMARY claim) |
|---|---|---|
| lag_7 (baseline, headline denominator) | 0.16600 | 0.1660 |
| lag_364 (baseline, secondary) | 0.15278 | -- |
| XGBoost | 0.10845 | 0.1085 |
| **Headline improvement vs lag_7** | **34.67%** | **34.7%** |

Independent recomputation matches the SUMMARY's claimed headline within rounding. The headline is real, derived from the actual holdout artifact, not fabricated.

### Required Artifacts

| Artifact | Expected | Status | Details |
|---|---|---|---|
| `src/forecasting/evaluation/metrics.py` | `wape()`/`rmse()` pure helpers | VERIFIED | Contains `def wape`, `def rmse`, imports `root_mean_squared_error`. NaN-on-zero-actuals documented and tested. |
| `src/forecasting/config.py` | Config extended with cv/model/models_dir | VERIFIED | `cv_n_splits`, `model_param_distributions`, `models_dir` all present; `load_config()` parses `raw["cv"]`/`raw["model"]`/`raw["artifacts"]`. |
| `src/forecasting/models/baseline.py` | `compute_baseline_lags`+`predict_baseline`+`run(cfg)` (MODL-01) | VERIFIED | All three functions present; imports `GROUP_COLS`/`add_lag_features` from Phase 1; zero non-comment `lag_365` references; `run(cfg)` writes `baseline_params.json`. |
| `src/forecasting/models/xgboost_model.py` | prepare_categorical/make_cv/train_xgboost/save+load (MODL-02, MODL-04) | VERIFIED | All 5 functions present; `STORE_DTYPE`/`ITEM_DTYPE` fixed CategoricalDtype; zero pickle/joblib/`.astype("category")`; `eval_set=[` and `n_jobs=1` present. |
| `src/forecasting/models/train.py` | Orchestration + D-05 gate + identical-row scoring (MODL-03) | VERIFIED | `ensure_artifacts`, `run_validation_gate`, `train_and_evaluate`, `score_holdout`, `compute_headline_improvement`, Typer `train` CLI all present. Headline expression uses only `baseline_lag7_wape`/`xgboost_wape` (verified by grep: `best_naive`/`lag_364` do not appear inside `compute_headline_improvement`). |
| `models/baseline_params.json` | Committed baseline definition | VERIFIED | Real file, `{"headline_baseline": "lag_7", "secondary_baseline": "lag_364", "lags": [7, 364]}`. |
| `models/xgboost_model.json` | Committed native XGBoost model | VERIFIED | Real file, 3.5MB, loads successfully via native `load_model()` in this verification session, 889 boosted rounds. |
| `data/processed/holdout_predictions.parquet` | Committed tidy predictions artifact | VERIFIED | Real file, 46,000 rows x 7 columns, zero NaN, correct date range (Oct 1-Dec 31 2017), correct store/item cardinality. |
| Test files (`test_metrics.py`, `test_baseline.py`, `test_xgboost_model.py`, `test_train.py`) | Behavior-locking tests | VERIFIED | All exist; 17 phase-2-specific tests + 19 carried-over Phase 1 tests = 36 total, all pass (`python -m pytest -q` -> 36 passed). |

### Key Link Verification

| From | To | Via | Status | Details |
|---|---|---|---|---|
| `config.py` | `config.yaml` | `raw["cv"]`/`raw["model"]`/`raw["artifacts"]` reads | WIRED | Grep confirms all three keys read in `load_config`. |
| `baseline.py` | `forecasting.features.build_features.add_lag_features` | import + call with `lags=[7, 364]` | WIRED | Confirmed import statement and lag-list usage. |
| `xgboost_model.py` | `sklearn.model_selection.TimeSeriesSplit`/`RandomizedSearchCV` | `make_cv`/`train_xgboost` | WIRED | Confirmed construction with `cfg.cv_n_splits`/`cfg.cv_gap`, no hardcoded literals. |
| `xgboost_model.py` | `models/xgboost_model.json` | `save_model()` | WIRED | Confirmed real file exists and reloads. |
| `train.py` | `baseline.py`/`xgboost_model.py`/`evaluation.metrics` | imports | WIRED | Grep confirms `predict_baseline`, `train_xgboost`, `wape` all imported and called inside `train_and_evaluate`. |
| `train.py` | `forecasting.features.split.train_val_holdout_split` | reuse of single split owner | WIRED | Confirmed import and two call sites (features + baseline partitioning). |
| `train.py` | `holdout_predictions.parquet` | `to_parquet()` | WIRED | Confirmed real artifact produced by a real run, matches expected schema and row count. |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|---|---|---|---|---|
| `holdout_predictions.parquet` | `actual`, `baseline_lag7_pred`, `baseline_lag364_pred`, `xgboost_pred` | Real Kaggle CSV -> `clean.run` -> `build_features.run` -> `train_val_holdout_split` -> `predict_baseline`/`train_xgboost` | Yes | FLOWING — 46,000 real rows, zero NaN, WAPE independently recomputed from this file and matched the SUMMARY's claimed 34.7% headline within rounding. |
| `models/xgboost_model.json` | Trained booster weights | `RandomizedSearchCV.best_estimator_` fit on real 638,500-row training pool | Yes | FLOWING — loads with 889 boosted rounds, not an empty/stub model. |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|---|---|---|---|
| Phase 2 test suite passes | `python -m pytest tests/test_metrics.py tests/test_baseline.py tests/test_xgboost_model.py tests/test_train.py -q` | 17 passed | PASS |
| Full project test suite passes (ran once) | `python -m pytest -q` | 36 passed, 2 warnings (non-blocking sklearn n_iter warning) | PASS |
| Real XGBoost model artifact reloads via native format | `XGBRegressor().load_model('models/xgboost_model.json')` | Loaded, 889 boosted rounds | PASS |
| Real holdout predictions artifact has expected shape/coverage | pandas load + shape/NaN/date-range checks | (46000, 7), zero NaN, 10 stores x 50 items, 2017-10-01 to 2017-12-31 | PASS |
| Headline % improvement independently recomputed | own `wape()` implementation against `holdout_predictions.parquet` | 34.67% (matches claimed 34.7%) | PASS |
| ruff lint clean on phase 2 files | `ruff check src/forecasting/models src/forecasting/evaluation tests/test_metrics.py tests/test_baseline.py tests/test_xgboost_model.py tests/test_train.py` | All checks passed | PASS |

### Probe Execution

Step 7c SKIPPED — no `scripts/*/tests/probe-*.sh` files or probe references found in this phase's PLAN/SUMMARY files; phase uses pytest as its verification mechanism, already covered under Behavioral Spot-Checks.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|---|---|---|---|---|
| MODL-01 | 02-02 | Seasonal-naive baseline produces forecasts for every (store, item) series | SATISFIED | `baseline.py` + real 46,000-row holdout artifact with zero NaN across all 500 series. |
| MODL-02 | 02-03 | XGBoost model trains with walk-forward validation (`TimeSeriesSplit`), light tuning only | SATISFIED | `xgboost_model.py::make_cv`+`train_xgboost`; real `models/xgboost_model.json` produced from a live run. |
| MODL-03 | 02-04 | Baseline and XGBoost are evaluated on identical holdout rows/dates | SATISFIED | `train.py::score_holdout` inner-join + row-count assertion; verified against the real artifact's row/column shape. |
| MODL-04 | 02-03 | XGBoost model serialized with native `save_model()` JSON (not pickle) | SATISFIED | `save_xgboost`/`load_xgboost`; zero pickle/joblib references; independently reloaded the real committed model in this session. |

**Note (process/tracking gap, non-blocking):** `.planning/REQUIREMENTS.md` still shows MODL-01 through MODL-04 as `[ ]` "Pending" in both the requirements list and the traceability table, despite all four being functionally satisfied and verified above. Plan 02-01's own SUMMARY explicitly flagged this: it declined to mark MODL-02/MODL-03 complete because at that point (Wave 1) the behavior didn't exist yet, and asked a later plan to do so once it did. No later plan (02-02, 02-03, or 02-04) updated `REQUIREMENTS.md`. This is a documentation-sync gap, not a code gap — recorded here so the tracking artifact can be corrected, but it does not block the phase goal since the underlying capability is verified working.

### Anti-Patterns Found

No debt markers (`TBD`/`FIXME`/`XXX`/`TODO`/`HACK`/`PLACEHOLDER`) found in any phase-2-created file. No stub returns (`return null`/`return {}`/`return []`) found.

A prior code review (`.planning/phases/02-baseline-xgboost-models-with-walk-forward-validation/02-REVIEW.md`, `status: issues_found`, 0 critical / 4 warning / 7 info / 2 convention) already documented four non-blocking correctness traps, independently re-confirmed present in the current code during this verification:

| File | Issue | Severity | Impact |
|---|---|---|---|
| `xgboost_model.py:55-58` | `make_cv` panel-density check uses a bare `assert`, stripped under `python -O` | Warning (non-blocking) | Latent — sparse panel would silently produce wrong CV `test_size` if Python were ever run with `-O`. Does not affect the current dataset/run. |
| `xgboost_model.py:93-100` | `RandomizedSearchCV` has no `scoring=` argument, so candidate ranking uses R² instead of the project's WAPE/MAE objective | Warning (non-blocking) | Could select a slightly different hyperparameter combination than a WAPE-optimized search would; does not invalidate the honest identical-row comparison, but the headline % could shift marginally if fixed. |
| `train.py:103-112`,`166-173` | MODL-03 identical-row guard compares merge row counts only, not exact key-set equality; a duplicate key on one side combined with a missing key on the other could theoretically produce a false pass | Warning (non-blocking) | Not triggered on current data (verified zero duplicate/missing keys in the real artifact above); recommended fix is `merge(..., validate="one_to_one")`. |
| `xgboost_model.py:59-60` | CV `gap` config value passed in row units while `test_window_days` is day-denominated | Warning (non-blocking) | Invisible today because `gap: 0`; would misbehave if someone later sets `gap` to a nonzero day count expecting day semantics. |

These four warnings were already surfaced by the phase's own code-review gate and assessed by that reviewer as non-shipping-blockers for the current dataset/config. This verification independently confirms they are still present and still non-blocking (none of them changes the observable holdout result on the actual committed data).

### Human Verification Required

None. All four Success Criteria are independently verifiable against real code, real tests, and a real committed data artifact (46,000-row holdout predictions parquet + trained model JSON), so no visual/interactive/external-service check is needed for this phase's goal.

### Gaps Summary

No blocking gaps. All four ROADMAP Success Criteria for Phase 2 are VERIFIED against actual code, passing tests (36/36), and a real, independently-recomputed headline result (34.67%, matching the claimed 34.7%) derived from committed artifacts (`models/baseline_params.json`, `models/xgboost_model.json`, `data/processed/holdout_predictions.parquet`).

One non-blocking process gap is recorded for tracking hygiene: `.planning/REQUIREMENTS.md` was never updated to mark MODL-01 through MODL-04 complete despite the underlying work being done and verified. Recommend a small follow-up (not a phase re-plan) to update the requirements traceability document.

---

_Verified: 2026-07-18T07:15:00Z_
_Verifier: Claude (gsd-verifier)_
