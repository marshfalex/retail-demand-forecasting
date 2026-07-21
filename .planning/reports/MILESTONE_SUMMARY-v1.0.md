# Milestone v1.0 — Project Summary

**Generated:** 2026-07-20
**Purpose:** Team onboarding and project review

---

## 1. Project Overview

**Retail Demand Forecasting** is an end-to-end retail demand forecasting project built as a portfolio/resume piece for AI/ML internship applications in the Twin Cities (Minneapolis–St. Paul) market. It takes a public retail dataset from raw data to a deployed forecasting tool — full pipeline, honest model comparison, and a live Streamlit dashboard — proving the builder can ship a working ML product, not just a notebook.

**Core value:** A recruiter or hiring manager can click a live demo link (or watch a screen recording), see actual-vs-predicted demand working, and read one measurable headline result (XGBoost's % improvement over a seasonal-naive baseline) — all backed by a clean, tested, reproducible GitHub repo.

**Target audience:** Recruiters and hiring managers at Twin Cities employers (retail is a major local industry — Target, Best Buy, General Mills — making retail demand forecasting a deliberately relevant domain choice).

**Status: all 4 phases complete, milestone shipped.** The dataset is Kaggle's "Store Item Demand Forecasting Challenge" (5 years daily sales, 10 stores × 50 items). The pipeline runs end-to-end from raw CSV to a live dashboard at **https://retail-demand-forecasting-marshfalex.streamlit.app/**, with a headline result of **34.7% WAPE improvement** for XGBoost over the seasonal-naive (`lag_7`) baseline on a 3-month holdout — independently recomputed from raw artifacts twice during verification (Phase 2 and Phase 3), not just asserted.

## 2. Architecture & Technical Decisions

- **Native XGBoost serialization (`save_model()` JSON), not pickle/joblib**
  - **Why:** Avoids the classic "worked on my machine, broke on a fresh install" failure — Streamlit Cloud does a clean pip install of possibly a newer XGBoost patch than the one that trained the model.
  - **Phase:** 1 (established), reused through 2 and 4.

- **Single chronological split function (`train_val_holdout_split`) as sole owner of all cutoff dates**
  - **Why:** Prevents cutoff-date drift or duplication across the baseline, XGBoost, and evaluation stages — every later phase reuses the same cutoffs instead of redefining them.
  - **Phase:** 1.

- **Shift-before-rolling feature construction**
  - **Why:** The core anti-leakage mechanism for lag/rolling features computed per `(store, item)`; proven with dedicated synthetic-fixture tests rather than just asserted.
  - **Phase:** 1.

- **Headline metric denominator pinned to `lag_7` (not `lag_364`)**
  - **Why:** `lag_7` is the more defensible, harder-to-game baseline; codified in `compute_headline_improvement` and enforced by a grep-level test that `lag_364` never enters that computation.
  - **Phase:** 2.

- **Light tuning via `RandomizedSearchCV`, not full grid search or Optuna**
  - **Why:** Matches the project's 2-week timeline constraint from CLAUDE.md — few lines, respects temporal order, avoids study-management overhead for a single-model project.
  - **Phase:** 2.

- **Identical-row holdout scoring via inner-join + row-count assertion**
  - **Why:** Directly protects the "honest comparison" goal — baseline and XGBoost must be scored on exactly the same rows, not just index-aligned.
  - **Phase:** 2.

- **Floor-guarded MAPE (`mape_floor: 1.0`, config-driven) instead of plain MAPE**
  - **Why:** Plain MAPE blows up on near-zero-demand days, a documented trap explicitly called out as project Out-of-Scope for "MAPE as sole/primary metric."
  - **Phase:** 3.

- **Unified Typer CLI (`cli.py`) with `ingest`/`features`/`train`/`report`/`run` commands**
  - **Why:** One-command reproducibility (raw data → trained model → report) was an explicit "engineer, not notebook" signal requirement.
  - **Phase:** 3. *(Note: the older per-module Typer apps from Phases 1–2 were left in place alongside it — see Tech Debt.)*

- **CI runs offline against synthetic fixtures only, no Kaggle credentials**
  - **Why:** Keeps the $0-budget, no-secrets constraint; pytest suite needs no live Kaggle data to pass in GitHub Actions.
  - **Phase:** 3.

- **Dashboard (`app.py`) never imports the training package (`forecasting`/`xgboost`) — reads only precomputed `metrics.json`/`predictions.parquet`/PNGs via `st.cache_data`**
  - **Why:** Directly satisfies DASH-06 and the $0/1GB-memory-ceiling constraint — no live inference or retraining risk if a recruiter opens the link while the app is also being demoed live elsewhere.
  - **Phase:** 4.

- **Metric cards display `metrics.json` values verbatim, never recomputed in the dashboard**
  - **Why:** Guarantees the numbers a recruiter sees always match the offline pipeline's evaluation report exactly.
  - **Phase:** 4.

- **Slim `requirements.txt` (4 lines: streamlit/plotly/pandas/pyarrow) fully replacing the full dependency list for the deployed app**
  - **Why:** Streamlit Community Cloud's free tier has a small memory ceiling; the deployed dashboard doesn't need XGBoost/scikit-learn/kaggle at all.
  - **Phase:** 4.

## 3. Phases Delivered

| Phase | Name | Status | One-Liner |
|-------|------|--------|-----------|
| 1 | Scaffold, Data Ingestion & Feature Engineering | Complete (2026-07-16) | Raw Kaggle data becomes a typed, leakage-tested, feature-engineered foundation inside a linted, pre-commit-enforced package. |
| 2 | Baseline & XGBoost Models with Walk-Forward Validation | Complete (2026-07-18) | A seasonal-naive baseline and an XGBoost model are trained and scored identically under leakage-safe temporal CV — headline: **34.7% WAPE improvement**. |
| 3 | Evaluation Report, Testing & CI | Complete (2026-07-19) | One command runs the full pipeline end-to-end, producing a tested, CI-verified evaluation report with dashboard-sized artifacts. |
| 4 | Dashboard, Deployment & Documentation | Complete (2026-07-20) | A recruiter can open a live, filterable dashboard and a README stating the headline result and how to reproduce it. |

## 4. Requirements Coverage

All **28 of 28** v1 requirements are complete and traced to a phase.

**Data Pipeline & Feature Engineering** — ✅ DATA-01, DATA-02, FEAT-01, FEAT-02, FEAT-03 (Phase 1)
**Models & Validation** — ✅ MODL-01, MODL-02, MODL-03, MODL-04 (Phase 2)
**Evaluation & Report** — ✅ EVAL-01, EVAL-02, EVAL-03, EVAL-04 (Phase 3)
**Dashboard** — ✅ DASH-01, DASH-02, DASH-03, DASH-04, DASH-05, DASH-06 (Phase 4)
**Deployment** — ✅ DEPL-01, DEPL-02 (Phase 4)
**Repo Engineering** — ✅ REPO-01, REPO-02, REPO-03, REPO-04 (Phases 1 & 3)
**Documentation** — ✅ DOCS-01, DOCS-02, DOCS-03 (Phase 4)

No unmapped requirements. Two requirements (REPO-01/03 in Phase 3, MODL-01..04 in Phase 2) had a transient documentation-sync gap — the code was done but `REQUIREMENTS.md` traceability lagged — both closed during phase verification, not left open.

**Deferred to v2** (tracked, not built): EVAL-05 (MASE metric), DASH-07 (downloadable forecast CSV), EVAL-06 (prediction intervals/uncertainty), MODL-05 (LightGBM/Prophet comparison).

**Explicitly out of scope:** Docker, deep learning models (LSTM/transformers), streaming ingestion, cloud infra beyond Streamlit Community Cloud, heavy hyperparameter search, in-app retraining/live inference, MAPE as the primary metric.

## 5. Key Decisions Log

| Decision | Phase | Rationale |
|----------|-------|-----------|
| Kaggle Store Item Demand dataset (Walmart as fallback) | Pre-Phase-1 | Clean daily data, 10 stores × 50 items — ideal for store/item dashboard filters; bounds matched assumptions exactly once fetched. |
| XGBoost native `save_model()` JSON, not pickle | Phase 1 | Version-portable across a fresh Streamlit Cloud install. |
| Single chronological split function, Config-driven | Phase 1 | One owner of cutoff dates prevents drift across baseline/XGBoost/report stages. |
| Shift-before-rolling feature construction | Phase 1 | Prevents future-leakage into lag/rolling features; proven by synthetic-fixture tests. |
| `lag_7` pinned as headline baseline denominator | Phase 2 | More defensible than `lag_364`; enforced by a grep-level test. |
| `RandomizedSearchCV` light tuning, not Optuna/full grid | Phase 2 | Fits 2-week timeline; avoids a second framework's API surface. |
| Identical-row scoring via inner-join + count assertion | Phase 2 | Makes the headline "% improvement" claim defensible — same rows, not just aligned indices. |
| Floor-guarded MAPE (config `mape_floor: 1.0`) | Phase 3 | Avoids MAPE blowup on near-zero-demand days. |
| Unified Typer CLI (`ingest`/`features`/`train`/`report`/`run`) | Phase 3 | One-command reproducibility — explicit "engineer, not notebook" signal. |
| CI runs offline on synthetic fixtures, no Kaggle secrets | Phase 3 | Keeps $0-budget / no-secrets constraint. |
| Dashboard never imports `forecasting`/`xgboost`, artifacts-only via `st.cache_data` | Phase 4 | Satisfies DASH-06; avoids retraining/live-inference risk on the 1GB free tier. |
| Metric cards read `metrics.json` verbatim | Phase 4 | Guarantees dashboard numbers match the offline evaluation report exactly. |
| Slim 4-line `requirements.txt` for the deployed app | Phase 4 | Keeps the dashboard's install footprint far under Streamlit Cloud's memory ceiling. |

## 6. Tech Debt & Deferred Items

No `RETROSPECTIVE.md` or milestone audit exists yet for this project — the items below are drawn from each phase's code review (`{N}-REVIEW.md`) and verification report (`{N}-VERIFICATION.md`).

**Recurring pattern across all four phases' code reviews:** runtime guardrails that are currently true only by convention or today's config values, not enforced in code. None of these trigger on the real dataset/config as shipped, but they're the natural next hardening pass:

- **Phase 1** (0 critical / 4 warning): `lag_days`/`rolling_windows` and split-cutoff ordering are never validated in code — a bad config edit could silently reintroduce leakage or overlap train/validation. `data/processed/` (~19MB feature matrix) is git-tracked, contradicting the "commit only small artifacts" pattern. Tests are coupled to production `config.yaml` values and a relative path.
- **Phase 2** (0 critical / 4 warning): The CV panel-density invariant is a bare `assert` (stripped under `python -O`). `RandomizedSearchCV` has no explicit `scoring=`, so it ranks candidates by R² instead of WAPE/MAE — internally inconsistent with the project's own objective. The MODL-03 identical-row guard checks row-counts, not exact key-set equality. CV `gap` is row-denominated while the rest of the CV config is day-denominated (currently invisible since `gap: 0`).
- **Phase 3** (0 critical / 4 warning): CLI commands only catch `RuntimeError`, so out-of-order stage invocation surfaces raw tracebacks. `load_config()` isn't guarded against missing-file/wrong-cwd invocation of the installed console script. The pre-Phase-3 per-module Typer apps (`train.py`, `ingest.py`) were never retired alongside the new unified `cli.py`, leaving two divergent command surfaces. Unguarded NaN/zero propagation into `metrics.json` and the headline percentage (`ZeroDivisionError` risk if `baseline_lag7_wape == 0`).
- **Phase 4** (1 critical, since fixed / 2 warning): A critical CI test-collection failure (`ModuleNotFoundError: No module named 'app'` under `pytest --cov=forecasting`) was found and fixed same-day — `pyproject.toml` `pythonpath` now includes `.` alongside `src`. Two open warnings: `st.image()` calls have no existence guard (would raise unhandled if a PNG went missing), and the README initially lacked local-run instructions (also fixed same-day).

**Process gap (found and closed, not left open):** the Phase 4 verification session discovered the local branch was 12 commits ahead of `origin/master` — the entire README rewrite, dashboard screenshot, and the CI pythonpath fix existed only locally, meaning the public repo a recruiter would actually see was stale and its CI was broken. This was resolved within the same session: pushed, confirmed on `origin/master`, and GitHub Actions run `29787936297` went green.

## 7. Getting Started

- **Run the full pipeline:** `python -m forecasting run` (or the installed `forecast run` console script) — chains ingest → features → train → report from raw Kaggle CSV to `reports/evaluation.md`, `reports/metrics.json`, 4 PNGs, and `data/processed/predictions.parquet`.
- **Run the dashboard locally:** `streamlit run app.py` (see README for full local-run instructions added in Phase 4).
- **Live demo:** https://retail-demand-forecasting-marshfalex.streamlit.app/
- **Tests:** `pytest --cov=forecasting` (55 tests, all pass offline against synthetic fixtures — no Kaggle credentials needed).
- **Key directories:**
  - `src/forecasting/` — the pipeline package (`data/`, `features/`, `models/`, `evaluation/`, `config.py`, `cli.py`)
  - `app.py` — standalone Streamlit dashboard (repo root, zero dependency on `forecasting`/`xgboost`)
  - `tests/` — pytest suite, including `test_app.py` for the dashboard
  - `.github/workflows/ci.yml` — ruff + pytest CI
  - `.planning/` — GSD planning artifacts (roadmap, requirements, per-phase context/plans/summaries/verification/review)
- **Where to look first:** `README.md` for the recruiter-facing pitch and headline number; `src/forecasting/config.py` for every tunable path/hyperparameter/cutoff; `src/forecasting/models/train.py` for how the baseline-vs-XGBoost comparison is scored identically.

---

## Stats

- **Timeline:** 2026-07-15 → 2026-07-20 (6 days)
- **Phases:** 4 / 4 complete
- **Commits:** 148
- **Files changed:** 121 (+14,097 / -7)
- **Contributors:** marshfalex
