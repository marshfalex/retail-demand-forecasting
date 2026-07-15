# Project Research Summary

**Project:** Retail Demand Forecasting
**Domain:** Batch tabular time-series ML pipeline + read-only Streamlit dashboard (portfolio/resume project)
**Researched:** 2026-07-15
**Confidence:** MEDIUM-HIGH

## Executive Summary

This is a batch ML forecasting pipeline, not a live web app: raw Kaggle retail sales data is cleaned, feature-engineered (calendar/lag/rolling stats, grouped per store-item), used to train a seasonal-naive baseline and an XGBoost model under leakage-safe walk-forward validation, and scored with RMSE/MAE/WAPE. The pipeline's outputs — a small predictions parquet, a serialized model, and metrics/figures — are committed to the repo as static artifacts, and a thin Streamlit dashboard (deployed free on Streamlit Community Cloud) only reads and filters those precomputed artifacts. Experts building this kind of project decouple "training" (offline, one-command CLI, tested, CI'd) from "serving" (read-only dashboard, no live inference, no in-app retraining) because the deployment target has a hard ~1GB memory ceiling and provides no pipeline-execution step at all.

The recommended approach is: Python 3.12 pinned as the exact intersection of every library's version floor (pandas 3.0.3 exact-pinned due to a yanked 3.0.4, XGBoost 3.3.0, scikit-learn 1.9.0, Streamlit ≥1.56.0); a `src/forecasting/` installable package with pure, unit-testable stage functions (ingest → clean → features → train → evaluate) orchestrated by a thin `typer` CLI; XGBoost models serialized with native `save_model()` JSON (never pickle); and a Streamlit `app.py` that loads only a pre-aggregated `predictions.parquet` + `metrics.json` via `st.cache_data`. Repo-engineering signals (pytest, ruff, pre-commit, GitHub Actions CI with a badge, one-command reproducibility) are treated as table stakes on par with the model itself, because the target audience (recruiters) is explicitly evaluating "engineer vs. notebook," not just model accuracy.

The dominant risk cluster is **time-series data leakage**: lag/rolling features computed without grouping by `(store, item)` or without a shift before the rolling window, random (shuffled) CV instead of `TimeSeriesSplit`, and global feature statistics fit across the train/test boundary. All three inflate XGBoost's apparent accuracy and can produce an implausibly large "% improvement over baseline" headline number that collapses under interview scrutiny — this must be guarded with explicit unit tests and a locked, shared evaluation protocol between the baseline and XGBoost. The secondary risk cluster is deployment fragility: Streamlit Community Cloud's memory ceiling, pickle/version mismatches between training and deploy environments, and accidentally committing Kaggle credentials or raw redistribution-restricted data. Both clusters are well-documented and have clear, low-cost mitigations (precomputed artifacts, native model serialization, pinned exact versions, `.gitignore` discipline) that should be designed in from the start rather than retrofitted.

## Key Findings

### Recommended Stack

Python 3.12 is a hard-constraint pin (not a preference) — it's the only version satisfying XGBoost 3.3.0's and NumPy 2.5.x's `≥3.12` floors simultaneously. pandas must be pinned to the exact patch `3.0.3` because `3.0.4` was yanked from PyPI for datetime segfaults, and an unpinned `>=3.0` range risks resolving to it. Streamlit must be `≥1.56.0` since that's the first version supporting pandas 3.x. XGBoost 3.3.0 is the model of choice for tabular regression with mixed categorical/lag/seasonal features — recognized, resume-legible name, no scaling required. scikit-learn 1.9.0 supplies `TimeSeriesSplit` for walk-forward CV without needing a heavier forecasting framework (sktime/mlforecast explicitly rejected as unnecessary for this scope).

**Core technologies:**
- Python 3.12 (exact) — runtime; only version satisfying every dependency's minimum simultaneously
- pandas 3.0.3 (exact pin) — DataFrame ops/feature engineering; avoids the yanked 3.0.4 build
- XGBoost 3.3.0 — gradient-boosted forecasting model; native version-portable JSON serialization
- scikit-learn 1.9.0 — `TimeSeriesSplit` walk-forward CV, RMSE/MAE metrics, encoders
- Streamlit ≥1.56.0 (target 1.59.2) — dashboard UI + free deployment target (Community Cloud)
- plotly ≥6.9.0 — interactive dashboard charts (preferred over matplotlib for in-app interactivity)
- typer ≥0.15 — one-command reproducible pipeline CLI
- ruff 0.15.21 + pre-commit 4.6.0 + pytest ≥9.0,<10 — lint/format/test hygiene, wired into CI

Notable "avoid" list: `pickle`/`joblib` for the final model (use `Booster.save_model()`), Docker (out of scope, unnecessary for a single Streamlit service), LSTM/Transformer models (heavy deps, out of scope), and loading/retraining on the full raw dataset inside the deployed app (breaches the ~1GB memory ceiling).

### Expected Features

**Must have (table stakes):**
- Calendar + lag (t-1/7/14/28/365) + rolling-window features, computed per `(store, item)` group with a shift before any rolling call
- Chronological train/test split + walk-forward (`TimeSeriesSplit`) validation, no shuffling
- Seasonal-naive baseline evaluated on identical folds/rows as XGBoost
- RMSE, MAE, and WAPE (or a documented, floor-guarded MAPE) — never MAPE alone
- Evaluation report with at least one error-analysis plot
- Streamlit dashboard: store/item filters, actual-vs-predicted chart, headline metric cards, reliable load (cached, precomputed, no in-app retraining)
- One-command CLI (raw data → model → report), unit tests + CI badge, ruff + pre-commit
- README leading with the problem + headline result + live demo link

**Should have (competitive differentiators):**
- Explicit "no leakage" methodology write-up in README (how CV and grouping work)
- Feature importance plot (XGBoost built-in `plot_importance`)
- Error analysis by store/item segment (worst-performing series)
- Downloadable forecast CSV from the dashboard
- Screen recording of the dashboard as an always-available fallback demo

**Defer (v2+):**
- Additional models (LightGBM/Prophet/LSTM) — dilutes the single clean headline metric
- Prediction intervals / uncertainty quantification
- Docker, cloud infra beyond Streamlit Cloud, MLOps monitoring/drift detection, auth — solve problems this static, single-purpose demo doesn't have

### Architecture Approach

The system is a decoupled producer/consumer: a batch pipeline (ingest → clean → features → train → evaluate) that runs locally/in CI on demand and writes small committed artifacts (`data/processed/predictions.parquet`, `models/*.json`, `reports/metrics.json`), and a thin, read-only Streamlit dashboard that only loads and filters those artifacts — it never runs the pipeline itself, because Streamlit Community Cloud has no pipeline-execution step at deploy time. Every pipeline stage should be a pure function (DataFrame/config in, DataFrame/model out, zero I/O inside) wrapped by a thin CLI I/O layer, which is what makes "unit tests on pipeline functions" actually tractable and is the single most important structural decision for the "engineer, not notebook" signal.

**Major components:**
1. `src/forecasting/data/` (ingest, clean) — Kaggle fetch + schema validation, raw → interim parquet
2. `src/forecasting/features/build_features.py` — lags/rolling/calendar features grouped by `(store, item)`; owns the one chronological split used everywhere
3. `src/forecasting/models/` (baseline, xgboost_model) — seasonal-naive + XGBoost fit with `TimeSeriesSplit`, saved via native JSON, never pickle
4. `src/forecasting/evaluation/` (metrics, evaluate) — scores both models on identical folds, writes `predictions.parquet` + `metrics.json` + figures
5. `src/forecasting/cli.py` — typer orchestrator wiring stages together, no business logic itself
6. `app.py` (repo root) — Streamlit entrypoint; `st.cache_data` loads precomputed artifacts only, filters in memory, never re-runs feature engineering or model inference

### Critical Pitfalls

1. **Lag/rolling features leaking across store-item boundaries or into the future** — always `groupby(['store','item'])` before `shift`/`rolling`, enforce lag ≥1, compute rolling stats on already-shifted series; add a unit test on synthetic 2-series data proving no cross-series leakage.
2. **Random/shuffled CV instead of temporal splits** — use `TimeSeriesSplit`/walk-forward with a global date cutoff applied across all series, plus one untouched final holdout block for the reported number; compare shuffled vs. temporal CV metrics as a leakage smoke-test.
3. **Global feature statistics fit on the full dataset (including test period)** — any mean/encoding/scaler must be fit only on the training window up to cutoff, then applied (not recomputed) to validation/test rows.
4. **MAPE misrepresenting accuracy on zero/low-demand days** — report RMSE + MAE always, add WAPE/MASE as the percentage-style metric, never MAPE alone; verify the target distribution for zeros before trusting any percentage metric.
5. **Weak/mismatched baseline inflating the XGBoost "% improvement" headline** — implement true seasonal-naive (matching period last year), evaluate both models on identical rows/dates, and treat an implausibly large improvement (>50-70%) as a leakage red flag rather than a win.
6. **Streamlit Cloud resource/version drift from local dev** — precompute all artifacts, cache aggressively with `st.cache_data`/`st.cache_resource`, pin exact versions identically between training and deploy `requirements.txt`, and deploy a minimal version early (day 3-4) to catch memory-limit surprises before the deadline.
7. **Kaggle credentials or raw competition data committed to the public repo** — `.gitignore` `kaggle.json`, never fetch Kaggle data inside the deployed app, ship only derived/processed data, document the download step.
8. **Pickled model incompatible between training and deploy environments** — use XGBoost's native `save_model()`/`load_model()` JSON format, pin identical library versions, and manually verify post-deploy predictions match a known local sample.

## Implications for Roadmap

Based on combined research, the natural phase structure follows the pipeline's own dependency chain (each stage requires the previous stage's leakage-safe output) plus the repo-engineering requirements that must exist before CI has anything to run.

### Phase 1: Project Scaffold + Data Ingestion
**Rationale:** Nothing downstream (features, models, tests, CI) can exist without an installable package skeleton, config, and clean raw→interim data. Also the natural place to nail credential/`.gitignore` hygiene before any commits happen.
**Delivers:** `src/forecasting/` package skeleton, `pyproject.toml`, `config.py`, ingest + clean stages, `data/raw` (gitignored) → `data/interim/*.parquet`, `.gitignore` covering `kaggle.json`/`data/raw`/`data/interim`, ruff + pre-commit configured.
**Addresses:** Repo quality table stakes (project structure, pinned deps, lint/format hygiene).
**Avoids:** Pitfall 7 (Kaggle credentials/raw data committed).

### Phase 2: Leakage-Safe Feature Engineering
**Rationale:** All modeling and validation depends on features being computed correctly (grouped, shifted) before any model touches them — this is the single highest-risk phase per PITFALLS.md and must be locked before training begins.
**Delivers:** `build_features.py` producing calendar/lag/rolling features grouped per `(store, item)`, the single chronological split function reused by every later stage, and unit tests proving no cross-series leakage.
**Addresses:** FEATURES.md's "Calendar/lag/rolling feature engineering" and "no leakage" table stakes.
**Avoids:** Pitfalls 1 and 3 (lag/rolling leakage across group boundaries; global stats fit on full data).

### Phase 3: Baseline + XGBoost Model with Walk-Forward Validation
**Rationale:** Baseline must be implemented and its evaluation protocol locked before XGBoost is scored, since both must be judged on identical folds — this is the technical core of the credibility story and the most consequential ordering decision in the whole project.
**Delivers:** Seasonal-naive baseline, XGBoost model trained with `TimeSeriesSplit`, both serialized (native JSON for XGBoost, never pickle), RMSE/MAE/WAPE computed identically for both on the same held-out rows.
**Uses:** scikit-learn `TimeSeriesSplit`, XGBoost 3.3.0 native serialization.
**Implements:** Pattern 3 (chronological split owned by one place, reused everywhere) from ARCHITECTURE.md.
**Avoids:** Pitfalls 2, 4, 5 (random CV, MAPE-only misrepresentation, weak/mismatched baseline).

### Phase 4: Evaluation Report + Testing/CI
**Rationale:** Tests must exist before CI has anything to run (explicit dependency noted in FEATURES.md); the evaluation report's prediction artifacts are also a hard prerequisite for the dashboard in Phase 5.
**Delivers:** `predictions.parquet` + `metrics.json` + error-analysis figures (residuals or by-segment error), full pytest suite on feature/metric/model functions using synthetic fixtures (no Kaggle data in CI), GitHub Actions workflow (ruff + pytest) with a README badge.
**Addresses:** "Evaluation report with error-analysis plots," "unit tests + CI badge" table stakes.
**Avoids:** Pitfall 8 groundwork (native serialization already chosen in Phase 3) and sets up the "looks done but isn't" verification checklist from PITFALLS.md.

### Phase 5: Streamlit Dashboard + Deployment
**Rationale:** The dashboard is a pure consumer of Phase 4's artifacts and must never regenerate them — building it last, against already-stable predictions/metrics, avoids the anti-pattern of live inference/retraining in-app and lets deployment be tested early enough (day 3-4 equivalent in phase terms) to catch resource-limit surprises before the deadline.
**Delivers:** `app.py` with `st.cache_data`-loaded predictions/metrics, store/item filters, actual-vs-predicted chart, headline metric cards, deployment to Streamlit Community Cloud with a verified live URL (cold-start tested, predictions checked against local output).
**Addresses:** Dashboard table stakes (filters, actual-vs-predicted plot, metric cards, responsive load).
**Avoids:** Pitfall 6 (resource/runtime mismatch) and Anti-Pattern 2 (live retraining/inference in the deployed app).

### Phase 6: README + Polish (Differentiators)
**Rationale:** Differentiator features (feature importance, segment error breakdown, downloadable CSV, screen recording) are explicitly scoped as "add after validation" — they enhance an already-working pipeline/dashboard rather than gating it, and the README/recording should be finalized last since they document a now-stable artifact.
**Delivers:** Feature importance plot, error breakdown by segment, downloadable forecast CSV, README with headline result + reproduce steps + CI badge + demo link, screen recording.
**Addresses:** FEATURES.md's differentiator list (v1.x additions).

### Phase Ordering Rationale

- Feature engineering (Phase 2) must precede modeling (Phase 3) because leakage-safe features are a prerequisite for any validation number being meaningful — computing them correctly first prevents having to redo the entire modeling phase later (a MEDIUM-cost recovery per PITFALLS.md).
- The baseline must be established and its evaluation protocol locked (Phase 3) before XGBoost tuning proceeds, per PITFALLS.md's explicit "roadmap checkpoint" recommendation — this prevents the classic mismatched-baseline inflation bug.
- Tests must exist before CI is wired (Phase 4), matching FEATURES.md's explicit dependency note.
- The dashboard (Phase 5) is deliberately last among the functional phases because it only consumes artifacts that must already be stable and correct — building it earlier risks having to redo dashboard logic when upstream features/model change.
- Differentiators (Phase 6) are sequenced last and explicitly time-boxed as "if days remain," matching the MVP-first structure in FEATURES.md and the 2-week timeline constraint in PROJECT.md.

### Research Flags

Phases likely needing deeper research during planning:
- **Phase 3 (Baseline + XGBoost validation):** The exact walk-forward CV fold configuration, gap-between-train-and-test-window sizing, and light-tuning approach (`RandomizedSearchCV` vs. manual) have real design choices not fully pinned by this research — worth a `--research-phase` pass if fold design questions come up during planning.
- **Phase 5 (Dashboard + Deployment):** Streamlit Community Cloud's exact numeric resource limits were only corroborated via community forum threads (LOW-MEDIUM confidence), not an official numeric spec page — treat the ~1GB figure as directionally correct and validate empirically once deployed; may warrant a research pass if deployment issues emerge.

Phases with standard patterns (skip research-phase):
- **Phase 1 (Scaffold + Ingestion):** Cookiecutter Data Science-style `src/` layout and Kaggle API auth are HIGH-confidence, well-documented standard patterns.
- **Phase 2 (Feature Engineering):** Group-wise shift/rolling patterns and leakage-avoidance are HIGH-confidence, extensively cross-verified across multiple sources.
- **Phase 4 (Evaluation/CI):** pytest + GitHub Actions CI wiring is a standard, well-documented pattern.

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | MEDIUM-HIGH | Versions verified against PyPI/official docs (July 2026); Streamlit Cloud's exact operational limits only corroborated via community reports, not a numeric spec page |
| Features | MEDIUM-HIGH | Established time-series ML and DS-repo practices, cross-verified across multiple sources; "portfolio project quality" claims are MEDIUM since no single authoritative spec exists |
| Architecture | HIGH | Structure/patterns corroborated by Cookiecutter Data Science, scikit-learn docs, Streamlit official docs; MEDIUM specifically on exact current Streamlit Community Cloud resource limits |
| Pitfalls | HIGH (leakage/CV/MAPE/Streamlit limits) / MEDIUM (portfolio-repo signal, headline-metric risk) | Leakage and validation pitfalls are multi-source, well-documented; portfolio-signal claims synthesized from community sources + domain reasoning |

**Overall confidence:** MEDIUM-HIGH

### Gaps to Address

- **Streamlit Community Cloud's exact memory ceiling** — treated as ~1GB based on community forum consensus, not an official numeric page; validate empirically by deploying a minimal app early (Phase 5) rather than trusting the number blind.
- **Walk-forward CV fold count/gap sizing** — research recommends `TimeSeriesSplit` generally but doesn't pin an exact fold count or train/test gap for this specific dataset; decide during Phase 3 planning, informed by the dataset's actual date range once loaded.
- **Whether the Store Item Demand dataset's seasonal-naive baseline is already very strong** (a realistic risk called out in PITFALLS.md, since the dataset is described as "clean"/near-synthetic) — run the baseline early in Phase 3 to sanity-check the headline-number story before committing to marketing language in the README.
- **ruff 0.15.21 version pin** — WebSearch-derived, not cross-verified against a second independent source; low risk but worth a quick confirmation at implementation time.

## Sources

### Primary (HIGH confidence)
- https://pypi.org/project/xgboost/ — XGBoost 3.3.0, Python ≥3.12 requirement
- https://pandas.pydata.org/docs/whatsnew/v3.0.0.html — pandas 3.0 breaking changes
- https://pypi.org/project/pandas/#history — 3.0.4 yank confirmation
- https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html — walk-forward CV semantics
- https://cookiecutter-data-science.drivendata.org/ — `src/` layout standard
- https://docs.streamlit.io/knowledge-base/deploy/resource-limits — Community Cloud resource-limit behavior
- https://docs.pytest.org/en/stable/announce/release-9.0.0.html — pytest 9.0 deprecation removals

### Secondary (MEDIUM confidence)
- https://github.com/streamlit/streamlit/issues/13211 + Streamlit 1.56.0 release notes — pandas 3.x support
- Analytics Vidhya / Medium articles on lag/rolling feature engineering and XGBoost time-series forecasting (multiple, cross-referenced)
- https://www.sciencedirect.com/science/article/pii/S0169207016000121 — WAPE/MASE for intermittent demand (peer-reviewed)
- https://discuss.streamlit.io/t/faq-this-app-has-gone-over-its-resource-limits/62973 — resource-limit community reports
- https://github.com/Kaggle/kagglehub — competition dataset download, manual rule-acceptance caveat

### Tertiary (LOW confidence)
- ~1GB Streamlit Cloud memory figure — community forum consensus, no official numeric spec page found; validate empirically
- ML portfolio hiring-signal blog posts (Medium/LinkedIn) — directionally useful, not authoritative

---
*Research completed: 2026-07-15*
*Ready for roadmap: yes*
