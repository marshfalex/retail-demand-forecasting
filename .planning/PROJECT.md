# Retail Demand Forecasting

## What This Is

An end-to-end retail demand forecasting project built as a portfolio/resume piece for AI/ML internship applications in the Twin Cities (Minneapolis–St. Paul) market. It takes a public retail dataset from raw data to a deployed forecasting tool — full pipeline, honest model comparison, and a live Streamlit dashboard — proving the builder can ship a working ML product, not just a notebook.

## Core Value

A recruiter or hiring manager can click a live demo link (or watch a screen recording), see actual-vs-predicted demand working, and read one measurable headline result (XGBoost's % improvement over a seasonal-naive baseline) — all backed by a clean, tested, reproducible GitHub repo.

## Requirements

### Validated

- [x] Data pipeline: clean and feature-engineer the Kaggle Store Item Demand Forecasting Challenge dataset — Validated in Phase 1: Scaffold, Data Ingestion & Feature Engineering (ingest → pandera-validated interim parquet → leakage-tested calendar/lag/rolling features; verified end-to-end on the real 913K-row dataset)
- [x] Linting/formatting: ruff + pre-commit — Validated in Phase 1 (ruff check/format enforced via installed pre-commit hook, pinned v0.15.21)
- [x] Seasonal-naive baseline model (predict same period last year/week) — Validated in Phase 2: lag_7 (headline) + lag_364 (weekday-aligned yearly) lookups covering every (store, item) series with zero NaN
- [x] XGBoost model compared against baseline with proper time-series validation (no leakage; WAPE/RMSE) — Validated in Phase 2: TimeSeriesSplit walk-forward CV + fixed Jul–Sep 2017 validation block, identical-row holdout scoring; headline result: XGBoost improves WAPE 34.7% over the lag_7 seasonal-naive baseline on the 3-month holdout

### Active


- [ ] Evaluation report with error-analysis plots
- [ ] Streamlit dashboard: actual vs. predicted demand with store/item filters
- [ ] Deployed to Streamlit Community Cloud (live URL) in addition to running locally
- [ ] Reproducible pipeline CLI: raw data → trained model → report in one command
- [ ] Unit tests on pipeline functions + GitHub Actions CI with badge on README
- [ ] README stating the measurable result and how to reproduce it

### Out of Scope

- Docker — nice-to-have, adds setup time against a 2-week deadline
- Real-time/streaming data ingestion — dataset is static; batch pipeline tells the story
- Deep learning models (LSTM/transformers) — XGBoost vs. baseline is the honest, explainable comparison; more models dilute the 2-week scope
- Cloud infra beyond Streamlit Community Cloud (AWS/GCP deployment, MLOps platforms) — overkill for a demo; free tier suffices
- Hyperparameter search at scale — light tuning only; the story is the pipeline, not leaderboard chasing

## Context

- Purpose is competitive differentiation in internship applications: the repo and a screen recording of the dashboard get linked directly on the resume.
- Target audience: recruiters and hiring managers at Twin Cities employers (retail is a major local industry — Target, Best Buy, General Mills, etc. — making retail demand forecasting a deliberately relevant domain).
- Primary dataset: Kaggle "Store Item Demand Forecasting Challenge" (5 years of daily sales, 10 stores × 50 items, clean and well-suited to store/item filtering). Fallback: Kaggle "Walmart Recruiting — Store Sales Forecasting."
- Deliverables beyond code: screen recording of the dashboard, live demo URL, README with the headline metric.
- The "engineer, not notebook" signal is explicit: tests, CI, one-command reproducibility, and linting are requirements, not polish.

## Constraints

- **Timeline**: ~2 weeks to done-and-linkable — fall internship application season; scope must stay tight
- **Tech stack**: Python; XGBoost for the ML model; Streamlit for the dashboard; GitHub Actions for CI
- **Budget**: $0 — public dataset, free Streamlit Community Cloud tier, free GitHub CI
- **Data**: Public Kaggle dataset (static, batch); must be redistributable or fetchable via documented steps
- **Deployment**: Must run locally AND on Streamlit Community Cloud free tier (memory/size limits apply to model artifacts)

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Kaggle Store Item Demand dataset (Walmart as fallback) | Clean daily data, 10 stores × 50 items — ideal for store/item dashboard filters | ✓ Good — fetched, schema-validated, and feature-engineered in Phase 1; bounds matched assumptions exactly |
| Seasonal-naive baseline | Standard, honest baseline for retail demand; easy to explain in interviews | — Pending |
| XGBoost as the single ML model | Strong tabular performer; keeps the comparison story simple within 2 weeks | — Pending |
| Deploy to Streamlit Community Cloud + run locally | Clickable live link on resume beats recording alone; free | — Pending |
| Tests + CI + pipeline CLI + linting; no Docker | Maximum "engineer" signal per unit effort; Docker cut for timeline | — Pending |
| Time-series validation (temporal splits) | Prevents leakage; makes the % improvement claim defensible | — Pending |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd:transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd:complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-07-18 after Phase 2 completion (baseline & XGBoost models with walk-forward validation — verified 4/4 must-haves; headline: XGBoost −34.7% WAPE vs seasonal-naive on holdout)*
