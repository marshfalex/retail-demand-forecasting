# Roadmap: Retail Demand Forecasting

## Overview

The project moves in strict pipeline dependency order: first a clean, leakage-safe data and feature foundation, then two comparable forecasting models under proper time-series validation, then an automated evaluation report backed by tests and CI, and finally a read-only Streamlit dashboard — deployed live and documented — that turns the pipeline's artifacts into a recruiter-legible headline result.

## Phases

**Phase Numbering:**

- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [x] **Phase 1: Scaffold, Data Ingestion & Feature Engineering** - Raw Kaggle data becomes a typed, leakage-tested, feature-engineered foundation inside a linted, pre-commit-enforced package (completed 2026-07-16)
- [x] **Phase 2: Baseline & XGBoost Models with Walk-Forward Validation** - A seasonal-naive baseline and an XGBoost model are trained and scored identically under leakage-safe temporal CV (completed 2026-07-18)
- [x] **Phase 3: Evaluation Report, Testing & CI** - One command runs the full pipeline end-to-end, producing a tested, CI-verified evaluation report with artifacts sized for the dashboard (completed 2026-07-19)
- [x] **Phase 4: Dashboard, Deployment & Documentation** - A recruiter can open a live, filterable dashboard and a README that states the headline result and how to reproduce it (completed 2026-07-20)

## Phase Details

### Phase 1: Scaffold, Data Ingestion & Feature Engineering

**Goal**: Users have a reproducible, leakage-safe data foundation — raw Kaggle data becomes cleaned, typed, feature-engineered data ready for modeling, inside a package with lint/format hygiene enforced from day one.
**Depends on**: Nothing (first phase)
**Requirements**: DATA-01, DATA-02, FEAT-01, FEAT-02, FEAT-03, REPO-04
**Success Criteria** (what must be TRUE):

  1. Running one documented command fetches the raw Kaggle Store Item Demand dataset locally (with `kaggle.json` and raw/interim data gitignored) and produces a schema-validated, typed interim parquet file.
  2. Feature engineering produces calendar, lag (1/7/14/28/365), and rolling-window features computed per `(store, item)` group with shift-before-rolling, and unit tests on synthetic fixtures prove no cross-series or future leakage.
  3. A single chronological split function owns train/validation/holdout cutoffs and is the only place those cutoffs are defined, ready for reuse by every later model stage.
  4. Code in the repo passes ruff lint/format checks automatically via a configured pre-commit hook.

**Plans**: 5 plans
Plans:
**Wave 1**

- [x] 01-01-PLAN.md — Scaffold package, config.yaml + typed loader, ruff/pre-commit hygiene (REPO-04)

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 01-02-PLAN.md — Kaggle data ingestion + one-time setup checkpoint (DATA-01)
- [x] 01-04-PLAN.md — Feature builder (calendar/lag/rolling) + chronological split (FEAT-01, FEAT-02)

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 01-03-PLAN.md — pandera schema + clean stage to typed interim parquet (DATA-02)
- [x] 01-05-PLAN.md — Synthetic-fixture leakage & split tests (FEAT-03)

### Phase 2: Baseline & XGBoost Models with Walk-Forward Validation

**Goal**: Users can train and honestly compare two forecasting models under identical, leakage-safe validation, producing a defensible headline "% improvement" number.
**Depends on**: Phase 1
**Requirements**: MODL-01, MODL-02, MODL-03, MODL-04
**Success Criteria** (what must be TRUE):

  1. The seasonal-naive baseline produces a forecast for every `(store, item)` series.
  2. The XGBoost model trains using walk-forward validation (`TimeSeriesSplit`) with light tuning only, reusing the Phase 1 split function.
  3. Baseline and XGBoost are evaluated on identical holdout rows/dates, so any accuracy difference is attributable to the model, not the evaluation protocol.
  4. The trained XGBoost model is serialized with native `save_model()` JSON (not pickle) and reloads correctly.

**Plans**: 4 plans
Plans:
**Wave 1**

- [x] 02-01-PLAN.md — Add xgboost/scikit-learn deps, extend Config + config.yaml (cv/model/artifacts), WAPE+RMSE metrics helper, shared package skeletons + long fixture (MODL-02, MODL-03)

**Wave 2** *(blocked on Wave 1 completion; 02-02 and 02-03 run in parallel)*

- [x] 02-02-PLAN.md — Seasonal-naive baseline: lag_7 (headline) + lag_364 (secondary) on interim data + tests (MODL-01)
- [x] 02-03-PLAN.md — XGBoost: fixed-categorical prep, TimeSeriesSplit walk-forward CV, RandomizedSearchCV light tuning, native JSON save/load + tests (MODL-02, MODL-04)

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 02-04-PLAN.md — Orchestration: materialize data, D-05 validation gate, identical-row holdout scoring + predictions artifact + tests (MODL-03)

### Phase 3: Evaluation Report, Testing & CI

**Goal**: Users get a trustworthy, one-command, automatically-tested pipeline that produces a complete evaluation report and small, git/dashboard-friendly artifacts.
**Depends on**: Phase 2
**Requirements**: EVAL-01, EVAL-02, EVAL-03, EVAL-04, REPO-01, REPO-02, REPO-03
**Success Criteria** (what must be TRUE):

  1. Running a single CLI command executes the full pipeline — raw data to trained models to report artifacts — with no manual steps in between.
  2. The evaluation report shows RMSE, MAE, WAPE, and floor-guarded MAPE for both models on the holdout, plus error-analysis plots (residuals, error by segment, worst-performing series) and an XGBoost feature-importance plot.
  3. The pipeline writes `predictions.parquet` and `metrics.json` artifacts sized appropriately for committing to git and loading in the dashboard.
  4. A pytest suite covering pipeline functions runs against synthetic fixtures (no Kaggle data needed) and passes automatically in GitHub Actions CI (ruff + pytest) on every push, with the result shown via a README badge.

**Plans**: 5 plans
Plans:
**Wave 1**

- [x] 03-01-PLAN.md — Add matplotlib/seaborn deps, extend Config + config.yaml (reports paths, MAPE floor), add mae()/mape_floor_guarded() metrics + tests (EVAL-01)
- [x] 03-02-PLAN.md — Migrate score_holdout to the D-04 wide predictions.parquet contract + column-lock tests (EVAL-04)

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 03-03-PLAN.md — report.py: metrics.json (RMSE/MAE/WAPE/floor-MAPE for all models) + four PNG plots + synthetic-fixture tests (EVAL-01, EVAL-02, EVAL-03, EVAL-04, REPO-02)

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 03-04-PLAN.md — render.py evaluation.md + unified Typer cli.py (ingest/features/train/report/run) + __main__.py + console script + tests (REPO-01, EVAL-02, REPO-02)

**Wave 4** *(blocked on Wave 3 completion)*

- [x] 03-05-PLAN.md — GitHub Actions ci.yml (ruff + pytest) + README badge + green-badge human-verify (REPO-03)

### Phase 4: Dashboard, Deployment & Documentation

**Goal**: A recruiter or hiring manager can open a live dashboard and a README, see actual-vs-predicted demand and the headline result, and understand how to reproduce it — with no live inference or retraining risk.
**Depends on**: Phase 3
**Requirements**: DASH-01, DASH-02, DASH-03, DASH-04, DASH-05, DASH-06, DEPL-01, DEPL-02, DOCS-01, DOCS-02, DOCS-03
**Success Criteria** (what must be TRUE):

  1. A user can filter the dashboard by store and item and see an actual-vs-predicted demand chart for the selected series, loaded entirely from precomputed artifacts via `st.cache_data` with no live inference or retraining.
  2. A user sees headline metric cards (RMSE/MAE/WAPE + % improvement over baseline) and can view both the error-by-segment breakdown and the feature-importance plot in-app.
  3. The dashboard runs locally with one command and is deployed to Streamlit Community Cloud at a public URL, with deployed predictions verified to match local output.
  4. The README leads with the problem, the headline % improvement result, the live demo link, and reproduce steps, includes a no-leakage methodology section, and links a screen recording of the working dashboard.

**Plans**: 4 plans
Plans:
**Wave 1**

- [x] 04-01-PLAN.md — Slim requirements.txt (D-01), streamlit/plotly in pyproject, .streamlit theme, commit dashboard artifacts (DASH-06, DEPL-02)

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 04-02-PLAN.md — Standalone app.py dashboard (filter/chart/cards/plots/fingerprint) + tests (DASH-01..06, DEPL-01, DEPL-02)

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 04-03-PLAN.md — Local smoke + push to main, human-verify Streamlit Cloud deploy, fingerprint verify, capture screenshot + recording (DEPL-02)

**Wave 4** *(blocked on Wave 3 completion)*

- [x] 04-04-PLAN.md — Recruiter-first README rewrite: headline + demo link + results table + methodology (DOCS-01, DOCS-02, DOCS-03)

**UI hint**: yes

## Progress

**Execution Order:**
Phases execute in numeric order: 1 → 2 → 3 → 4

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Scaffold, Data Ingestion & Feature Engineering | 5/5 | Complete   | 2026-07-16 |
| 2. Baseline & XGBoost Models with Walk-Forward Validation | 4/4 | Complete   | 2026-07-18 |
| 3. Evaluation Report, Testing & CI | 5/5 | Complete   | 2026-07-19 |
| 4. Dashboard, Deployment & Documentation | 4/4 | Complete   | 2026-07-20 |
