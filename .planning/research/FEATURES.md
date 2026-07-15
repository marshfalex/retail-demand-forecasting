# Feature Research

**Domain:** Retail demand forecasting — end-to-end ML pipeline + Streamlit dashboard as an AI/ML internship portfolio piece
**Researched:** 2026-07-15
**Confidence:** MEDIUM-HIGH (established time-series ML and DS-repo practices, cross-verified across multiple sources; no single authoritative spec exists for "portfolio project quality" so those claims are MEDIUM)

## Feature Landscape

This project has two audiences that both need to be satisfied with features: (1) the **model** needs to behave like a real forecasting system (pipeline features), and (2) the **recruiter** needs to be convinced this is an engineer, not a notebook (repo-quality + dashboard features). Table stakes below are drawn from three domains: production-grade time-series forecasting pipelines, retail-forecasting dashboards, and what hiring managers scan for in ML portfolio repos.

### Table Stakes (Users Expect These)

Features a reviewer (recruiter, hiring manager, or a technical interviewer clicking the repo) assumes exist. Missing these makes the project read as a tutorial notebook, not an engineered product.

**Pipeline — feature engineering**

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| Calendar/date features (day-of-week, month, quarter, year, is-weekend, day-of-year) | Retail demand is strongly seasonal/weekly; every credible forecasting pipeline extracts these first | LOW | Trivial from a datetime column; do this before anything else |
| Lag features (t-1, t-7, t-14, t-28/365 for year-over-year) | Tree models (XGBoost) have no memory of time — lags are the only way they "see" recent history; this is the single most load-bearing feature category for tabular time-series ML | LOW-MEDIUM | Must be shifted per store-item group to avoid cross-series leakage |
| Rolling window statistics (rolling mean/std over 7/14/28 days) | Captures short-term trend/volatility that single lags miss; standard alongside lags in every XGBoost time-series writeup found | MEDIUM | Must be computed on lagged data only (rolling window ending at t-1), never including the current row, or it leaks the label |
| Holiday flags | Retail demand spikes/dips around holidays; a forecasting project ignoring holidays looks naive to anyone in retail (a Twin Cities audience with Target/Best Buy in mind) | LOW | Kaggle Store Item dataset has no explicit holiday column; derive from a US holiday calendar (e.g., `pandas.tseries.holiday` or `holidays` package) |
| Per-store/per-item grouping in all engineered features | Naive global lag/rolling features leak across unrelated series (item 5 store 2 sees item 5 store 9's history) | LOW-MEDIUM | `groupby(['store','item'])` before any `.shift()`/`.rolling()` — a common bug found in weaker Kaggle kernels |

**Pipeline — validation & metrics**

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| Chronological train/test split (no random shuffling) | Random splits leak future information into training for time series; this is the #1 credibility test for any forecasting project — a reviewer with ML experience will check for it first | LOW | Simple date cutoff is enough for MVP |
| Walk-forward / expanding-window validation (multiple folds) | A single train/test split can get lucky; walk-forward validation with 3-5 folds is the recognized standard for honest time-series accuracy estimates and directly supports the "no leakage" claim in PROJECT.md | MEDIUM | `sklearn.model_selection.TimeSeriesSplit` or a hand-rolled expanding-window loop over date cutoffs |
| Baseline model comparison (seasonal-naive) | Without a baseline, "XGBoost gets X% MAPE" is meaningless — reviewers cannot judge if that's good; PROJECT.md already scopes this correctly | LOW | Predict value from the same day last week/year; near-zero implementation cost, huge credibility payoff |
| Multiple error metrics (RMSE, MAE, and MAPE or WAPE) | Any single metric hides failure modes — MAPE is undefined/exploding at zero or low-volume items, RMSE over-weights outliers; using 2-3 metrics together is the recognized best practice and signals metric literacy to a technical reviewer | LOW | Compute RMSE + MAE always; use WAPE (sum of errors / sum of actuals) instead of or alongside MAPE if any store-item series has near-zero-demand days, since MAPE divides by zero/blows up there |
| No leakage in feature computation across the CV loop | Features (esp. rolling stats) recomputed per-fold using only that fold's training window, not the whole dataset | MEDIUM | This is the most common way "time-series ML" portfolio projects quietly cheat; explicitly documenting this in the README is a differentiator (see below) |

**Dashboard**

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| Store and item filters (dropdown/multiselect) | The dataset's entire structure (10 stores × 50 items) is built for drill-down; every demand-forecasting dashboard example found uses store/item/department selectors as the primary interaction | LOW | Streamlit `st.selectbox`/`st.multiselect` in sidebar; default to "all" or first store/item |
| Actual vs. predicted time-series plot | This is the single chart every reviewer expects to see in 5 seconds — it's the visual proof the model works | LOW-MEDIUM | Plotly or Altair line chart; overlay actual (solid) vs. predicted (dashed) with the baseline as a third reference line strengthens the story |
| Headline metric display (RMSE/MAE/MAPE cards) | Numbers next to the chart let a non-technical recruiter register "this got better" without reading code | LOW | `st.metric()` widgets showing model metric next to baseline metric with delta |
| Date range selector | Lets reviewer see behavior in different seasons (holiday spike, etc.) without a giant unreadable multi-year chart | LOW | `st.slider` or `st.date_input` |
| Responsive load time on Streamlit Community Cloud free tier | A dashboard that times out or spinners forever kills the demo instantly — this is the single highest-risk failure mode for a linked-on-resume deployment | MEDIUM | Pre-compute predictions/artifacts at build time, don't retrain in-app; cache with `st.cache_data`; keep model artifact small (free tier has memory/size limits per PROJECT.md constraints) |

**Repo quality**

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| README stating the problem + headline result in the first paragraph | Hiring managers decide whether to keep reading in ~40 seconds; leading with pip-install instructions instead of the result is a documented anti-pattern | LOW | Lead with: what this predicts, the % improvement over baseline, a live demo link, then setup |
| Live demo link + screenshot/GIF | Deployment links (Streamlit, HF Spaces) are explicitly called out as high-value signals vs. notebook-only repos | LOW-MEDIUM (already scoped: Streamlit Cloud) | PROJECT.md already requires this — confirmed as table stakes, not a differentiator |
| One-command reproducibility (raw data → model → report) | Distinguishes "engineer" from "notebook tinkerer"; reviewers who actually try to run a repo and hit friction bounce immediately | MEDIUM | A CLI entrypoint (`python -m src.pipeline` or a `Makefile`/`invoke` task) chaining ingest → features → train → evaluate |
| Automated tests on pipeline functions | Unit tests on feature engineering (no leakage, correct shapes) and metric calculations are the standard signal of "this isn't throwaway code" | LOW-MEDIUM | Target: feature engineering functions, metric functions, data loading/schema — not the whole pipeline end-to-end |
| CI (GitHub Actions) running tests on push, with a badge in README | A green CI badge is a near-universal, low-cost trust signal reviewers scan for | LOW | Single workflow: install deps, run pytest, run ruff — badge auto-updates |
| Linting/formatting enforced (ruff + pre-commit) | Signals code hygiene without requiring the reviewer to read every line | LOW | ruff format + lint in pre-commit hook and CI |
| requirements.txt / pinned dependencies | Baseline reproducibility expectation; "the same tools, the same libraries, the same versions" is the first thing any reproduction attempt needs | LOW | `requirements.txt` or `pyproject.toml` with pinned versions |
| Sensible project structure (src/, tests/, data/, notebooks/ separated) | A flat pile of notebooks reads as unfinished; a `cookiecutter-data-science`-style layout is the recognized convention reviewers pattern-match against | LOW | Doesn't need the full cookiecutter template — just clear separation of concerns |

### Differentiators (Competitive Advantage)

Features that set this project apart from the sea of "Titanic classifier" and single-notebook Kaggle submissions that hiring managers explicitly say they ignore.

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| Explicit "no leakage" documentation in README/report (how walk-forward CV is done, how lag features are grouped) | Directly answers the question every ML-literate reviewer silently asks ("did they cheat on the split?"); most portfolio projects don't bother explaining this, so explaining it stands out | LOW | A short "Methodology" section or diagram; costs almost nothing once the pipeline itself does it right |
| Feature importance / SHAP plot for the XGBoost model | Shows the candidate can explain *why* the model works, not just that it scores well — a common interview follow-up question answered proactively in the artifact itself | LOW-MEDIUM | `xgboost`'s built-in `plot_importance` is nearly free; SHAP adds more polish but more compute/dependency weight — built-in importance is enough for the 2-week budget |
| Error analysis by segment (which stores/items the model struggles with, worst-case residual plots) | Shows analytical maturity beyond a single aggregate metric — this is explicitly requested in PROJECT.md's "evaluation report with error-analysis plots" and matches what strong forecasting write-ups do | LOW-MEDIUM | Bar chart of MAPE/WAPE by store or item; residual histogram; a "top 5 worst-forecast series" table |
| Downloadable forecast/results table from the dashboard | Small UX touch showing product thinking beyond "just a chart" | LOW | `st.download_button` on a filtered dataframe — cheap add once filters exist |
| Deployed AND locally runnable, both documented with exact commands | Doubles as a fallback if Streamlit Cloud has an outage during a screen-share interview, and shows engineering care about "days it needs to work" reliability | LOW (already scoped) | PROJECT.md already requires both — confirmed as differentiator-strength requirement, not filler |
| Screen recording of the dashboard in the README/resume link | Insurance against the live demo being asleep/cold-starting (Streamlit Cloud free tier sleeps after inactivity) when a recruiter clicks at 2am | LOW | 30-60 second Loom/GIF; PROJECT.md already lists this as a deliverable |
| Retail-domain framing tied to local market (Twin Cities retail employers) in the README narrative | Makes the project read as intentional and targeted rather than generic, which is a differentiator specifically for this audience per PROJECT.md's stated purpose | LOW | One or two sentences in README connecting dataset choice to why it matters for retail employers |

### Anti-Features (Commonly Requested, Often Problematic)

Features that look impressive on paper but are the wrong bet inside a 2-week solo timeline, or that actively undermine the "honest, explainable comparison" story. PROJECT.md already excludes several of these; research confirms those calls and surfaces a few more.

| Feature | Why Requested | Why Problematic | Alternative |
|---------|---------------|------------------|-------------|
| Multiple ML models (LSTM/Prophet/ARIMA alongside XGBoost) | "More models = more impressive/more thorough" | Dilutes the single clean headline number; each added model roughly doubles validation/debugging surface for marginal signal — research on winning Kaggle solutions shows even competitive entries won with tuned gradient boosting alone, not model zoos | Keep the two-model story (seasonal-naive baseline vs. XGBoost) already scoped; mention other models as "future work" in the README to show awareness without building them |
| MAPE as the only metric | It's the most recognizable percentage-based metric to non-technical reviewers | MAPE is mathematically broken at or near zero-demand days/items (division by ~0 causes huge or undefined values) — a reviewer who knows this will read MAPE-only reporting as a red flag, not a strength | Report RMSE + MAE always; add WAPE (or MAPE with a documented floor/exclusion rule for near-zero actuals) as the percentage metric |
| Real-time/streaming data ingestion or live retraining in the dashboard | Feels more "production-grade" | Static Kaggle dataset has no live source to stream from; building fake real-time infra adds complexity with zero corresponding capability — already correctly excluded in PROJECT.md | Batch pipeline with a clearly dated "as of" snapshot; mention real-time as a natural extension in README |
| In-app model retraining or hyperparameter search UI in Streamlit | "Interactive ML" looks flashy | Streamlit Cloud free tier has tight memory/CPU limits; retraining in-app risks timeouts/crashes during exactly the moment a recruiter is watching | Pre-train and pre-compute predictions/artifacts at build time; dashboard only reads, never trains |
| Docker / docker-compose | "Real engineers containerize everything" | Adds setup and CI time against a 2-week deadline for a single-service Streamlit app that doesn't need orchestration; already correctly excluded in PROJECT.md | `requirements.txt` + documented Python version is sufficient reproducibility for this scope |
| Full MLOps monitoring/drift detection/alerting | Sounds senior-level | Requires a live production feedback loop that a static-dataset, resume-linked demo fundamentally doesn't have — building fake monitoring for data that never changes is empty theater | Note "monitoring/drift detection" as a documented future-work bullet instead of building non-functional dashboards for it |
| Auth/user accounts/multi-tenant dashboard | Makes the app "feel like a real product" | Zero value for a public single-purpose demo link; adds a whole new failure surface (login bugs) right before a recruiter needs to click and see results instantly | Fully public, no-login dashboard — friction-free is the actual requirement here |
| Cloud infra beyond Streamlit Community Cloud (AWS/GCP/Azure, SageMaker, Vertex) | "Shows cloud skills" | Free-tier Streamlit Cloud already satisfies "live deployed URL"; cloud infra adds cost/complexity/config risk for no additional signal at internship-application level — already excluded in PROJECT.md | If cloud experience needs to be shown, do it in a separate, smaller project — don't bolt it onto this one under deadline pressure |
| Chasing leaderboard-level accuracy via heavy hyperparameter search | "Best score wins" instinct from Kaggle culture | The story here is pipeline engineering and honest comparison, not squeezing out the last 0.5% RMSE — heavy tuning burns days for a number nobody but the candidate will notice; already excluded in PROJECT.md | Light tuning (a handful of manually chosen or `RandomizedSearchCV`-light XGBoost params) is enough; spend saved time on the dashboard/tests/README instead |

## Feature Dependencies

```
Raw data ingestion + cleaning
    └──requires──> Calendar/lag/rolling feature engineering (grouped per store-item)
                       └──requires──> Walk-forward time-series validation
                                          └──requires──> Seasonal-naive baseline computed on same folds
                                          └──requires──> XGBoost model trained on same folds
                                                             └──requires──> RMSE/MAE/WAPE metrics per fold
                                                                                └──requires──> Evaluation report + error-analysis plots
                                                                                                    └──requires──> Streamlit dashboard (actual vs. predicted, metric cards)
                                                                                                                        └──requires──> Deployment to Streamlit Community Cloud

Unit tests (feature engineering + metrics) ──requires──> Pipeline functions exist as importable, testable units (not notebook-only code)
GitHub Actions CI ──requires──> Unit tests + ruff config exist
One-command CLI ──requires──> All pipeline stages implemented as callable functions/scripts

Feature importance plot ──enhances──> Evaluation report (differentiator, not blocking)
Error analysis by segment ──enhances──> Evaluation report (differentiator, not blocking)
Downloadable forecast table ──enhances──> Dashboard filters (requires filters to exist first)
Screen recording ──enhances──> README (do last, after dashboard is stable)

Multiple ML models (anti-feature) ──conflicts──> Single clean headline metric story
In-app retraining (anti-feature) ──conflicts──> Streamlit Cloud free-tier reliability
```

### Dependency Notes

- **Walk-forward validation requires feature engineering to be leakage-safe first:** if lag/rolling features are computed globally before splitting, the CV loop is validating a lie no matter how correctly the splits themselves are dated. Feature engineering must group by `(store, item)` and shift before any rolling/CV logic runs.
- **XGBoost and the seasonal-naive baseline must share the exact same folds and test windows:** the "% improvement over baseline" headline number is only defensible if both models are scored on identical held-out periods.
- **The dashboard's "actual vs. predicted" chart requires the evaluation report's prediction artifacts to already exist:** don't build dashboard plotting logic against live model inference in-app; read from a pre-computed predictions file/artifact produced by the CLI pipeline.
- **CI requires tests to exist before it has anything to run:** sequence tests before wiring the GitHub Actions workflow, even though both are "table stakes" — this affects roadmap phase ordering.
- **Downloadable forecast table enhances but depends on filters:** it should reuse whatever dataframe the store/item filters already produced, not add a separate data path.
- **Multiple models conflicts with the single clean headline metric:** adding LSTM/Prophet doesn't just cost build time, it structurally competes with the "one measurable headline result" Core Value in PROJECT.md — this is a genuine conflict, not just extra scope.

## MVP Definition

### Launch With (v1)

Minimum to satisfy PROJECT.md's Core Value — a recruiter clicking the live link sees actual-vs-predicted working plus one headline metric, backed by a clean tested repo. This list is essentially PROJECT.md's Active Requirements, organized by build order.

- [ ] Clean, per-store-item grouped calendar + lag + rolling feature set — the pipeline has nothing to validate or model without this
- [ ] Seasonal-naive baseline — establishes the number XGBoost must beat
- [ ] XGBoost model with walk-forward (multi-fold) time-series validation, no leakage — the technical core of the credibility story
- [ ] RMSE, MAE, and WAPE (or leakage-safe MAPE) computed for both models on identical folds — a single metric isn't defensible under scrutiny
- [ ] Evaluation report with at least one error-analysis plot (residuals or by-segment error) — required by PROJECT.md and needed to fill the dashboard
- [ ] Streamlit dashboard: store/item filters, actual-vs-predicted plot, headline metric cards — the visible artifact recruiters actually see
- [ ] Deployed to Streamlit Community Cloud with a live URL, verified to load reliably (cached predictions, not in-app retraining)
- [ ] One-command CLI: raw data → trained model → report — the "engineer, not notebook" proof
- [ ] Unit tests on feature engineering + metric functions, GitHub Actions CI with README badge
- [ ] ruff + pre-commit configured and passing in CI
- [ ] README: leads with problem + headline result + live demo link, then setup instructions

### Add After Validation (v1.x)

Add only if the v1 list above is done with days remaining in the 2-week window — these are differentiators, not requirements.

- [ ] Feature importance plot (XGBoost built-in `plot_importance`) — add once the model and report pipeline are stable
- [ ] Error breakdown by store/item segment (worst-performing series table) — add once basic error-analysis plot exists and there's time to dig deeper
- [ ] Downloadable forecast CSV from the dashboard — add once filters and predictions display are working, it's a small increment
- [ ] Screen recording of the dashboard — do last, once the dashboard is stable and unlikely to change

### Future Consideration (v2+)

Explicitly deferred; note as "future work" bullets in the README to show awareness without building them under deadline pressure.

- [ ] Additional model comparisons (LightGBM, Prophet, LSTM) — defer because it dilutes the single clean headline number this project is built to deliver; revisit only as a separate follow-up project
- [ ] Prediction intervals / uncertainty quantification — valuable for a real forecasting product but nontrivial to do honestly with XGBoost in 2 weeks; defer until the point-forecast story is solid
- [ ] Docker packaging, cloud infra beyond Streamlit Cloud, MLOps monitoring/drift detection, auth — defer indefinitely for this project; each solves a problem this static, public, single-purpose demo doesn't have

## Feature Prioritization Matrix

| Feature | User Value | Implementation Cost | Priority |
|---------|------------|---------------------|----------|
| Calendar + lag + rolling features (grouped) | HIGH | LOW-MEDIUM | P1 |
| Seasonal-naive baseline | HIGH | LOW | P1 |
| XGBoost + walk-forward validation, no leakage | HIGH | MEDIUM | P1 |
| RMSE/MAE/WAPE metrics on shared folds | HIGH | LOW | P1 |
| Evaluation report with error-analysis plot | HIGH | LOW-MEDIUM | P1 |
| Streamlit dashboard (filters + actual-vs-predicted + metric cards) | HIGH | MEDIUM | P1 |
| Streamlit Cloud deployment (reliable load) | HIGH | LOW-MEDIUM | P1 |
| One-command CLI reproducibility | HIGH | MEDIUM | P1 |
| Unit tests + CI badge | HIGH | LOW-MEDIUM | P1 |
| ruff + pre-commit | MEDIUM | LOW | P1 |
| README with headline result + demo link | HIGH | LOW | P1 |
| Feature importance plot | MEDIUM | LOW | P2 |
| Error breakdown by segment | MEDIUM | LOW-MEDIUM | P2 |
| Downloadable forecast table | LOW-MEDIUM | LOW | P2 |
| Screen recording | MEDIUM | LOW | P2 |
| Additional models (LSTM/Prophet) | LOW | HIGH | P3 |
| Prediction intervals | LOW-MEDIUM | HIGH | P3 |
| Docker / cloud infra / MLOps monitoring / auth | LOW | HIGH | P3 (do not build) |

**Priority key:**
- P1: Must have for launch (matches PROJECT.md Active Requirements)
- P2: Should have, add when time remains inside the 2-week window
- P3: Nice to have in theory, explicitly out of scope for this milestone — mention as future work only

## Competitor Feature Analysis

"Competitors" here are other publicly visible demand-forecasting Streamlit apps/portfolio projects a recruiter might have already seen, which raises the bar for what reads as differentiated.

| Feature | Typical Kaggle-kernel-style demand forecasting repo | Typical polished portfolio Streamlit forecasting app | Our Approach |
|---------|------------------------------------------------------|-------------------------------------------------------|--------------|
| Validation methodology | Often a single random or naive train/test split; leakage in lag/rolling features is common | Usually a proper chronological split, walk-forward CV less consistently present | Walk-forward, multi-fold, leakage-documented — matches the better half of the field, explicitly called out in README |
| Baseline comparison | Frequently absent — jumps straight to "here's my RMSE" with no reference point | Sometimes present (naive/last-value baseline) | Seasonal-naive baseline required and headlined, per PROJECT.md |
| Metrics reported | Usually MAPE only, or RMSE only | Sometimes RMSE + MAPE together | RMSE + MAE + WAPE/leakage-aware MAPE — more rigorous than most examples found |
| Dashboard interactivity | Rare — most Kaggle kernels stop at static notebook plots | Store/item/department filters, actual-vs-predicted line chart, MAPE metric card (per Alabado/SupplyChainDataModelling/Favorita-style examples found) | Matches the polished-app pattern: filters + actual-vs-predicted + metric cards, plus downloadable results as a small edge |
| Deployment | Notebook-only, no live link, most common failure mode called out by hiring-manager sources | Deployed to Streamlit Cloud, sometimes HF Spaces | Deployed to Streamlit Cloud + runnable locally + screen recording as fallback — redundant reliability most examples lack |
| Repo engineering signals (tests/CI/lint) | Almost never present in Kaggle-kernel-style repos | Inconsistently present even in polished portfolio apps | Tests + CI badge + pre-commit + one-command CLI — this is where this project can most clearly separate itself, since it's the least commonly done well |

## Sources

- [Lag and Rolling Features: A Complete Guide for Time Series ML — Analytics Vidhya](https://www.analyticsvidhya.com/blog/2026/02/lag-and-rolling-features/) — MEDIUM confidence, cross-referenced with multiple other sources
- [Use XGBoost for Time-Series Forecasting — Analytics Vidhya](https://www.analyticsvidhya.com/blog/2024/01/xgboost-for-time-series-forecasting/) — MEDIUM
- [Time Series Forecasting with XGBoost and LightGBM: Predicting Energy Consumption with Lag Features — Medium](https://medium.com/@geokam/time-series-forecasting-with-xgboost-and-lightgbm-predicting-energy-consumption-with-lag-features-dbf69970a90f) — MEDIUM
- [Enhancing Time Series Forecasting with XGBoost: Rolling Statistics and Moving Averages — Medium](https://medium.com/@geokam/enhancing-time-series-forecasting-with-xgboost-incorporating-rolling-statistics-and-moving-c12d136ad0a9) — MEDIUM
- [Walk-Forward Validation Strategy — Emergent Mind](https://www.emergentmind.com/topics/walk-forward-validation-strategy) — MEDIUM
- [Time Series Cross-Validation: Techniques & Implementation — Analytics Vidhya](https://www.analyticsvidhya.com/blog/2026/03/time-series-cross-validation/) — MEDIUM
- [Avoiding Data Leakage in Timeseries 101 — Towards Data Science](https://towardsdatascience.com/avoiding-data-leakage-in-timeseries-101-25ea13fcb15f/) — MEDIUM
- [Ultimate Guide to Forecast Accuracy Metrics — Procuzy](https://procuzy.com/blog/ultimate-guide-to-forecast-accuracy-metrics/) — MEDIUM, corroborated by multiple metric-comparison sources
- [What Does MAPE Mean in Forecasting and When It Fails — ScienceInsights](https://scienceinsights.org/what-does-mape-mean-in-forecasting-and-when-it-fails/) — MEDIUM
- [A new metric of absolute percentage error for intermittent demand forecasts — ScienceDirect](https://www.sciencedirect.com/science/article/pii/S0169207016000121) — MEDIUM-HIGH (peer-reviewed)
- [GitHub — jhihan/Store-Item-Demand-Forecasting-Challenge](https://github.com/jhihan/Store-Item-Demand-Forecasting-Challenge) — MEDIUM (community solution, not official)
- [Machine Learning for Retail Demand Forecasting — Towards Data Science](https://towardsdatascience.com/machine-learning-for-store-demand-forecasting-and-inventory-optimization-part-1-xgboost-vs-9952d8303b48/) — MEDIUM
- [Using GitHub as a Portfolio When Applying for Jobs — GitHub Community Discussion](https://github.com/orgs/community/discussions/169760) — LOW-MEDIUM (community discussion, directionally useful)
- [ML Engineer Portfolio Projects That Will Get You Hired in 2025 — Medium](https://medium.com/@santosh.rout.cr7/ml-engineer-portfolio-projects-that-will-get-you-hired-in-2025-98df2b04478f) — LOW-MEDIUM
- [Why Your GitHub May Matter More Than Your Degree — phData](https://www.phdata.io/blog/why-your-github-may-matter-more-than-your-degree/) — MEDIUM (industry blog, hiring-practice focused)
- [Build an ML Portfolio That Gets You Hired in 2026 — Let's Data Science](https://letsdatascience.com/blog/the-ml-portfolio-that-actually-gets-you-hired-in-2026) — LOW-MEDIUM
- [Portfolio Projects That Get You Hired for Machine Learning Jobs — machinelearningjobs.co.uk](https://machinelearningjobs.co.uk/career-advice/portfolio-projects-that-get-you-hired-for-machine-learning-jobs-with-real-github-examples-) — LOW-MEDIUM
- [Demand_Forecasting · Streamlit (Alabado)](https://alabado-demandforecastingpy.streamlit.app/) — live example app, MEDIUM
- [GitHub — josericodata/SupplyChainDataModelling](https://github.com/josericodata/SupplyChainDataModelling) — MEDIUM
- [Building A Sales Forecasting App with Streamlit — Medium (Bright Eshun)](https://brighteshun.medium.com/building-a-sales-forecasting-app-with-streamlit-438f8953b67b) — MEDIUM
- [How to Build a Streamlit App for Favorita Grocery Sales Forecasting — LinkedIn](https://www.linkedin.com/pulse/how-build-streamlit-app-favorita-grocery-sales-forecasting-oiro) — LOW-MEDIUM
- [Cookiecutter Data Science — drivendataorg](https://github.com/drivendataorg/cookiecutter-data-science) — HIGH (widely-adopted standard reference)
- [How to Structure a Data Science Project for Readability and Transparency](https://khuyentran1401.github.io/reproducible-data-science/structure_project/introduction.html) — MEDIUM
- Project context: `.planning/PROJECT.md` (already-decided scope and constraints, treated as ground truth for anti-features and MVP boundaries)

---
*Feature research for: retail demand forecasting portfolio project*
*Researched: 2026-07-15*
