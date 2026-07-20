# Requirements: Retail Demand Forecasting

**Defined:** 2026-07-15
**Core Value:** A recruiter or hiring manager can click a live demo link (or watch a screen recording), see actual-vs-predicted demand working, and read one measurable headline result (XGBoost's % improvement over a seasonal-naive baseline) — all backed by a clean, tested, reproducible GitHub repo.

## v1 Requirements

Requirements for initial release. Each maps to roadmap phases.

### Data Pipeline

- [x] **DATA-01**: User can fetch the Kaggle Store Item Demand dataset via one documented command (one-time Kaggle auth/rule-acceptance documented); `kaggle.json` and raw data are gitignored
- [x] **DATA-02**: Cleaning stage validates schema and converts raw CSV to typed interim parquet

### Feature Engineering

- [x] **FEAT-01**: Pipeline generates calendar, lag (1/7/14/28/365), and rolling-window features computed per (store, item) group with shift-before-rolling
- [x] **FEAT-02**: A single chronological split function owns train/validation/holdout cutoffs and is reused by every model
- [x] **FEAT-03**: Unit tests on synthetic fixtures prove no cross-series or future leakage in feature generation

### Models & Validation

- [x] **MODL-01**: Seasonal-naive baseline produces forecasts for every (store, item) series
- [x] **MODL-02**: XGBoost model trains with walk-forward validation (`TimeSeriesSplit`), light tuning only
- [x] **MODL-03**: Baseline and XGBoost are evaluated on identical holdout rows/dates
- [x] **MODL-04**: XGBoost model serialized with native `save_model()` JSON (not pickle)

### Evaluation & Report

- [x] **EVAL-01**: RMSE, MAE, WAPE, and floor-guarded MAPE computed for both models on the holdout
- [x] **EVAL-02**: Evaluation report includes error-analysis plots (residuals, error by segment, worst-performing series)
- [x] **EVAL-03**: Evaluation report includes XGBoost feature-importance plot
- [x] **EVAL-04**: Pipeline writes `predictions.parquet` + `metrics.json` artifacts sized for git and dashboard consumption

### Dashboard

- [x] **DASH-01**: User can filter by store and item
- [x] **DASH-02**: User sees actual vs. predicted demand chart for the selected series
- [x] **DASH-03**: User sees headline metric cards (RMSE/MAE/WAPE + % improvement over baseline)
- [x] **DASH-04**: User can view error-by-segment (worst stores/items) breakdown
- [x] **DASH-05**: User can view feature importance in-app
- [x] **DASH-06**: Dashboard loads only precomputed artifacts via `st.cache_data` — no live inference or retraining

### Deployment

- [x] **DEPL-01**: Dashboard runs locally with one command
- [x] **DEPL-02**: Dashboard deployed to Streamlit Community Cloud at a public URL, with deployed predictions verified against local output

### Repo Engineering

- [x] **REPO-01**: One-command CLI runs the full pipeline: raw data → trained models → report artifacts
- [x] **REPO-02**: pytest suite covers pipeline functions using synthetic fixtures (CI needs no Kaggle data)
- [x] **REPO-03**: GitHub Actions CI runs ruff + pytest on push; badge on README
- [x] **REPO-04**: ruff + pre-commit configured for lint/format

### Documentation

- [x] **DOCS-01**: README leads with the problem, headline % improvement result, live demo link, and reproduce steps
- [x] **DOCS-02**: README includes a no-leakage methodology section (grouped features + temporal CV)
- [x] **DOCS-03**: Screen recording of the working dashboard linked in README

## v2 Requirements

Deferred to future release. Tracked but not in current roadmap.

### Evaluation & Dashboard

- **EVAL-05**: MASE metric alongside WAPE
- **DASH-07**: Downloadable forecast CSV from the dashboard
- **EVAL-06**: Prediction intervals / uncertainty quantification

### Models

- **MODL-05**: Additional model comparison (LightGBM or Prophet)

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
|---------|--------|
| Docker | Adds setup time against 2-week deadline; unnecessary for a single Streamlit service |
| Deep learning models (LSTM/transformers) | Heavy deps; dilutes the single clean baseline-vs-XGBoost headline |
| Streaming/real-time data ingestion | Dataset is static; batch pipeline tells the story |
| Cloud infra beyond Streamlit Community Cloud | Free tier suffices for a demo; AWS/GCP is overkill |
| Heavy hyperparameter search | The story is the pipeline, not leaderboard chasing |
| In-app retraining / live model inference | Breaches ~1GB Streamlit Cloud ceiling; risks killing the demo while a recruiter watches |
| MAPE as sole/primary metric | Documented trap on zero/low-demand days; WAPE is the headline % metric |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| DATA-01 | Phase 1 | Complete |
| DATA-02 | Phase 1 | Complete |
| FEAT-01 | Phase 1 | Complete |
| FEAT-02 | Phase 1 | Complete |
| FEAT-03 | Phase 1 | Complete |
| REPO-04 | Phase 1 | Complete |
| MODL-01 | Phase 2 | Complete |
| MODL-02 | Phase 2 | Complete |
| MODL-03 | Phase 2 | Complete |
| MODL-04 | Phase 2 | Complete |
| EVAL-01 | Phase 3 | Complete |
| EVAL-02 | Phase 3 | Complete |
| EVAL-03 | Phase 3 | Complete |
| EVAL-04 | Phase 3 | Complete |
| REPO-01 | Phase 3 | Complete |
| REPO-02 | Phase 3 | Complete |
| REPO-03 | Phase 3 | Complete |
| DASH-01 | Phase 4 | Complete |
| DASH-02 | Phase 4 | Complete |
| DASH-03 | Phase 4 | Complete |
| DASH-04 | Phase 4 | Complete |
| DASH-05 | Phase 4 | Complete |
| DASH-06 | Phase 4 | Complete |
| DEPL-01 | Phase 4 | Complete |
| DEPL-02 | Phase 4 | Complete |
| DOCS-01 | Phase 4 | Complete |
| DOCS-02 | Phase 4 | Complete |
| DOCS-03 | Phase 4 | Complete |

**Coverage:**
- v1 requirements: 28 total
- Mapped to phases: 28
- Unmapped: 0 ✓

---
*Requirements defined: 2026-07-15*
*Last updated: 2026-07-15 after roadmap creation*
