# Architecture Research

**Domain:** Batch ML forecasting pipeline (portfolio project) — Kaggle retail sales data → feature engineering → seasonal-naive baseline vs XGBoost → evaluation report → Streamlit dashboard
**Researched:** 2026-07-15
**Confidence:** HIGH (structure/patterns corroborated by Cookiecutter Data Science, scikit-learn docs, Streamlit official docs/forums, and general ML-pipeline literature); MEDIUM on exact Streamlit Community Cloud current limits (multiple secondary sources agree, no single canonical 2026 page checked directly)

## Standard Architecture

### System Overview

This is not a client/server web app — it is a **batch pipeline that produces artifacts**, plus a **thin read-only dashboard** that consumes those artifacts. The two halves run on different schedules and must be architected as decoupled producer/consumer, not as one intertwined program.

```
┌───────────────────────────────────────────────────────────────────────────┐
│                        BATCH PIPELINE (run locally / in CI on demand)      │
├───────────────────────────────────────────────────────────────────────────┤
│  ┌────────┐   ┌────────┐   ┌──────────┐   ┌──────────┐   ┌────────────┐   │
│  │ Ingest │→  │ Clean  │→  │ Features │→  │  Train   │→  │  Evaluate  │   │
│  │(Kaggle │   │(schema,│   │(lags,    │   │(baseline │   │(metrics,   │   │
│  │  API)  │   │ dedupe)│   │ rolling, │   │ + XGBoost│   │ plots,     │   │
│  │        │   │        │   │ calendar)│   │ + TS-CV) │   │ predictions)│  │
│  └────────┘   └────────┘   └──────────┘   └──────────┘   └────────────┘   │
│       │            │             │              │               │         │
├───────┴────────────┴─────────────┴──────────────┴───────────────┴─────────┤
│                          ARTIFACT LAYER (files, not services)              │
│  data/raw → data/interim → data/processed/{features,predictions}.parquet  │
│  models/{baseline.json, xgboost.json}   reports/{metrics.json, figures/}  │
└───────────────────────────────────────────┬───────────────────────────────┘
                                              │ committed to git (small, static)
                                              ▼
┌───────────────────────────────────────────────────────────────────────────┐
│                    STREAMLIT DASHBOARD (deployed, read-only)               │
│  ┌─────────────────────────────────────────────────────────────────────┐  │
│  │  app.py: st.cache_data loads predictions.parquet + metrics.json     │  │
│  │  → store/item filter widgets → actual vs. predicted chart → KPIs    │  │
│  └─────────────────────────────────────────────────────────────────────┘  │
└───────────────────────────────────────────────────────────────────────────┘
```

The critical architectural fact: **Streamlit Community Cloud does not execute your pipeline.** It clones the repo, runs `pip install -r requirements.txt`, and starts `streamlit run app.py`. There is no ingestion/training step at deploy time. This means the pipeline's output artifacts (processed predictions, trained model metadata, metrics) must already exist as **committed files in the repo** — the dashboard cannot regenerate them on the fly. This single fact drives most of the structural decisions below.

### Component Responsibilities

| Component | Responsibility | Typical Implementation |
|-----------|----------------|-------------------------|
| Ingest | Fetch raw Kaggle CSV, validate expected schema/row count | `kaggle` CLI/API or documented manual download into `data/raw/` (gitignored) |
| Clean | Parse dates, enforce dtypes, dedupe, fill/flag gaps in the store-item-date grid | Pure function: raw DataFrame → clean DataFrame, then a thin I/O wrapper writes `data/interim/*.parquet` |
| Features | Lag features, rolling means/std, calendar features (dow, month, holiday), target definition | Pure function: clean DataFrame → feature DataFrame; also performs the **chronological** train/test split |
| Train (baseline) | Seasonal-naive forecast (predict same period last year/week) | Pure function, no fitting required beyond storing the seasonal lookup |
| Train (XGBoost) | Fit gradient-boosted trees with time-series CV for light hyperparameter selection | `xgboost.XGBRegressor` + `sklearn.model_selection.TimeSeriesSplit`; serialize with `model.save_model()` (JSON/UBJ, not pickle) |
| Evaluate | Score both models on the same held-out chronological test window; compute RMSE/MAE/MAPE; write `predictions.parquet` (actual + both predictions, keyed by store/item/date) and `metrics.json` | Pure scoring function + a plotting module for error-analysis figures |
| CLI orchestrator | Wire ingest→clean→features→train→evaluate into one command; allow running individual stages | `typer` or `argparse`, one `src/<pkg>/cli.py` |
| Dashboard | Read-only consumer: load `predictions.parquet` + `metrics.json`, filter by store/item, render actual-vs-predicted chart + headline metric | `app.py` at repo root using `st.cache_data` |

## Recommended Project Structure

```
retail-demand-forecasting/
├── .github/
│   └── workflows/
│       └── ci.yml                 # ruff + pytest on push/PR (uses fixtures, not real data)
├── data/
│   ├── raw/                       # gitignored — Kaggle CSV lands here via ingest stage
│   ├── interim/                   # gitignored — cleaned parquet, regenerable
│   └── processed/                 # TRACKED — features.parquet + predictions.parquet
│                                   # (dashboard depends on this existing in the repo)
├── models/                        # TRACKED — small serialized artifacts
│   ├── baseline_params.json       # e.g. seasonal lookback config, not a "model" per se
│   └── xgboost_model.json         # XGBoost native JSON format (small, portable)
├── reports/
│   ├── figures/                   # TRACKED — PNG error-analysis plots for README/report
│   └── metrics.json               # TRACKED — RMSE/MAE/MAPE per model, headline % improvement
├── src/
│   └── forecasting/                # installable package (import target for tests + app.py)
│       ├── __init__.py
│       ├── config.py                # single source of truth: paths, date cutoffs, store/item lists
│       ├── data/
│       │   ├── ingest.py            # Kaggle fetch + raw schema validation
│       │   └── clean.py             # raw → interim (pure function + I/O wrapper)
│       ├── features/
│       │   └── build_features.py    # interim → processed; owns the chronological split
│       ├── models/
│       │   ├── baseline.py          # seasonal-naive
│       │   └── xgboost_model.py     # fit + TimeSeriesSplit CV + save
│       ├── evaluation/
│       │   ├── metrics.py           # RMSE/MAE/MAPE functions (pure, unit-testable)
│       │   └── evaluate.py          # orchestrates scoring, writes metrics.json + predictions.parquet
│       └── cli.py                   # `python -m forecasting.cli run-all` (and per-stage subcommands)
├── app.py                          # Streamlit entrypoint — Streamlit Cloud requires this at root
├── notebooks/                      # exploratory EDA only — numbered, never imported by src/
├── tests/
│   ├── conftest.py                  # small synthetic fixture DataFrames (no Kaggle data needed)
│   ├── test_clean.py
│   ├── test_build_features.py
│   ├── test_baseline.py
│   ├── test_xgboost_model.py
│   └── test_metrics.py
├── pyproject.toml                   # package metadata, ruff config, pytest config
├── requirements.txt                 # pinned versions — Streamlit Cloud installs from this
├── .pre-commit-config.yaml
├── .gitignore                       # data/raw/, data/interim/, .venv, __pycache__, kaggle.json
└── README.md                        # headline metric + reproduce steps + CI badge + demo link
```

### Structure Rationale

- **`src/forecasting/` as an installable package (not loose scripts):** enables `pytest` to import stage functions directly and lets `app.py` reuse the same `config.py` and evaluation utilities without path hacks. Matches the Cookiecutter Data Science v2 convention of a `src/<package>/` layout with `data/`, `features/`, `models/` submodules, adapted here with an added `evaluation/` submodule since this project's differentiator is the baseline-vs-model comparison, not just training.
- **`data/raw/` and `data/interim/` gitignored; `data/processed/` tracked:** raw is Kaggle-licensed (redistribution is generally restricted by Kaggle's terms) and regenerable from the ingest stage, so it stays out of git. `data/processed/predictions.parquet` is small, derived, and is a hard dependency of the deployed dashboard — it must be committed since Streamlit Cloud never runs the pipeline itself.
- **`models/` tracked, using native JSON serialization, not pickle:** XGBoost's `save_model()`/`load_model()` JSON format is stable across library versions and avoids the classic pickle-version-mismatch failure between the environment that trained the model and Streamlit Cloud's install. Files are tiny (KBs–low MBs) for this dataset size, so no Git LFS is needed.
- **`notebooks/` kept separate and intentionally not imported:** used for exploration/EDA only. Every requirement that has a test attached to it ("unit tests on pipeline functions") demands the logic live in importable, testable modules — a notebook cannot be unit tested. This is the single most important structural decision for satisfying the "engineer, not notebook" positioning of the project.
- **`app.py` at repo root, separate from `src/`:** Streamlit Community Cloud's deploy flow expects a discoverable entrypoint file at (or near) the repo root; keeping pipeline logic in `src/forecasting/` and importing from it in `app.py` keeps the dashboard thin (rendering + caching only) while reusing config and metric-formatting helpers.
- **`tests/` mirrors `src/forecasting/` with synthetic fixtures, not real Kaggle data:** CI cannot depend on Kaggle credentials or a multi-hundred-thousand-row download; fixtures make tests fast and make CI genuinely runnable on every push, which is what makes the CI badge meaningful.

## Architectural Patterns

### Pattern 1: Stage-as-pure-function, CLI-as-thin-I/O-wrapper

**What:** Every pipeline stage exposes a pure function that takes DataFrame(s)/config in and returns DataFrame(s)/model objects out, with zero disk I/O inside the function. A thin CLI command (or orchestrator call) does the reading/writing around it.
**When to use:** Always, for every stage in this pipeline — it's what makes "unit tests on pipeline functions" (an explicit requirement) actually tractable.
**Trade-offs:** Slightly more boilerplate (separate `build_features(df, config) -> df` from `run_build_features(input_path, output_path)`), but tests become trivial: build a 20-row synthetic DataFrame, call the pure function, assert on output shape/values — no temp files, no mocking.

**Example:**
```python
# src/forecasting/features/build_features.py
def build_features(df: pd.DataFrame, cfg: Config) -> pd.DataFrame:
    """Pure: clean sales df -> feature df. No I/O."""
    df = add_lag_features(df, lags=cfg.lag_days)
    df = add_rolling_features(df, windows=cfg.rolling_windows)
    df = add_calendar_features(df)
    return df

def run(cfg: Config) -> None:
    """I/O wrapper called by the CLI."""
    df = pd.read_parquet(cfg.interim_path)
    out = build_features(df, cfg)
    out.to_parquet(cfg.processed_features_path)
```

### Pattern 2: Precomputed batch predictions consumed by the dashboard (no live inference)

**What:** During the pipeline's evaluate stage, generate predictions for **every** store-item combination across the entire held-out test window and persist them (`predictions.parquet`: `date, store, item, actual, baseline_pred, xgboost_pred`). The Streamlit app only filters and plots this table — it never loads the XGBoost model or runs `.predict()`.
**When to use:** Any dashboard whose filtering surface (store × item) is small/finite and knowable at pipeline-build time — exactly this project's case (10 stores × 50 items or similar for the Walmart fallback).
**Trade-offs:** Loses the ability to forecast genuinely novel/future dates on demand from the deployed app. Gains: no model-loading/version-skew risk in production, near-instant dashboard interactions (filter a DataFrame vs. run inference), and a hard ceiling on Streamlit Cloud's 1GB memory limit is trivially respected since only a small parquet file is ever in memory.

### Pattern 3: Chronological split owned by one place, reused everywhere

**What:** A single function (e.g., `train_test_split_by_date(df, cutoff)` in `config.py` or `features/build_features.py`) is the only place that decides "before cutoff = train, after cutoff = test." Both the baseline and XGBoost training code call it, and the evaluation stage re-derives the same split rather than trusting pre-split files that could drift out of sync.
**When to use:** Any time-series comparison whose entire credibility rests on a leakage-free split — this project's headline claim (XGBoost's % improvement over baseline) is worthless if the split logic diverges between models.
**Trade-offs:** None significant; this is nearly free discipline. The alternative (each model script re-implementing its own cutoff logic) is the classic way time-series leakage bugs creep in.

## Data Flow

### Pipeline (batch, run on demand / in CI-triggered job, not per-request)

```
Kaggle dataset (CSV)
    ↓ ingest.py (kaggle API / manual download)
data/raw/*.csv                                   [gitignored]
    ↓ clean.py (dtypes, dedupe, gap handling)
data/interim/sales_clean.parquet                 [gitignored]
    ↓ build_features.py (lags, rolling stats, calendar feats, chronological split)
data/processed/features_train.parquet            [tracked — small]
data/processed/features_test.parquet              [tracked — small]
    ↓ baseline.py                    ↓ xgboost_model.py (fit + TimeSeriesSplit CV)
models/baseline_params.json          models/xgboost_model.json   [both tracked]
    ↓                                 ↓
    └───────────────┬─────────────────┘
                     ↓ evaluate.py (score both on same test set)
reports/metrics.json                              [tracked]
reports/figures/*.png                              [tracked]
data/processed/predictions.parquet                 [tracked]
```

### Dashboard (deployed, per-session, read-only)

```
Streamlit Cloud container starts
    ↓ pip install -r requirements.txt
app.py runs
    ↓ st.cache_data: pd.read_parquet("data/processed/predictions.parquet")
    ↓ st.cache_data: json.load("reports/metrics.json")
User selects store/item filters (sidebar widgets)
    ↓ filter cached DataFrame in memory (no disk I/O per interaction)
Render: actual vs. predicted line chart, headline RMSE/MAE/MAPE, % improvement vs. baseline
```

### Key Data Flows

1. **Pipeline → repo (git commit), not pipeline → runtime service.** The handoff between "training" and "serving" is a `git commit` of small parquet/JSON files, not an API call or shared database. This is the correct architecture for a static, batch, single-owner dataset — do not over-engineer a model-serving API for this project.
2. **CI never runs the real pipeline against Kaggle data.** CI's job is unit tests (pure functions against fixtures) + lint. The actual pipeline run producing the committed artifacts happens locally (or as a separate, manually-triggered step), because Kaggle credentials and full-dataset runtime don't belong in the fast, always-green CI loop that badges the README.

## Scaling Considerations

This project is single-tenant and the "scale" axis is dataset size / artifact size, not concurrent users.

| Scale | Architecture Adjustments |
|-------|---------------------------|
| Store Item Demand dataset (10 stores × 50 items × 5 yrs ≈ 913K rows) | Current design as-is: pandas in-memory throughout, parquet artifacts a few MB, XGBoost JSON model well under 5MB. No changes needed. |
| Walmart Recruiting fallback (45 stores × ~99 depts × ~2.5 yrs, wider feature set incl. markdowns/holidays) | Still comfortably in-memory; may want `category` dtypes for store/dept and to confirm `predictions.parquet` stays small enough to keep tracked in git (should still be low single-digit MB). |
| Hypothetical multi-region/multi-year extension beyond either dataset | Would be the point to swap `pandas` for `polars`/DuckDB for the pipeline stages and to switch the dashboard from "load full predictions.parquet" to "query a local DuckDB file with filter pushdown" — out of scope for this project, but worth noting as the natural next architectural step if scope grew. |

### Scaling Priorities

1. **First (and only realistic) bottleneck:** Streamlit Community Cloud's 1GB memory guarantee, if the dashboard ever loaded the raw dataset or the trained model for live inference instead of precomputed predictions. Mitigated entirely by Pattern 2 (precomputed predictions) — at this dataset's scale, memory is not actually at risk, but the pattern is what keeps it that way even if scope grows.
2. **Second, minor:** GitHub repo size / file-count limits if figures or the processed parquet balloon. At this dataset size this will not be hit; worth a passing README note (`git lfs` is explicitly out of scope per project constraints) rather than a real design concern.

## Anti-Patterns

### Anti-Pattern 1: Logic trapped in notebooks

**What people do:** Do all cleaning/feature engineering/model fitting in a single exploratory notebook, then try to "productionize" by copy-pasting cells into scripts later (or never).
**Why it's wrong:** Notebook cells aren't independently unit-testable, aren't linted the same way, and encourage hidden execution-order state. This directly conflicts with the project's explicit "unit tests on pipeline functions" and "CI badge" requirements.
**Do this instead:** Use notebooks only for one-off EDA/exploration; the moment logic needs to run in the pipeline or be tested, move it into `src/forecasting/...` as a pure function, and iterate by re-running the CLI stage, not the notebook.

### Anti-Pattern 2: Live retraining / live model inference inside the deployed Streamlit app

**What people do:** Load the raw CSV and/or refit the model inside `app.py` on every session (very common in tutorial-grade Streamlit ML demos).
**Why it's wrong:** Slow cold starts on every viewer's first load, non-deterministic behavior if retraining involves randomness, risk of exceeding the free tier's memory ceiling, and it silently reintroduces train/test leakage risk far from the code that's supposed to guard against it.
**Do this instead:** Pipeline computes and commits `predictions.parquet` + `metrics.json` once; the dashboard only reads and filters them (Pattern 2 above).

### Anti-Pattern 3: Non-chronological (random) train/test split for time series

**What people do:** Use `sklearn.model_selection.train_test_split` with `shuffle=True` (or default) on time-ordered rows, because it's the reflexive default for tabular ML.
**Why it's wrong:** Leaks future information into training (e.g., a lag feature computed from a "past" row that was actually shuffled to be adjacent to a "future" target), inflating XGBoost's apparent accuracy and invalidating the headline "% improvement over baseline" claim — which is the entire point of this portfolio project.
**Do this instead:** Always split by a date cutoff; use `sklearn.model_selection.TimeSeriesSplit` (expanding-window, walk-forward) for any cross-validation during hyperparameter selection, and a single fixed chronological holdout for the final reported metric. Optionally introduce a gap between train end and test start to mimic a real forecast lead time.

### Anti-Pattern 4: Committing raw Kaggle data or pickling models across environments

**What people do:** `git add data/raw/*.csv` for convenience, and/or use `pickle.dump(model, ...)` to save XGBoost models.
**Why it's wrong:** Kaggle datasets typically restrict redistribution, and committing raw CSVs bloats the repo and risks ToS violations; pickled sklearn/XGBoost objects are version-sensitive and can fail to load if Streamlit Cloud installs a different XGBoost/sklearn version than the training environment.
**Do this instead:** Gitignore `data/raw/`, fetch via Kaggle API or documented manual steps, and pin `requirements.txt` versions; serialize the XGBoost model with its native `save_model()`/`load_model()` JSON format instead of pickle.

## Integration Points

### External Services

| Service | Integration Pattern | Notes |
|---------|----------------------|-------|
| Kaggle (dataset source) | `kaggle` Python package/CLI using a `kaggle.json` API token (or documented manual download as a fallback) | Credentials never committed; ingestion is a local/manual step, not something CI or Streamlit Cloud performs |
| GitHub Actions (CI) | Workflow triggered on push/PR: install deps, `ruff check`, `pytest` against fixture data | Do not attempt to run the full pipeline (Kaggle auth + full-dataset runtime) in CI — keep CI fast and always-green for the README badge |
| Streamlit Community Cloud | Connects to the public GitHub repo, installs `requirements.txt`, runs `app.py` | No pipeline execution step exists at deploy time — all consumed artifacts (`data/processed/predictions.parquet`, `models/*.json`, `reports/metrics.json`) must already be committed; 1GB memory guarantee per app on the free tier; repo must be public for the free tier |

### Internal Boundaries

| Boundary | Communication | Notes |
|----------|----------------|-------|
| Pipeline stages ↔ each other | Files (parquet/JSON) on disk, read/write via `config.py` paths | No in-memory hand-off between CLI invocations of separate stages; each stage is independently re-runnable given its input file exists |
| CLI orchestrator ↔ stage modules | Direct Python function calls (`from forecasting.features.build_features import run`) | The orchestrator is glue only — it should contain no business logic itself |
| `app.py` ↔ `src/forecasting/` | Direct imports for shared config/formatting/metric-label helpers only; **not** for model loading or feature computation | Keeps the dashboard's runtime dependency surface small and avoids accidentally pulling training-time-only dependencies (e.g., `xgboost`) into the deploy if precomputed predictions make that avoidable — if `xgboost` is still needed for e.g. loading a model to display feature importances, that's an intentional exception, not accidental coupling |
| `tests/` ↔ `src/forecasting/` | Standard Python imports against the installed package (`pip install -e .`) | Requires `pyproject.toml` packaging metadata even for a portfolio-scale project, so `pytest` and `app.py` resolve imports identically |

## Sources

- [Cookiecutter Data Science (DrivenData)](https://cookiecutter-data-science.drivendata.org/) — HIGH confidence, official template docs for `src/` layout with `data/`, `features/`, `models/` submodules
- [scikit-learn TimeSeriesSplit documentation](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html) — HIGH confidence, official docs confirming expanding-window walk-forward semantics
- [XGBoosting.com: Evaluate Model for Time Series using TimeSeriesSplit / Walk-Forward Validation](https://xgboosting.com/xgboost-evaluate-model-for-time-series-using-timeseriessplit/) — MEDIUM confidence, third-party but consistent with sklearn's own guidance
- [Streamlit official docs: "This app has gone over its resource limits"](https://docs.streamlit.io/knowledge-base/deploy/resource-limits) — HIGH confidence, official Streamlit documentation on Community Cloud resource limits
- [Streamlit forum discussions on 1GB memory guarantee and free-tier app limits](https://discuss.streamlit.io/t/increase-streamlit-cloud-1gb-resources/34411) — MEDIUM confidence, community-sourced but corroborated across multiple threads
- General ML pipeline literature (ingest/clean/features/train/evaluate staging, artifact-based handoff) — MEDIUM confidence, consistent pattern across multiple independent sources (GeeksforGeeks, Dagster ML pipeline guide, ml-ops.org)

---
*Architecture research for: Batch ML forecasting pipeline + Streamlit dashboard (portfolio project)*
*Researched: 2026-07-15*
