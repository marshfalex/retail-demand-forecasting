# Pitfalls Research

**Domain:** Retail demand forecasting (time-series ML) — end-to-end portfolio project with Streamlit Cloud deployment
**Researched:** 2026-07-15
**Confidence:** HIGH (leakage/CV/MAPE/Streamlit limits — well-documented, multi-source verified); MEDIUM (portfolio-repo signal, dataset-specific headline-metric risk — synthesized from community sources + domain reasoning)

## Critical Pitfalls

### Pitfall 1: Lag/rolling features computed across group boundaries or into the future

**What goes wrong:**
Feature engineering for panel data (10 stores × 50 items × 5 years) creates lag and rolling-window features (`lag_7`, `rolling_mean_28`, etc.) without first grouping by `(store, item)`. A `shift()` or `rolling()` applied to the whole dataframe sorted only by date will pull values from a *different* store/item series into the current row — the model trains on nonsense correlations that don't exist at inference time. Separately, rolling windows that are centered or that include the current/target day (e.g., `rolling(7, center=True)` or a window that hasn't been shifted by at least 1 day) leak same-day or future information into the feature.

**Why it happens:**
`groupby(['store','item']).shift(n)` is easy to forget when working with long-format panel data; pandas will happily compute a rolling mean across the boundary between item 49's last day and item 50's first day. Centered or unshifted rolling windows are a common copy-paste error from generic (non-forecasting) time-series tutorials.

**How to avoid:**
- Always sort by `(store, item, date)` and apply `groupby(['store','item'])` before any `shift`/`rolling`/`ewm` call.
- Enforce lag ≥ 1 (never use `shift(0)`); for rolling stats, compute on the *already-shifted* series (`groupby(...).shift(1).rolling(window)`), never on the raw target directly.
- Write a unit test that asserts, for a synthetic 2-series dataframe, that no lag feature for series A ever equals a raw value from series B.
- Add an assertion/test that `lag_k` for day `t` equals the true target value at `t-k` within the *same* store-item group, and is `NaN` (not backfilled) for the first `k` rows of each group.

**Warning signs:**
- Suspiciously high validation R²/very low error on the very first CV fold.
- Feature importance dominated by a single lag feature with near-perfect correlation to the target.
- NaNs after lag/rolling creation don't align with the start of each group (too few or too many NaNs).

**Phase to address:** Feature engineering / data pipeline phase — before any model training begins.

---

### Pitfall 2: Random (shuffled) cross-validation instead of temporal splits

**What goes wrong:**
Using `sklearn.model_selection.KFold(shuffle=True)` or a plain random `train_test_split` on a time-ordered dataset lets the model train on rows from *after* the validation dates and test on rows from *before* them. Because lag/rolling features already encode recent history, a randomly-shuffled split effectively lets the model "see the answer" via adjacent rows in the fold, producing validation metrics that look excellent but collapse in true forward-looking use. This is the single most common way portfolio time-series projects silently inflate their reported accuracy.

**Why it happens:**
Random K-fold CV is the sklearn default habit from tabular/non-temporal ML; `cross_val_score` with default settings shuffles for classification/regression by convention in tutorials copied into forecasting projects. It also "looks" more rigorous (5-fold vs a single split) even though it's invalid here.

**How to avoid:**
- Use `sklearn.model_selection.TimeSeriesSplit` (or a custom rolling-origin / walk-forward split) so every training fold is strictly earlier in time than its validation fold.
- For panel data, ensure the split is on a *global* cutoff date applied to all store/item series simultaneously — not a per-series random split — so the evaluation mirrors a real "forecast the next N days for everything" scenario.
- Hold out a final block of the most recent dates (e.g., last 8-12 weeks) untouched by any CV fold, used exactly once for the final reported number.
- Explicitly document in the README which dates were used for train/validation/test.

**Warning signs:**
- CV standard deviation across folds is suspiciously tight/low.
- Metrics improve when `shuffle=True` vs `shuffle=False`/`TimeSeriesSplit` on the same model — this delta itself is a leakage signal worth reporting as a finding.

**Phase to address:** Model training & validation phase — the validation strategy must be fixed before either baseline or XGBoost is scored, since both need to be judged on the identical scheme.

---

### Pitfall 3: Global feature statistics fit on the full dataset (including future/test data)

**What goes wrong:**
Computing per-store or per-item aggregate features (mean sales, target encoding, item popularity rank, scaler `fit()`) over the *entire* dataset before splitting means those aggregates already "know" about test-period values. This is subtler than lag leakage because it doesn't show up as an obviously-too-good feature — it's baked into normalization or encoding.

**Why it happens:**
Feature engineering is usually done once, in a single pass, before the train/test split is even applied — it feels natural to compute "average sales for store 3, item 12" over "all the data we have."

**How to avoid:**
- Any statistic used as a feature (means, encodings, min/max for scaling) must be computed only on the training portion up to the cutoff date, then applied (not recomputed) to validation/test rows — same discipline as `fit_transform` on train / `transform` on test.
- For expanding-window features (e.g., "cumulative average sales to date"), compute them as of each row's own date, not as a single global constant.
- Prefer a pipeline (sklearn `Pipeline` or explicit train-only fit) so this can't be forgotten when the validation split changes.

**Warning signs:**
- A "static" feature (same value across all rows for a given store/item) that correlates suspiciously well with the target.
- Feature engineering code has no reference to a cutoff date or train/test boundary at all.

**Phase to address:** Feature engineering / data pipeline phase.

---

### Pitfall 4: MAPE (and mean-based metrics) misrepresenting accuracy on zero/low-demand days

**What goes wrong:**
MAPE divides by the actual value, so it is undefined at zero demand and explodes toward infinity for low-demand days, even for small absolute errors. If the dataset (or a subset of low-selling store/item pairs) has zero or near-zero days, a single MAPE number reported as "the headline metric" can be dominated by a handful of near-zero-demand rows, making the model look far worse (or, if those rows are silently dropped, deceptively better) than it actually is. This is a well-documented, sourced failure mode in forecasting literature (Hyndman & Koehler and others recommend MASE/WMAPE specifically because of this).

**Why it happens:**
MAPE is the metric non-specialists reach for first because it's intuitive ("X% off"), and most tutorials report it without checking whether the target series contains zeros.

**How to avoid:**
- Check the target distribution for zeros/near-zeros before choosing a headline metric; the Kaggle Store Item dataset is fairly dense (daily sales rarely zero) but should still be verified, not assumed — and the Walmart fallback dataset (used if the primary is swapped) has many zero/negative (returns) values that make raw MAPE actively misleading.
- Report RMSE and MAE (scale-dependent but always defined) as primary metrics, and add MASE or WMAPE (weighted MAPE, i.e., `sum(|error|) / sum(|actual|)`) as the percentage-style metric instead of row-wise MAPE, since it doesn't blow up per-row.
- If MAPE is reported for narrative reasons (recruiters read "% improvement" easily), compute it only on days with actual demand above a documented threshold, and disclose that threshold in the README/report — never silently exclude zeros without saying so.
- Do not average MAPE naively across store-item pairs of very different volume — low-volume series will dominate the average and misrepresent overall performance; use volume-weighted aggregation (WMAPE) for the top-line number.

**Warning signs:**
- MAPE value that is very large (>100%) or `inf`/`NaN` for any store-item slice.
- Reported single-number MAPE differs wildly from a manual spot-check on a specific plot.

**Phase to address:** Evaluation / reporting phase, but the metric *choice* should be decided during the model-training/validation phase design so both baseline and XGBoost are scored identically.

---

### Pitfall 5: Weak or mismatched baseline inflating the XGBoost "% improvement" headline

**What goes wrong:**
The entire portfolio narrative rests on one number: XGBoost's improvement over the baseline. That number is only meaningful if the baseline is a genuinely competitive, honestly-implemented seasonal-naive forecast evaluated under the *exact same* protocol (same dates, same store/item slices, same metric, same missing-data handling) as XGBoost. Common ways this goes wrong: (a) implementing a strawman baseline (e.g., overall mean, or "yesterday's value" for data with strong weekly/yearly seasonality) instead of a true seasonal-naive (same weekday last week / same date last year), which is trivial to beat and produces a meaninglessly large improvement number; (b) evaluating the baseline on fewer or different rows than XGBoost (e.g., baseline can't produce a value for the first year due to no "last year" reference, so it's implicitly evaluated on an easier, more recent subset); (c) tuning XGBoost hyperparameters against the test set (data snooping) while the baseline gets no equivalent "tuning," making the comparison unfair in the model's favor.

**Why it happens:**
Time pressure (2-week build) pushes toward the simplest baseline to "get a number" quickly, and it's easy to not notice that the baseline and the ML model are silently evaluated on different rows or under different assumptions.

**How to avoid:**
- Implement seasonal-naive explicitly as "predict same store-item value from the matching period last year" (or last comparable season) — the plan already specifies this; keep it honest by using the *actual* corresponding historical value, not a proxy.
- Evaluate baseline and XGBoost on the identical held-out date range and identical store/item rows; if the seasonal-naive baseline cannot be computed for some early rows (no prior year available), exclude those same rows from the XGBoost evaluation too, and state the excluded window explicitly in the README.
- Reserve one true, never-touched holdout period for the final reported comparison; use only earlier CV folds for any hyperparameter tuning, and apply the same amount of "effort" conceptually to both approaches (no free retuning of one model type after seeing test results).
- Sanity-check the story before committing to it: run the seasonal-naive baseline early (first pass, no polish) to see how strong it already is. Highly seasonal, low-noise datasets (the Store Item Demand Forecasting Challenge is famously "clean"/near-synthetic) sometimes have a seasonal-naive baseline that is already very good, leaving only a modest single-digit-percent improvement for XGBoost — that is a *realistic and still valid* result, but the README/demo narrative should be written to match reality (e.g., emphasize per-store/per-item error reduction, or performance during promotions/holidays where naive fails more) rather than promising a large headline number before it's measured.

**Warning signs:**
- XGBoost "beats" baseline by an implausibly large margin (>50-70% error reduction) on a smooth, low-noise dataset — a red flag for either baseline weakness or leakage in the ML pipeline (see Pitfalls 1-3).
- Baseline and XGBoost row counts differ in the evaluation output.

**Phase to address:** Baseline-model phase should establish and lock the evaluation protocol; XGBoost phase must reuse it unchanged. Add an explicit roadmap checkpoint after the baseline is scored to sanity-check the "story" before deep-diving into XGBoost tuning.

---

### Pitfall 6: Streamlit Community Cloud resource/runtime mismatches versus local development

**What goes wrong:**
Community Cloud apps get a hard **1 GB memory ceiling**; exceeding it produces a generic "over resource limits" error visible to anyone who opens the live demo link — exactly the audience (recruiters) this project is built for. Common causes in an ML dashboard: loading the full raw multi-year CSV plus a trained model plus generating multiple matplotlib/plotly figures per session without caching, re-running feature engineering/training inside the Streamlit script on every rerun instead of loading precomputed artifacts, or holding multiple large DataFrames in memory (raw + featurized + predictions) simultaneously. Separately, the deployed environment silently drifts from local dev: `requirements.txt` without pinned versions can resolve to different (newer) versions of `numpy`/`xgboost`/`pandas` on the cloud than were used locally, and Streamlit Cloud has been observed to re-resolve/update packages on app wake even when versions are pinned, occasionally breaking a previously-working deploy.

**Why it happens:**
Local dev machines have far more RAM than the free tier, so nothing warns the developer until the live demo is already linked on a resume; `requirements.txt` is often written casually ("whatever `pip freeze` gives locally today") rather than deliberately pinned and periodically re-verified.

**How to avoid:**
- Precompute and persist model artifacts and any expensive feature tables during the pipeline CLI run; the Streamlit app should only *load* small, pre-aggregated data (e.g., per-store/item daily series needed for the selected filter, or a compact predictions parquet), never re-run the full pipeline or retrain on each session.
- Use `st.cache_data`/`st.cache_resource` aggressively for data loading and model loading so repeated interactions don't reload from disk or recompute.
- Pin exact versions in `requirements.txt` (`xgboost==X.Y.Z`, `pandas==X.Y.Z`, `numpy==X.Y.Z`, `streamlit==X.Y.Z`) and re-test the deployed app after any redeploy to catch silent dependency drift; keep the pinned versions identical to what the model was pickled with (see Pitfall 7).
- Test the deployed app's memory footprint manually early (deploy a minimal version by day 3-4 of the 2-week timeline, not on the last day) so a resource-limit surprise doesn't happen right before the resume deadline.
- Keep the underlying dataset small in the deployed app: the Store Item Demand dataset (~913K rows, 10 stores × 50 items × 5 years) as raw CSV is tens of MB — fine to bundle, but avoid loading it as a wide pivot or generating all store×item combinations' plots eagerly; filter/aggregate lazily based on user-selected store/item.

**Warning signs:**
- App works fine locally but shows "This app has gone over its resource limits" only after deployment or after some interaction (a strong sign of accumulating memory across reruns without caching).
- Deploy succeeds one day and fails on a later "wake from sleep" with a dependency error, despite no code changes.

**Phase to address:** Dashboard/deployment phase — but the *design* decision (precompute artifacts vs. live compute in-app) should be made when the pipeline CLI is designed, so the dashboard only ever consumes finished outputs.

---

### Pitfall 7: Kaggle credentials and raw competition data committed to (or expected inside) the public repo

**What goes wrong:**
Two related mistakes: (1) committing a `kaggle.json` API token (or hardcoding a Kaggle username/key) to the repo so the pipeline can auto-download data — an immediate public credential leak once pushed to GitHub; (2) committing the raw Kaggle dataset CSV(s) directly into git without checking Kaggle's competition/dataset redistribution terms, and/or without Git LFS, bloating the repo and sometimes running into GitHub's 100MB hard file-size limit (25MB via the web UI) if the dataset grows or a different fallback dataset is used.

**Why it happens:**
For a solo 2-week project, the fastest path is "hardcode my Kaggle key so the pipeline just runs," and "just commit the CSV so anyone can clone and go" — both reasonable-feeling shortcuts under time pressure, but visible defects on a public portfolio repo that a recruiter clones.

**How to avoid:**
- Never commit `kaggle.json`. Document a `README` "Getting the data" step: user places their own `kaggle.json` in `~/.kaggle/` (or sets `KAGGLE_USERNAME`/`KAGGLE_KEY` env vars) and runs the documented Kaggle CLI/API download command as the first pipeline step. Add `kaggle.json` and `.kaggle/` to `.gitignore` explicitly.
- Do not rely on Kaggle auth inside the deployed Streamlit Cloud app at all — Streamlit Cloud has no interactive way to place a Kaggle token, and per-session Kaggle downloads would be slow/unreliable for demo purposes anyway. Instead, download and process the data once locally/in CI, and ship only the small, already-processed dataset (and/or precomputed predictions) that the dashboard needs, committed as a regular versioned file (or via Git LFS if it exceeds a few tens of MB).
- Check the specific Kaggle dataset's license/rules page for redistribution terms before committing any portion of the raw data to a public repo; when in doubt, keep the repo's committed data to the derived/processed subset needed for the demo rather than the full raw competition files, and document the download step for full reproduction.
- If any data file must be committed and exceeds GitHub's comfortable size, use Git LFS rather than raw commit (50MB warning / 100MB hard block on regular git).

**Warning signs:**
- `git log` history contains a `kaggle.json` file (even if later deleted — it's still in history and must be scrubbed/rotated).
- `git clone` of the repo is slow or the `.git` directory is unexpectedly large.

**Phase to address:** Data pipeline phase (credential handling + download step design) and repo-polish/CI phase (verify `.gitignore`, verify no secrets in history before making repo public).

---

### Pitfall 8: Pickled/serialized model incompatible between training and deployment environments

**What goes wrong:**
A model trained and pickled (`pickle`/`joblib`, or XGBoost's own `save_model`) locally with one set of library versions fails to load — or worse, loads but produces silently different predictions — when the Streamlit Cloud environment resolves slightly different versions of `xgboost`/`scikit-learn`/`numpy`. Scikit-learn explicitly documents that cross-version pickle compatibility is unsupported.

**Why it happens:**
The model artifact is trained once locally and just copied/committed for the dashboard to load; nobody re-verifies that the deployed environment's installed versions match the training environment until the live demo throws an error in front of a recruiter.

**How to avoid:**
- Prefer XGBoost's native `Booster.save_model()`/`load_model()` (JSON/UBJ format) over generic `pickle`/`joblib` for the XGBoost model specifically — it's explicitly designed for cross-version portability, unlike pickle.
- Pin identical library versions between the environment used to train (`requirements.txt` or a lockfile) and the Streamlit Cloud `requirements.txt`; treat these as one file, not two independently maintained lists.
- After deploying, actually click through the live app and confirm predictions match a known local sample output — add this as a manual step in the deployment checklist, not just "it built successfully."
- Include the exact library versions used for training in the README/report for reproducibility credibility.

**Warning signs:**
- Deploy succeeds (build passes) but predictions on the live app look different from local notebook output for the same inputs.
- A version-mismatch warning appears in Streamlit Cloud logs at app startup (worth checking logs even when the app "looks" fine).

**Phase to address:** Model training phase (choose serialization format) and dashboard/deployment phase (verify parity post-deploy).

---

## Technical Debt Patterns

| Shortcut | Immediate Benefit | Long-term Cost | When Acceptable |
|----------|-------------------|----------------|-----------------|
| Skip `TimeSeriesSplit`/walk-forward CV, use a single train/test split | Faster to implement, one number to report | Can't show error stability across time; a single lucky/unlucky split can misrepresent the model; less credible in an interview when asked "how did you validate?" | Only for the very first exploratory pass, never for the reported headline metric |
| Hardcode Kaggle credentials or skip documenting the data-download step | Pipeline "just works" for you today | Credential leak risk; repo unusable/unreproducible for anyone else (including the recruiter who tries `git clone && run`) | Never on a public repo |
| Commit raw CSVs directly instead of a documented download step | One less setup step for reviewers | Repo bloat, possible redistribution license issues, GitHub size limits if dataset changes | Acceptable only for small, clearly-licensed derived/processed files, not full raw competition dumps |
| Compute features/train model live inside the Streamlit app on each run | Simpler app code, no separate artifact pipeline | Streamlit Cloud memory/runtime limits get hit; slow first load; harder to guarantee reproducible demo behavior | Never for the deployed app — fine only for local exploratory notebooks |
| Report MAPE only, no MASE/WMAPE/RMSE | Familiar, easy-to-explain single number | Misleading on low-volume or zero-demand slices; an interviewer familiar with forecasting will probe this immediately | Acceptable as a secondary, clearly-caveated metric alongside RMSE/MAE/WMAPE, never alone |
| Skip Git LFS, just keep dataset small enough to commit raw | Simpler repo, no LFS setup/quota concerns | Breaks if dataset or scope grows (e.g., switching to Walmart fallback, which is larger and includes more files) | Acceptable specifically because Store Item Demand dataset is small (tens of MB); revisit if Walmart fallback is used |

## Integration Gotchas

| Integration | Common Mistake | Correct Approach |
|-------------|----------------|-------------------|
| Kaggle API | Committing `kaggle.json` or hardcoding key/username in source | Document `~/.kaggle/kaggle.json` or `KAGGLE_USERNAME`/`KAGGLE_KEY` env var setup in README; `.gitignore` credentials; never fetch from Kaggle inside the deployed app |
| Streamlit Community Cloud | Assuming local RAM availability applies in production; unpinned `requirements.txt` | Cache data/model loading with `st.cache_data`/`st.cache_resource`; pin exact versions; precompute artifacts outside the app |
| GitHub Actions CI | Running the full data-download + train pipeline in CI on every push (slow, and CI runner may not have Kaggle secrets configured, or could leak them in logs) | Use a small fixture/sample dataset (or mocked data) for CI unit tests of pipeline functions; don't require live Kaggle download in CI; if Kaggle secrets are needed for an integration test, store them as GitHub Actions encrypted secrets, never in the workflow file |
| GitHub (large files) | Committing full raw dataset or large pickled models directly, hitting 50-100MB thresholds | Use Git LFS for any file over a few tens of MB, or keep only processed/derived data in the repo with a documented regeneration step |

## Performance Traps

| Trap | Symptoms | Prevention | When It Breaks |
|------|----------|------------|----------------|
| Recomputing feature engineering / retraining inside Streamlit app on every filter change | Laggy UI, memory creeps up per session, possible resource-limit error page | Precompute predictions/features once in the pipeline CLI; app only filters/loads pre-aggregated data; cache with `st.cache_data` | Immediately noticeable on Streamlit Cloud's 1GB limit, even with only a handful of store/item combinations if done naively |
| Loading full multi-year raw CSV into memory for every dashboard session instead of a slimmed/aggregated view | Slow initial load, memory pressure | Store a pre-aggregated (e.g., daily per store-item, or weekly summary) parquet for dashboard use; keep the full raw CSV only in the offline pipeline | Noticeable once actual/predicted + multiple chart types are all rendered per session |
| Generating plots for all 500 store×item combinations eagerly (e.g., precomputing every chart) | Long pipeline run time, large output artifacts | Generate charts on-demand based on the user's store/item filter selection | Breaks scalability if item/store count grows beyond this dataset's fixed 10×50 |

## Security Mistakes

| Mistake | Risk | Prevention |
|---------|------|------------|
| Kaggle API token committed to git history | Public credential exposure; token can be used to consume the owner's Kaggle quota or access their account data | `.gitignore` credentials from the start; if ever committed, rotate the Kaggle token and scrub git history before making the repo public |
| Streamlit secrets (if any used, e.g., for optional live-refresh features) stored in code instead of Streamlit Cloud's Secrets Management UI | Same exposure risk as above | Use `st.secrets` + Streamlit Cloud's secrets UI (or GitHub Actions encrypted secrets for CI), never inline |
| Unpickling a model artifact from an untrusted source in a demo/tutorial context | `pickle.load` can execute arbitrary code if the file is tampered with | Since this is a self-authored repo the risk is low, but avoid instructing README readers to `pickle.load` files downloaded from third parties; prefer XGBoost's native JSON model format where practical |

## UX Pitfalls

| Pitfall | User Impact | Better Approach |
|---------|-------------|-------------------|
| Dashboard shows only a single point-forecast line with no indication of typical error magnitude | Recruiter can't judge how good/bad the model actually is from the chart alone | Show actual vs. predicted with a visible error band or a small metric panel (RMSE/MAE/WMAPE for the selected store/item) next to the chart |
| Headline metric only shown as an isolated number on the README with no context of dataset/date range it applies to | Looks like a cherry-picked or unclear claim; skeptical reviewers discount it | State the exact holdout period, store/item scope, and metric definition next to the headline number, both in README and in the dashboard itself |
| No indication of which store/item combos have thin/zero-demand data if user filters into a low-volume slice | Confusing "0" or huge error % without explanation | Add a note or fallback message when a filtered slice has too little data for the seasonal-naive baseline to be meaningful (e.g., first year with no prior-year reference) |
| App has no visible loading state during first cold-start on Streamlit Cloud (which can take 10-30s after inactivity) | Recruiter clicks link, sees a blank/broken-looking page, and closes the tab within the ~30-40 second attention window documented for portfolio review | Keep initial load fast (small precomputed data, no live training) and consider a lightweight loading message; test the "cold start" experience, not just a warm session |

## "Looks Done But Isn't" Checklist

- [ ] **Time-series validation:** Says "no leakage" in README — verify by actually diffing metrics between `shuffle=True` and `TimeSeriesSplit`/walk-forward CV on the same model; if they're similar, something is still leaking.
- [ ] **Baseline vs. XGBoost comparison:** Reports one improvement %  — verify both models were scored on identical rows/dates/metric definition, and that the baseline uses true seasonal-naive logic (matching period last year), not a strawman.
- [ ] **Reproducible pipeline CLI:** README claims "one command from raw data to report" — verify by actually running it on a clean clone/environment (no leftover local artifacts, no hardcoded local paths, no undocumented manual step like placing `kaggle.json`).
- [ ] **Deployed dashboard:** Live URL is up — verify it survives a cold start (app asleep >~a few days on free tier) and that predictions match local output, not just that the page renders.
- [ ] **Tests + CI badge:** Green CI badge on README — verify the tests actually exercise leakage-prone logic (lag/rolling feature correctness, split boundaries), not just "imports work"/trivial smoke tests.
- [ ] **Metrics reporting:** RMSE/MAE/MAPE all present — verify MAPE (or its aggregate) isn't silently `inf`/dropped-rows on zero-demand days without disclosure.
- [ ] **Data provenance:** README says "reproducible from raw Kaggle data" — verify no `kaggle.json` or raw redistribution-restricted files are committed, and the documented download step actually works standalone.

## Recovery Strategies

| Pitfall | Recovery Cost | Recovery Steps |
|---------|---------------|-----------------|
| Discover leakage (Pitfalls 1-3) after XGBoost results are already "great" | MEDIUM | Re-run feature engineering with correct group-wise, shifted lag/rolling logic and `TimeSeriesSplit`; re-score both baseline and XGBoost; update README headline number — budget 1-2 focused days, do this well before the deadline, not the night before |
| Realize seasonal-naive baseline is nearly as good as XGBoost (small headline %) | LOW-MEDIUM | Reframe the story: report per-store/per-item error reduction, highlight specific periods (e.g., promotions/holidays/high-variance items) where XGBoost's edge is larger, and present it honestly as "modest but real, statistically validated improvement" — an honest, well-validated small number is a stronger interview story than an inflated one that collapses under questioning |
| Live Streamlit app hits resource limits or breaks after a redeploy | LOW | Slim the app's in-memory data (aggregate/precompute more), pin `requirements.txt` versions exactly, redeploy, and re-verify; keep a recorded screen-capture demo as an always-available fallback link on the resume in case the live app is temporarily down |
| Kaggle credential accidentally committed | MEDIUM | Rotate/regenerate the Kaggle API token immediately, then scrub it from git history (e.g., `git filter-repo` or BFG) before or immediately after making the repo public; do not just delete the file in a new commit (history still exposes it) |

## Pitfall-to-Phase Mapping

| Pitfall | Prevention Phase | Verification |
|---------|-------------------|---------------|
| Lag/rolling leakage across group boundaries | Feature engineering / data pipeline phase | Unit test on synthetic multi-series data confirming group-wise, shifted computation |
| Random CV instead of temporal split | Model training & validation phase | Confirm `TimeSeriesSplit`/walk-forward used; compare metrics against shuffled CV as a leakage smoke-test |
| Global stats fit on full data (encoding/scaling leakage) | Feature engineering / data pipeline phase | Code review / test: feature-generation functions take an explicit train cutoff date parameter |
| MAPE misrepresenting zero/low-demand accuracy | Model training (metric choice) + Evaluation/reporting phase | Report RMSE/MAE/WMAPE alongside MAPE; document any exclusion threshold |
| Weak/mismatched baseline inflating XGBoost claim | Baseline-model phase (lock protocol) verified again in XGBoost phase | Row-count and date-range parity check between baseline and XGBoost evaluation outputs |
| Streamlit Cloud memory/runtime drift from local | Dashboard/deployment phase (design: precompute vs. live-compute decided earlier, in pipeline phase) | Manually test deployed app (cold start + interactions) before treating deployment as done |
| Kaggle credentials / raw data committed | Data pipeline phase (download step design) + repo-polish/CI phase | `.gitignore` review; `git log` scan for secrets before making repo public |
| Pickled model version mismatch | Model training phase (serialization format) + deployment phase | Post-deploy prediction parity check against local sample output |

## Sources

- [Lag and Rolling Features: A Complete Guide for Time Series ML — Analytics Vidhya](https://www.analyticsvidhya.com/blog/2026/02/lag-and-rolling-features/)
- [Hidden Leaks in Time Series Forecasting (arXiv)](https://arxiv.org/html/2512.06932v1)
- [Data Leakage, Lookahead Bias, and Causality in Time Series Analytics — Medium](https://medium.com/@kyle-t-jones/data-leakage-lookahead-bias-and-causality-in-time-series-analytics-76e271ba2f6b)
- [What is Data Leakage in Machine Learning? — IBM](https://www.ibm.com/think/topics/data-leakage-machine-learning)
- [Avoiding Data Leakage in Time Series Analysis with TimeSeriesSplit — CodeCut](https://codecut.ai/cross-validation-with-time-series/)
- [How To Backtest Machine Learning Models for Time Series Forecasting — MachineLearningMastery.com](https://machinelearningmastery.com/backtest-machine-learning-models-time-series-forecasting/)
- [A new metric of absolute percentage error for intermittent demand forecasts — ScienceDirect](https://www.sciencedirect.com/science/article/pii/S0169207016000121)
- [Measuring Intermittent Demand: Forecast Accuracy and Inventory Metrics](https://www.yvonnebadulescu.com/post/measuring-intermittent-demand-forecast-accuracy-and-inventory-metrics)
- [Pitfalls of MAPE as a forecast accuracy metric — Medium](https://gangulym23.medium.com/pitfalls-of-mape-as-a-forecast-accuracy-metric-decff6877265)
- [Mind the naive forecast! A rigorous evaluation of forecasting models — Springer](https://link.springer.com/article/10.1007/s10489-025-06268-w)
- [Time Series Forecasting Made Simple (Part 2): Customizing Baseline Models — Towards Data Science](https://towardsdatascience.com/time-series-forecasting-made-simple-part-2-customizing-baseline-models/)
- [FreshRetailNet-50K: A Stockout-Annotated Censored Demand Dataset (arXiv)](https://arxiv.org/html/2505.16319v2)
- [Hitting memory limit of streamlit app — Streamlit Community](https://discuss.streamlit.io/t/hitting-memory-limit-of-streamlit-app/68389)
- [FAQ: This app has gone over its resource limits — Streamlit](https://discuss.streamlit.io/t/faq-this-app-has-gone-over-its-resource-limits/62973)
- [App dependencies for your Community Cloud app — Streamlit Docs](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies)
- [App works locally but fails on Streamlit Community Cloud (pandas/Python version issue) — Streamlit Community](https://discuss.streamlit.io/t/app-works-locally-but-fails-on-streamlit-community-cloud-pandas-python-version-issue/120665)
- [About large files on GitHub — GitHub Docs](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)
- [How to: storing large datasets in Github (using git lfs) — Medium](https://medium.com/theaiengineer/how-to-storing-large-datasets-in-github-using-git-lfs-34fdfbd8a339)
- [Root-level secrets for kaggle api — Streamlit Community](https://discuss.streamlit.io/t/root-level-secrets-for-kaggle-api/59116)
- [Kaggle Public API Documentation](https://www.kaggle.com/docs/api)
- [Model persistence — scikit-learn docs](https://scikit-learn.org/1.4/model_persistence.html)
- [15 Mistakes to Avoid When Presenting AI Projects on Your CV — Learnist.org](https://www.learnist.org/ai-projects-cv-mistakes-2026/)
- [Don't Build an ML Portfolio Without These Projects — Towards Data Science](https://towardsdatascience.com/dont-build-an-ml-portfolio-without-these-projects/)
- [Build an ML Portfolio That Gets You Hired in 2026 — Let's Data Science](https://letsdatascience.com/blog/the-ml-portfolio-that-actually-gets-you-hired-in-2026)

---
*Pitfalls research for: Retail demand forecasting portfolio project (Kaggle data → XGBoost vs. seasonal-naive → Streamlit Cloud dashboard)*
*Researched: 2026-07-15*
