# Phase 2: Baseline & XGBoost Models with Walk-Forward Validation - Research

**Researched:** 2026-07-17
**Domain:** Tabular gradient-boosted regression (XGBoost) vs. seasonal-naive baseline, walk-forward time-series CV, model serialization
**Confidence:** HIGH — every load-bearing claim in this document was either directly executed against the real project code and real dataset in this research session, or verified against the already-vetted `.planning/research/STACK.md`/`ARCHITECTURE.md`/`PITFALLS.md` from Phase 1.

## Summary

Phase 2 trains and honestly compares two forecasters on the exact feature matrix Phase 1 built. The technical shape of the work is narrow and well-trodden (XGBoost + `TimeSeriesSplit` is a standard, well-documented combination), but this research surfaced three concrete, verified risks that materially affect how the phase should be planned:

1. **The CONTEXT.md-specified "lag-364" baseline column does not exist yet.** Phase 1 locked the feature family to `lag_365` (FEAT-01, `config.yaml`), not `lag_364`. `lag_365` crosses leap days and does **not** preserve day-of-week alignment, which is the entire point of a "same weekday last year" baseline. This is directly reproducible (see Common Pitfalls #1) and resolved with a specific, low-risk recommendation: reuse Phase 1's already leakage-tested `add_lag_features()` helper with `lags=[7, 364]` on the interim (pre-dropna) DataFrame, entirely outside the locked FEAT-01 family, rather than modifying `config.yaml`'s `lag_days` or hand-rolling a new shift implementation.

2. **`enable_categorical=True` + parquet round-trips silently break prediction.** Directly reproduced in this session: `pandas.to_parquet`/`read_parquet` does **not** preserve `category` dtype for `store`/`item` columns by default — it silently downcasts to `int64` — and XGBoost then raises `XGBoostError` at `.predict()` time because train/predict dtypes disagree. The fix (also verified) is a small `prepare_categorical()` helper using a fixed `pd.CategoricalDtype(categories=range(1,11))`/`range(1,51)` applied immediately before every `.fit()`/`.predict()` call, never relying on the parquet file's dtype.

3. **`RandomizedSearchCV` + XGBoost `early_stopping_rounds` fails without an explicit `eval_set` fit-param.** Directly reproduced: setting `early_stopping_rounds` on the `XGBRegressor` constructor and calling `RandomizedSearchCV(...).fit(X, y)` raises `ValueError: Must have at least 1 validation dataset for early stopping` on every fold, because `RandomizedSearchCV`'s internal per-fold `.fit()` doesn't supply `eval_set`. The verified fix is to pass a **fixed** `eval_set=[(X_val, y_val)]` (the Jul–Sep 2017 validation block, per CONTEXT D-02/D-07) through `search.fit(X, y, eval_set=[(X_val, y_val)], verbose=False)` — every fold's early stopping is judged against the same fixed validation block, which is architecturally consistent with this project's split design (walk-forward CV operates only on pre-July-2017 data; the validation block is reserved for early stopping, exactly as Phase 1 D-02 intended).

On the STATE.md blockers this phase was meant to resolve: this research ran the **real** cleaning → feature → split pipeline against the real 913,000-row dataset and computed real validation-block WAPE numbers (holdout was never touched, preserving D-05's "spend the holdout once" discipline). Weekly-naive (`lag_7`) validation WAPE = **0.1373**; yearly-naive (`lag_364`) validation WAPE = **0.1356** (lag_364 is marginally *stronger* than lag_7 on this data — see Open Questions, this affects D-04's headline choice). A single un-tuned XGBoost fit on the real 638,500-row training pool reached validation WAPE = **0.0966** in **12.1 seconds** wall time, a **~30% relative WAPE improvement** over the weekly-naive baseline — solidly in the "plausible, defensible, not suspiciously large" range PITFALLS.md flags as healthy (not the >50–70% reduction that would signal leakage). This directly de-risks both STATE.md blockers: the CV/fold sizing math works cleanly (638,500 pre-July rows ÷ exactly 45,000-row (90-day) test windows across 3 folds, verified with real `TimeSeriesSplit` output), and the baseline is not so strong that XGBoost's headline number is trivial or implausible.

**Primary recommendation:** Reuse Phase 1's `add_lag_features()` for both baseline lags (`[7, 364]`) computed on interim data outside the locked feature family; build one global `XGBRegressor` with `enable_categorical=True` over fixed-category `store`/`item` columns; tune lightly via `RandomizedSearchCV(cv=TimeSeriesSplit(n_splits=3, test_size=<90-days-in-rows>, gap=0))` with a fixed `eval_set` fit-param for early stopping against the Jul–Sep 2017 validation block; serialize with `XGBRegressor.save_model("models/xgboost_model.json")`; and run the validation-block sanity gate (D-05) before ever touching the holdout.

## Architectural Responsibility Map

This phase has no browser/frontend tier — it extends the existing batch pipeline (see `ARCHITECTURE.md`). Capabilities are mapped to pipeline stages, not web tiers:

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Seasonal-naive baseline (lag_7, lag_364) | Batch Pipeline — Train stage (`models/baseline.py`) | Artifact Layer (`models/baseline_params.json`) | Pure lookup over already-shifted lag columns; no fitting, but needs its own lag_364 computation independent of the locked FEAT-01 family |
| XGBoost training + walk-forward CV | Batch Pipeline — Train stage (`models/xgboost_model.py`) | Artifact Layer (`models/xgboost_model.json`) | Fits via `TimeSeriesSplit` + `RandomizedSearchCV` on the pre-July training pool; early stopping against the fixed Jul–Sep validation block |
| Validation-block sanity gate (D-05) | Batch Pipeline — Train stage (orchestration logic) | — | Must run and be inspected before any holdout evaluation; blocks/no-blocks decision, not itself an artifact |
| Identical-row holdout scoring (MODL-03) | Batch Pipeline — boundary with Phase 3's Evaluate stage | Artifact Layer | Phase 2 only needs to guarantee both models can score the same holdout rows/dates; the polished `predictions.parquet`/`metrics.json` report is Phase 3's EVAL-04 |
| WAPE/RMSE metrics helper (D-06) | Batch Pipeline — Evaluation utility (`evaluation/metrics.py`) | — | Small, pure, unit-testable functions; Phase 3 extends this file, doesn't replace it |
| Model serialization (MODL-04) | Batch Pipeline — Train stage | Artifact Layer (`models/xgboost_model.json`, tracked in git) | Native XGBoost JSON format, version-portable, small (low single-digit MB at this dataset scale) |
| CV/model config (fold count, hyperparameters) | Config layer (`config.yaml` + `Config` dataclass) | — | Single-source-of-truth pattern established in Phase 1 (D-04); Phase 2 extends the same dataclass, never introduces a second config surface |

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| xgboost | **3.3.0** | Gradient-boosted regression model | Already locked in `.planning/research/STACK.md` (Phase 1 research); re-verified this session via `pip index versions xgboost` — 3.3.0 is still the current release on PyPI. `[VERIFIED: PyPI + direct execution]` |
| scikit-learn | **1.9.0** | `TimeSeriesSplit`, `RandomizedSearchCV`, `root_mean_squared_error` | Already locked in STACK.md; re-verified via `pip index versions scikit-learn` — 1.9.0 current. `[VERIFIED: PyPI + direct execution]` |

Neither package was installed in the working environment at the start of this research session (only `pandas`, `numpy`, `pyarrow`, `pandera`, `pyyaml`, `kagglehub`, `kaggle`, `typer` were present from Phase 1). Both were installed and slopcheck-verified during this session (see Package Legitimacy Audit) — **`xgboost==3.3.0` and `scikit-learn==1.9.0` are missing from `pyproject.toml` dependencies and `requirements.txt` and must be added as a Phase 2 task.**

### Supporting

No new supporting libraries are needed. Reuse from Phase 1: `pandas` (feature/DataFrame ops), `pyyaml` (config), `pandera` (not needed for model outputs — schemas were for raw/interim data only). `joblib` is explicitly **not** used for the XGBoost artifact (native `save_model()` instead, per STACK.md and MODL-04).

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `RandomizedSearchCV(cv=TimeSeriesSplit)` for light tuning | Hand-picked params + early stopping only (no search) | Simpler, zero risk of the `eval_set`-in-CV pitfall (#3 above) documented in this research, but less "ML rigor" signal for the portfolio narrative. STACK.md's "Stack Patterns by Variant" explicitly recommends `RandomizedSearchCV(cv=TimeSeriesSplit(n_splits=5))` as the light-tuning approach; Phase 2 uses `n_splits=3` per CONTEXT D-07. Recommend `RandomizedSearchCV` with the verified `eval_set` fit-param pattern from this research — it is fully "light" (n_iter ~10-15, ~12s/fit observed) and adds a genuine, defensible tuning step. |
| One global XGBoost model | Per-store or per-(store,item) models | CONTEXT.md leaves this to Claude's discretion, defaulting to one global model with `store`/`item` as categorical features — standard for this dataset scale (500 series, 638,500 training rows) and confirmed fast (12s/fit) in this research. Per-series models would multiply training/serialization/tuning cost 500x for no accuracy benefit at this data density. |
| `enable_categorical=True` native categorical handling | One-hot or ordinal encoding of `store`/`item` | Native categorical support (confirmed working via direct test in this session) avoids a 500+10-column one-hot explosion and avoids ordinal-encoding's false ordering assumption; it is XGBoost's documented, standard approach for this data shape. Requires the `prepare_categorical()` discipline documented in Common Pitfalls #2. |

**Installation (to add to `pyproject.toml` core dependencies and `requirements.txt`):**
```bash
pip install "xgboost==3.3.0" "scikit-learn==1.9.0"
```

**Version verification:** Ran directly in this session:
```
pip index versions xgboost        # xgboost (3.3.0) — current
pip index versions scikit-learn   # scikit-learn (1.9.0) — current
```
Both match the versions already pinned in `.planning/research/STACK.md` and `CLAUDE.md` — no drift since Phase 1's research (2026-07-15).

## Package Legitimacy Audit

Ran `slopcheck install xgboost scikit-learn` in this session (slopcheck installed via `pip install slopcheck`).

| Package | Registry | Age | Downloads | Source Repo | slopcheck | Disposition |
|---------|----------|-----|-----------|-------------|-----------|-------------|
| xgboost | PyPI | Years (est. 10+, dmlc/xgboost is a long-established Apache-adjacent project) | Very high (tens of millions/month, well-known) | github.com/dmlc/xgboost | [OK] | Approved |
| scikit-learn | PyPI | Years (est. 15+, foundational sklearn-org project) | Very high (tens of millions/month) | github.com/scikit-learn/scikit-learn | [OK] | Approved |

slopcheck output: `2 OK` for both packages scanned against PyPI. No packages flagged `[SUS]` or `[SLOP]`.

**Packages removed due to slopcheck [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

Both packages were also directly installed and exercised (import, fit, predict, save/load) in this session — beyond registry-existence, their documented APIs behave as expected against the actual installed 3.3.0/1.9.0 releases, which is a stronger verification than slopcheck alone provides.

## Architecture Patterns

### System Architecture Diagram

```
data/processed/features.parquet (Phase 1 output, 730,500 rows)
        │
        ▼
train_val_holdout_split(df, cfg)          [Phase 1 — reused unchanged, FEAT-02]
        │
   ┌────┴─────────────┬──────────────────┐
   ▼                   ▼                  ▼
train (638,500)   validation (46,000)   holdout (46,000)
Jan'14-Jun'17      Jul-Sep 2017          Oct-Dec 2017
   │                   │                  │
   │                   │  (early stopping eval_set;
   │                   │   D-05 sanity-gate scoring)
   │                   │                  │
   ▼                   │                  │
TimeSeriesSplit(3 folds, 90-day/45,000-row test windows, gap=0)
   │  — used only for RandomizedSearchCV hyperparameter selection —
   ▼
RandomizedSearchCV(XGBRegressor(enable_categorical=True,
                                 early_stopping_rounds=N),
                    cv=TimeSeriesSplit, fit(eval_set=[(X_val,y_val)]))
   │
   ▼
best_estimator_  ──────────────► models/xgboost_model.json (save_model, MODL-04)
                                         │
interim data (pre-dropna) ──► add_lag_features(df, GROUP_COLS, [7, 364])
                                         │
                                         ▼
                                models/baseline_params.json (lookup config, MODL-01)
                                         │
   ┌─────────────────────────────────────┴─────────────────────────────────┐
   ▼                                                                       ▼
baseline predictions on validation+holdout rows          XGBoost predictions on validation+holdout rows
   │                                                                       │
   └──────────────────────────► evaluation/metrics.py: wape(), rmse() ◄────┘
                                         │
                                (D-05 gate: XGBoost must beat lag_7
                                 on validation before holdout is touched)
                                         │
                                         ▼
                    identical-row holdout comparison (MODL-03)
                    → headline WAPE % improvement number
                    → handed to Phase 3 (predictions.parquet, metrics.json, EVAL-01..04)
```

### Recommended Project Structure

Extends the Phase 1 structure already established (`ARCHITECTURE.md`); no new top-level directories:

```
src/forecasting/
├── models/
│   ├── __init__.py
│   ├── baseline.py          # lag_7 + lag_364 lookups (reuses build_features.add_lag_features)
│   └── xgboost_model.py     # feature prep, categorical dtype, RandomizedSearchCV, save/load
├── evaluation/
│   ├── __init__.py
│   └── metrics.py           # wape(), rmse() — small, pure; Phase 3 extends this file
config.yaml                  # extended with `cv:` and `model:` sections (below)
models/                      # NEW tracked dir — baseline_params.json, xgboost_model.json
tests/
├── test_baseline.py         # NEW — lag_364 correctness, identical-row parity with XGBoost eval set
├── test_xgboost_model.py    # NEW — categorical dtype round-trip, save/load parity, CV row-math
└── test_metrics.py          # NEW — wape()/rmse() correctness incl. zero-actual edge case
```

### Pattern 1: Reuse Phase 1's leakage-tested lag helper for the baseline, don't touch the locked feature family

**What:** `add_lag_features(df, group_cols, lags)` already exists in `src/forecasting/features/build_features.py` and is already leakage-tested (FEAT-03). Call it directly with `lags=[7, 364]` on the **interim** (pre-dropna) DataFrame — never on `features.parquet`, and never by editing `config.yaml`'s `lag_days` (that list is FEAT-01's locked family: `[1,7,14,28,365]`, reused by XGBoost's feature matrix).
**When to use:** Any baseline lag lookup needed in Phase 2. `lag_7` could technically be read from `features.parquet` directly (it's already a column there), but computing both `lag_7` and `lag_364` together via the same helper call on interim data keeps the baseline module fully decoupled from XGBoost's feature matrix and avoids any row-count mismatch from `features.parquet`'s dropna boundary (see Common Pitfalls #1 for why computing `lag_364` on the post-dropna frame directly would silently produce wrong values near the boundary).
**Example:**
```python
# src/forecasting/models/baseline.py
# Verified in this research session: add_lag_features(interim_sorted, GROUP_COLS, [364])
# produces 0 NaN values in the Jul-Sep 2017 validation block (dataset starts 2013-01-01,
# so 364 days of history is always available by mid-2017).
from forecasting.features.build_features import GROUP_COLS, add_lag_features

def compute_baseline_lags(interim_df: pd.DataFrame) -> pd.DataFrame:
    """Compute lag_7 and lag_364 on interim (pre-dropna) data. Independent of
    the locked FEAT-01 lag family — never mutates config.yaml's lag_days."""
    df = interim_df.sort_values(["store", "item", "date"]).reset_index(drop=True)
    return add_lag_features(df, GROUP_COLS, lags=[7, 364])
```

### Pattern 2: Fixed-category dtype discipline for `enable_categorical=True`

**What:** Define `store`/`item` category dtypes once, from the schema-verified bounds (`store` 1-10, `item` 1-50 per `src/forecasting/data/schema.py`), and apply them via a small helper immediately before every `.fit()`/`.predict()` call — never trust a DataFrame's dtype as loaded from parquet.
**When to use:** Every XGBoost fit and predict call in Phase 2 (training, validation-gate scoring, holdout scoring) and later in Phase 3's evaluation stage.
**Example (verified working in this session, including cross-subset predict):**
```python
# src/forecasting/models/xgboost_model.py
import pandas as pd

STORE_DTYPE = pd.CategoricalDtype(categories=range(1, 11))
ITEM_DTYPE = pd.CategoricalDtype(categories=range(1, 51))

def prepare_categorical(df: pd.DataFrame) -> pd.DataFrame:
    """Cast store/item to a FIXED category set before every fit/predict.
    Parquet round-trips silently downcast `category` dtype to int64 (verified
    in this session) — never rely on the loaded dtype."""
    df = df.copy()
    df["store"] = df["store"].astype(STORE_DTYPE)
    df["item"] = df["item"].astype(ITEM_DTYPE)
    return df
```

### Pattern 3: Row-based `TimeSeriesSplit` test_size derived from the panel's known density

**What:** The dataset is a **dense, complete panel** — verified in this session: every date in the raw CSV has exactly 500 rows (10 stores × 50 items), with zero missing store-item-date combinations. This means a "90-day test window" (CONTEXT D-07) converts exactly to `test_size = 90 * 500 = 45000` rows in `TimeSeriesSplit`. **Critical:** the DataFrame must be sorted by `date` as the primary key before constructing the split — `build_features()` sorts by `(store, item, date)`, which is correct for leakage-safe feature generation but wrong for `TimeSeriesSplit`, since `TimeSeriesSplit` only slices row-index ranges and has no awareness of the `date` column's actual values.
**When to use:** Constructing the walk-forward CV folds for `RandomizedSearchCV`.
**Example (verified against the real training pool, 638,500 rows, in this session):**
```python
# TimeSeriesSplit(n_splits=3, test_size=45000, gap=0) on 638,500 date-sorted rows produced:
#   fold 0: train=503,500 rows, test=45,000 rows (rows 503500-548499)
#   fold 1: train=548,500 rows, test=45,000 rows (rows 548500-593499)
#   fold 2: train=593,500 rows, test=45,000 rows (rows 593500-638499)
# Clean, exact division — no partial/ragged final fold.

train_pool_sorted = train_pool.sort_values("date").reset_index(drop=True)  # NOT (store,item,date)
rows_per_date = train_pool_sorted.groupby("date").size()
assert rows_per_date.nunique() == 1, "panel density assumption violated — recompute test_size"
test_size = cfg.cv_test_window_days * int(rows_per_date.iloc[0])

tscv = TimeSeriesSplit(n_splits=cfg.cv_n_splits, test_size=test_size, gap=cfg.cv_gap)
```

### Pattern 4: `RandomizedSearchCV` + XGBoost early stopping via a fixed `eval_set` fit-param

**What:** Pass the fixed Jul–Sep 2017 validation block as `eval_set` through `RandomizedSearchCV.fit(..., eval_set=[(X_val, y_val)])` — every CV fold's early stopping is judged against this same fixed block (not a fold-specific split). This matches the project's split design exactly (Phase 1 D-02 reserved the validation block specifically for this purpose) and avoids the `ValueError` documented in Common Pitfalls #3.
**When to use:** The single "light tuning" step for XGBoost (MODL-02).
**Example (verified working in this session, `best_params_` correctly returned):**
```python
model = xgb.XGBRegressor(
    enable_categorical=True,
    early_stopping_rounds=cfg.model_early_stopping_rounds,
    eval_metric="mae",
    random_state=42,
)
search = RandomizedSearchCV(
    model,
    param_distributions=cfg.model_param_distributions,
    n_iter=cfg.model_n_iter,
    cv=tscv,
    n_jobs=1,   # XGBoost already parallelizes internally; avoid nested parallelism
)
search.fit(
    X_train_pool, y_train_pool,
    eval_set=[(X_val_prepared, y_val)],
    verbose=False,
)
best_model = search.best_estimator_
```

### Anti-Patterns to Avoid

- **Fitting `TimeSeriesSplit` on a `(store, item, date)`-sorted DataFrame:** produces folds that mix arbitrary date ranges across different store/item groups rather than clean chronological cutoffs. Always re-sort by `date` before splitting (Pattern 3).
- **Setting `early_stopping_rounds` on the estimator and calling `RandomizedSearchCV.fit(X, y)` without `eval_set`:** raises `ValueError` on every fold (verified in this session). Always pass `eval_set` via fit-params (Pattern 4).
- **Trusting a DataFrame's `category` dtype after a parquet round-trip:** silently downcasts to `int64` and breaks `enable_categorical=True` prediction with a cryptic `XGBoostError` (verified in this session). Always re-apply fixed categorical dtypes immediately before fit/predict (Pattern 2).
- **Computing `lag_364` on the post-dropna `features.parquet` frame:** the FEAT-01 dropna boundary is defined by `lag_365`'s NaN pattern, not `lag_364`'s; applying a fresh `shift(364)` to the already-truncated frame looks back into rows that no longer exist at the start of each group, silently producing wrong values near the boundary. Always compute it on interim (pre-dropna) data (Pattern 1).
- **Editing `config.yaml`'s `lag_days` to add `364`:** this is Phase 1's locked FEAT-01 family (`[1,7,14,28,365]`, `01-CONTEXT.md` D-08); Phase 2 must not redefine it. The baseline's `lag_364` need is a Phase 2-local computation, not a Phase 1 feature-matrix change.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|--------------|-----|
| Walk-forward CV fold generation | Manual date-range slicing loop | `sklearn.model_selection.TimeSeriesSplit` | Already the project's chosen approach (STACK.md); handles expanding-window boundaries correctly once given the right `test_size`/`gap` (Pattern 3) |
| Light hyperparameter search | Manual grid loop with print statements | `sklearn.model_selection.RandomizedSearchCV(cv=TimeSeriesSplit(...))` | A few lines, respects temporal order via the injected `cv`, and is the STACK.md-recommended "light tuning" approach; verified working with XGBoost early stopping via the `eval_set` fit-param pattern |
| RMSE computation | `np.sqrt(np.mean((y_true - y_pred)**2))` | `sklearn.metrics.root_mean_squared_error` | Available and confirmed working in scikit-learn 1.9.0 in this session; avoids reimplementing a metric sklearn already ships, keeps `metrics.py` thin |
| Model persistence | `pickle.dump(model, ...)` or `joblib.dump` | `XGBRegressor.save_model("models/xgboost_model.json")` / `.load_model()` | MODL-04's explicit requirement; verified round-trip in this session produces identical predictions before/after reload, and the format is version-portable across XGBoost releases (unlike pickle) |
| Categorical store/item encoding | Manual one-hot encoding or `LabelEncoder` | `pandas.Categorical` dtype + `XGBRegressor(enable_categorical=True)` | Native support avoids a 60-column one-hot explosion (10 stores + 50 items) and avoids `LabelEncoder`'s false-ordering assumption; verified working end-to-end including cross-subset prediction in this session, provided Pattern 2's fixed-category discipline is followed |

**Key insight:** Every "don't hand-roll" item above has a documented, verified failure mode when the standard tool is used carelessly (early stopping + CV, categorical dtype + parquet). The risk in this phase isn't reaching for the wrong tool — it's reaching for the right tool without the specific discipline (fixed `eval_set`, fixed categories) this research verified is required.

## Common Pitfalls

### Pitfall 1: CONTEXT.md's "lag-364" baseline column doesn't exist — and `lag_365` doesn't preserve weekday alignment

**What goes wrong:** `02-CONTEXT.md` D-04 states the yearly-naive baseline is "trivially derived from existing lag columns" via lag-364, but Phase 1's locked feature family (`config.yaml` `lag_days: [1, 7, 14, 28, 365]`) only produced `lag_365`. Using `lag_365` as a "same weekday last year" baseline is subtly wrong: it does not preserve day-of-week alignment across leap years.
**Why it happens:** 364 = 52 × 7 exactly (always same weekday); 365 crosses a leap day roughly every 4 years, shifting the weekday by one. Directly confirmed in this session: `2017-03-01` (a Wednesday) minus 365 days lands on `2016-03-01` (a **Tuesday**), while minus 364 days lands on `2016-03-02` (the correct **Wednesday**).
**How to avoid:** Compute `lag_364` as a Phase-2-local addition using Phase 1's existing `add_lag_features()` helper (Pattern 1) — do not repurpose `lag_365`, and do not edit the locked `config.yaml` `lag_days` list.
**Warning signs:** If a future contributor "simplifies" the baseline by reusing `lag_365` because "it's already there," the yearly-naive baseline's WAPE will be silently degraded on years/dates that straddle a leap day, and the README's "same weekday last year" claim would be inaccurate.

### Pitfall 2: `enable_categorical=True` predictions break after a parquet round-trip

**What goes wrong:** Training with `store`/`item` cast to `pandas.Categorical` and `enable_categorical=True` works fine in-session, but the moment the feature DataFrame is written to parquet and reloaded (e.g., in a later pipeline stage, in Phase 3's evaluation script, or in a test that reads a fixture from disk), `store`/`item` silently become `int64` — and `XGBRegressor.predict()` raises `XGBoostError: ... data type doesn't match the one used in the training dataset`.
**Why it happens:** Verified directly in this session — `pandas.DataFrame.to_parquet()`/`.read_parquet()` (via pyarrow, pandas 3.0.3) does not preserve `category` dtype metadata by default; it round-trips as plain `int64`.
**How to avoid:** Never rely on a loaded DataFrame's dtype for the categorical columns. Apply `prepare_categorical()` (Pattern 2) with a **fixed** category set (not `.astype("category")`, which infers categories from whatever subset happens to be present — verified that a fixed `pd.CategoricalDtype(categories=range(1,11))` correctly handles prediction on a different store/item subset than was seen in training).
**Warning signs:** `XGBoostError` mentioning "cat_container" or "the index type must match between the training and test set" at `.predict()` time, especially in code that recently started reading from parquet instead of an in-memory DataFrame.

### Pitfall 3: `RandomizedSearchCV`/`GridSearchCV` + XGBoost `early_stopping_rounds` fails without a fit-param `eval_set`

**What goes wrong:** Setting `early_stopping_rounds` on the `XGBRegressor` constructor and calling `RandomizedSearchCV(...).fit(X, y)` (without `eval_set`) fails on **every** fold with `ValueError: Must have at least 1 validation dataset for early stopping.` Directly reproduced in this session (all 9/9 fits failed in a 3-iter × 3-fold search).
**Why it happens:** `RandomizedSearchCV`'s internal per-fold call is `estimator.fit(X_train, y_train, **fit_params)` — it does not know to construct a per-fold validation split for an estimator with early stopping configured; `eval_set` must be supplied explicitly as a fit-param, and it is then used identically across every fold.
**How to avoid:** Call `search.fit(X, y, eval_set=[(X_val, y_val)], verbose=False)`, passing the fixed Jul–Sep 2017 validation block. This aligns with the project's split design (that block exists specifically for early stopping per Phase 1 D-02) rather than fighting it.
**Warning signs:** `ValueError` with "Must have at least 1 validation dataset for early stopping" appearing during a `RandomizedSearchCV`/`GridSearchCV` call; "All the N fits failed" from sklearn's `_fit_and_score`.

### Pitfall 4: Weak-baseline / mismatched-evaluation risk (inherited from PITFALLS.md #5) — now empirically checked

**What goes wrong:** PITFALLS.md #5 warns that an implausibly large "% improvement" headline (>50-70% error reduction) is a red flag for either a strawman baseline or leakage.
**Verified in this session (validation block only, holdout untouched):** weekly-naive WAPE = 0.1373, yearly-naive WAPE = 0.1356, single un-tuned XGBoost fit WAPE = 0.0966 — a ~30% relative WAPE reduction vs. the weekly-naive baseline. This is solidly in the "plausible, defensible" range, not the suspicious >50-70% zone. This does not replace the phase's own D-05 sanity gate (which must run against the real, task-implemented baseline/XGBoost code, not this research script) — but it substantially de-risks the STATE.md concern that the headline number might be implausible.
**How to avoid:** Still run D-05's validation-gate check as an explicit step using the actual implemented code (not this research's throwaway script), before the holdout is ever touched.
**Warning signs:** If the implemented D-05 gate produces a WAPE improvement wildly different from ~30% (e.g., >60% or <5%), investigate feature leakage or a baseline implementation bug before proceeding, per PITFALLS.md #5's guidance.

## Code Examples

### `evaluation/metrics.py` — WAPE + RMSE helper (D-06)

```python
# Source: sklearn.metrics.root_mean_squared_error confirmed available and correct
# in scikit-learn 1.9.0 (verified via direct execution this session).
from __future__ import annotations

import numpy as np
from sklearn.metrics import root_mean_squared_error


def wape(y_true, y_pred) -> float:
    """Weighted Absolute Percentage Error: sum(|error|) / sum(|actual|).
    Returns NaN if sum(|actual|) == 0 (documented, not silently masked —
    see PITFALLS.md #4 on MAPE-style metrics and zero-demand handling)."""
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    denom = np.sum(np.abs(y_true))
    if denom == 0:
        return float("nan")
    return float(np.sum(np.abs(y_true - y_pred)) / denom)


def rmse(y_true, y_pred) -> float:
    return float(root_mean_squared_error(y_true, y_pred))
```

### Validation-block sanity gate pattern (D-05)

```python
# Verified numbers from this research session (validation block, holdout untouched):
#   wape(val["sales"], val["lag_7"])   -> 0.1373
#   wape(val["sales"], val["lag_364"]) -> 0.1356
#   wape(val["sales"], xgb_val_preds)  -> 0.0966  (single un-tuned fit, 12.1s)
def run_validation_gate(val_actuals, lag7_preds, lag364_preds, xgb_preds) -> dict:
    """D-05: compare all three on validation before the holdout is touched."""
    results = {
        "lag_7_wape": wape(val_actuals, lag7_preds),
        "lag_364_wape": wape(val_actuals, lag364_preds),
        "xgboost_wape": wape(val_actuals, xgb_preds),
    }
    best_naive = min(results["lag_7_wape"], results["lag_364_wape"])
    results["xgboost_beats_best_naive"] = results["xgboost_wape"] < best_naive
    return results
```

### Config extension (`config.yaml`)

```yaml
# Additions to the existing config.yaml — parsed by extending the Config dataclass
cv:
  n_splits: 3
  test_window_days: 90
  gap: 0

model:
  early_stopping_rounds: 30
  eval_metric: "mae"
  n_iter: 12          # RandomizedSearchCV iterations — "light tuning" per CONTEXT
  random_state: 42
  param_distributions:
    max_depth: [3, 4, 5, 6]
    learning_rate: [0.03, 0.05, 0.1]
    subsample: [0.8, 0.9, 1.0]
    colsample_bytree: [0.8, 0.9, 1.0]
    n_estimators: [500, 1000]
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|-------------------|---------------|--------|
| `pickle`/`joblib` for XGBoost model persistence | `Booster.save_model()`/`XGBRegressor.save_model()` native JSON/UBJ | XGBoost has supported this for several major versions; standard practice by 3.x | Version-portable across XGBoost releases; verified round-trip in this session preserves predictions exactly |
| One-hot encoding categorical features for GBTs | `enable_categorical=True` native categorical splits | XGBoost 1.6+ (stable/GA well before 3.x) | Avoids column explosion for `store`(10)/`item`(50); requires the fixed-dtype discipline documented in Pitfall 2 |

**Deprecated/outdated:** None specific to this phase beyond what STACK.md already documents (e.g., `pandas==3.0.4` yanked — irrelevant here since the project already pins `3.0.3`).

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|----------------|
| A1 | xgboost/scikit-learn "age" and "downloads" figures in the Package Legitimacy Audit table are approximate/well-known-project claims, not pulled from a live PyPI stats API in this session | Package Legitimacy Audit | Low — both packages are extremely well-established; slopcheck's own `[OK]` verdict plus direct successful installation/execution is the stronger evidence, this is a secondary descriptive detail |
| A2 | The ~12s single-fit / ~30% WAPE-improvement numbers reflect one un-tuned parameter set on one machine; they are directional feasibility evidence, not the final tuned result the phase must reproduce exactly | Summary, Pitfall 4 | Low — if the actual `RandomizedSearchCV`-tuned result differs meaningfully, that's expected (tuning should improve on this baseline single-fit number, not underperform it); flagged so the planner doesn't treat 30% as a hard target |
| A3 | `n_iter=12` for `RandomizedSearchCV` in the config example is a reasonable "light tuning" default, sized off the single-fit ~12s benchmark (12 × 3 folds ≈ 36 fits ≈ 4-8 min) rather than an exhaustively rebenchmarked full search | Code Examples (config) | Low — planner/implementer can adjust `n_iter` up or down within the "light tuning" budget; not a correctness issue, only a runtime-tuning knob |

## Open Questions

1. **Does D-04's "lag-7 is the stronger, official headline baseline" assumption hold given this session's real numbers?**
   - What we know: Validation-block WAPE measured directly in this session: lag_7 = 0.1373, lag_364 = 0.1356 — lag_364 is marginally *stronger* (lower WAPE) than lag_7 on this dataset, contradicting CONTEXT D-04's framing ("lag-7 ... is the official headline baseline ... Using the stronger weekly naive as the headline preempts the 'why not the weekly naive?' reviewer question").
   - What's unclear: The margin is small (0.1373 vs 0.1356, ~1.2% relative difference) and this was measured with a throwaway script, not the phase's actual implemented baseline code — worth re-confirming once `baseline.py` is implemented, but the direction (lag_364 ≥ lag_7 in strength) is unlikely to flip.
   - Recommendation: This does not block planning — D-04 is a locked user decision (lag_7 as headline) and should be honored as-is; a small note is warranted in the eventual README/report ("we also considered the yearly-naive baseline, which performed comparably") rather than re-opening the locked decision. Flag for the user only if the executed D-05 gate reproduces this near-tie, since it affects how confidently the "stronger weekly naive" framing can be stated.

2. **Should Phase 2 itself write `predictions.parquet`/interim prediction artifacts, or only trained model files?**
   - What we know: CONTEXT.md's "Integration Points" states Phase 3 consumes "serialized `model.json`, holdout predictions (both models), and the WAPE/RMSE metrics helper." MODL-03's success criterion only requires that both models *can be* evaluated on identical holdout rows, not that Phase 2 must produce the final polished `predictions.parquet` (that's EVAL-04, explicitly Phase 3's requirement).
   - What's unclear: Whether the planner should have Phase 2 tasks write an intermediate/lightweight prediction artifact (e.g., a Phase-2-scoped parquet with `date, store, item, actual, baseline_pred, xgboost_pred` for the holdout) or leave that entirely to Phase 3's orchestration, with Phase 2 only proving MODL-03 via test assertions.
   - Recommendation: Lean toward Phase 2 producing a lightweight holdout-predictions artifact (even if not the final polished one) — it's the natural proof that MODL-03 is satisfied and gives Phase 3 a concrete head start, at low additional cost since the prediction-generation code already exists for the D-05 gate. Final call is the planner's, per CONTEXT's "Module layout... exact key naming/file locations is Claude's call."

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|-------------|-----------|---------|----------|
| xgboost | MODL-02, MODL-04 | ✓ (installed during this research session) | 3.3.0 | — |
| scikit-learn | MODL-02 (`TimeSeriesSplit`, `RandomizedSearchCV`) | ✓ (installed during this research session) | 1.9.0 | — |
| pandas | All feature/DataFrame ops (reused from Phase 1) | ✓ | 3.0.3 | — |
| Real Kaggle dataset (`data/raw/train.csv`) | End-to-end pipeline runs referenced in this research | ✓ | 913,000 rows, 2013-01-01 to 2017-12-31, verified dense (exactly 500 rows/date, 500 store-item combos) | — |
| `data/interim/`, `data/processed/features.parquet` | Model training input | ✗ (directories/files not yet materialized on disk — Phase 1's `run()` wrappers were never invoked against the real CSV; verified via `ls`) | — | Phase 2's first task must invoke `clean.run(cfg)` and `build_features.run(cfg)` (or equivalent) against the real data before any model code can execute against real artifacts. Both stages were run as pure functions in this research session and completed in under 2 seconds combined — not a timeline risk, just a missing step to include in the plan. |

**Missing dependencies with no fallback:**
- None. xgboost/scikit-learn are now installed locally; the real interim/processed data files need one pipeline invocation (not a missing tool, a missing execution step).

**Missing dependencies with fallback:**
- None applicable — `xgboost`/`scikit-learn` are hard requirements per CLAUDE.md's locked stack, with no viable fallback library (per STACK.md's "Alternatives Considered," LightGBM is a documented alternative but was explicitly rejected in favor of XGBoost's name recognition for the resume-facing use case).

**Action item for the planner:** Add `xgboost==3.3.0` and `scikit-learn==1.9.0` to `pyproject.toml` `[project.dependencies]` and `requirements.txt` as a Phase 2 task — they are currently absent from both files despite being the phase's core technology.

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|--------------------|
| MODL-01 | Seasonal-naive baseline produces forecasts for every (store, item) series | Pattern 1 (reuse `add_lag_features` for `lag_7`/`lag_364`); verified 0 NaN values for `lag_364` across the full validation block, confirming the yearly lookback is always defined by the time any evaluation window starts |
| MODL-02 | XGBoost model trains with walk-forward validation (`TimeSeriesSplit`), light tuning only | Pattern 3 (row-based `test_size` derivation, verified exact fold boundaries on real 638,500-row pool), Pattern 4 (verified `RandomizedSearchCV` + fixed `eval_set` fit-param works around the early-stopping `ValueError`); real single-fit benchmark (12.1s) supports "light tuning" feasibility within the 2-week budget |
| MODL-03 | Baseline and XGBoost evaluated on identical holdout rows/dates | Both baseline lags (`lag_7`, `lag_364`) and XGBoost's feature matrix are fully defined for 100% of holdout rows (holdout starts Oct 2017, dataset starts 2013 — well past any lag ramp-up window); no row-count mismatch risk identified |
| MODL-04 | XGBoost model serialized with native `save_model()` JSON (not pickle) and reloads correctly | Directly verified in this session: `save_model("model.json")` → `load_model()` → predictions match exactly (`np.allclose`); Pitfall 2 documents the one real risk (categorical dtype must be reapplied post-reload, not a save/load bug itself) |

</phase_requirements>

## Sources

### Primary (HIGH confidence — directly executed in this research session against the real installed libraries and real project dataset)
- Direct execution: `xgboost==3.3.0` API surface (`XGBRegressor`, `enable_categorical`, `early_stopping_rounds`, `save_model`/`load_model`) — confirmed via live fit/predict/save/reload tests in this session
- Direct execution: `sklearn==1.9.0` `TimeSeriesSplit`, `RandomizedSearchCV`, `root_mean_squared_error` — confirmed via live tests in this session, including the reproduced `eval_set` `ValueError` and its fix
- Direct execution against `C:\embed\retail-demand-forecasting\data\raw\train.csv` (real 913,000-row Kaggle dataset) via the project's own `clean()`/`build_features()`/`train_val_holdout_split()` functions — row counts, panel density, WAPE numbers, and fit timing all measured directly
- `pip index versions xgboost` / `pip index versions scikit-learn` — confirmed 3.3.0/1.9.0 are current on PyPI
- `slopcheck install xgboost scikit-learn` — both `[OK]`

### Secondary (MEDIUM confidence — carried forward from Phase 1's already-vetted research)
- `.planning/research/STACK.md` — XGBoost 3.3.0/scikit-learn 1.9.0 pins, `save_model()` mandate, `RandomizedSearchCV(cv=TimeSeriesSplit)` light-tuning guidance (originally sourced from PyPI/official docs, 2026-07-15)
- `.planning/research/PITFALLS.md` — Pitfall 5 (weak/mismatched baseline), Pitfall 2 (temporal split discipline), Pitfall 4 (MAPE/WAPE zero-demand handling)
- `.planning/research/ARCHITECTURE.md` — stage-as-pure-function pattern, `models/` artifact directory convention, Pattern 3 (single split owner)

### Tertiary (LOW confidence)
- None — this research prioritized direct execution over secondary sources given the availability of the real codebase and dataset.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — versions re-verified against live PyPI this session, packages installed and exercised directly, not just documentation-checked
- Architecture: HIGH — all four patterns and all four pitfalls were directly reproduced/verified against the real code and real data in this session, not inferred from documentation alone
- Pitfalls: HIGH — pitfalls 1-3 are reproduced bugs with confirmed fixes (not theoretical); pitfall 4 is empirically measured against real validation data

**Research date:** 2026-07-17
**Valid until:** 30 days (stable ecosystem; xgboost/scikit-learn/pandas versions already pinned project-wide, low churn risk within the 2-week project timeline)
