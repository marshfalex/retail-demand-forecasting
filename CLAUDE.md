<!-- GSD:project-start source:PROJECT.md -->
## Project

**Retail Demand Forecasting**

An end-to-end retail demand forecasting project built as a portfolio/resume piece for AI/ML internship applications in the Twin Cities (Minneapolis–St. Paul) market. It takes a public retail dataset from raw data to a deployed forecasting tool — full pipeline, honest model comparison, and a live Streamlit dashboard — proving the builder can ship a working ML product, not just a notebook.

**Core Value:** A recruiter or hiring manager can click a live demo link (or watch a screen recording), see actual-vs-predicted demand working, and read one measurable headline result (XGBoost's % improvement over a seasonal-naive baseline) — all backed by a clean, tested, reproducible GitHub repo.

### Constraints

- **Timeline**: ~2 weeks to done-and-linkable — fall internship application season; scope must stay tight
- **Tech stack**: Python; XGBoost for the ML model; Streamlit for the dashboard; GitHub Actions for CI
- **Budget**: $0 — public dataset, free Streamlit Community Cloud tier, free GitHub CI
- **Data**: Public Kaggle dataset (static, batch); must be redistributable or fetchable via documented steps
- **Deployment**: Must run locally AND on Streamlit Community Cloud free tier (memory/size limits apply to model artifacts)
<!-- GSD:project-end -->

<!-- GSD:stack-start source:research/STACK.md -->
## Technology Stack

## Recommended Stack
### Core Technologies
| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| Python | **3.12** | Runtime | Hard constraint, not a preference: XGBoost 3.3.0 requires Python ≥3.12, NumPy 2.5.x requires Python ≥3.12, and Streamlit Community Cloud defaults new apps to 3.12. Pinning 3.12 everywhere (local venv, CI matrix, Streamlit's Advanced Settings "Python version" dropdown) is the only version that satisfies every dependency simultaneously. Do not use 3.13 unless you verify XGBoost/NumPy wheels exist for it at build time — 3.12 is the safe, verified intersection. |
| pandas | **3.0.3** (pin exact, not `>=`) | DataFrame ops, feature engineering | Current stable major as of mid-2026 (3.0.0 shipped Jan 2026, now 4 patch releases in). Streamlit added Pandas 3.x support in 1.56.0, so the dashboard layer is compatible. **Pin exactly `3.0.3`** — `3.0.4` was released June 28, 2026 and yanked days later for reported datetime segfaults. Using `pandas>=3.0` in a lockfile risks silently resolving to a yanked/broken build if it briefly reappears in a mirror; pin the exact patch. |
| XGBoost | **3.3.0** | Gradient-boosted model for demand forecasting | Standard choice for tabular regression with mixed categorical/lag/seasonal features; strong out-of-box performance, native `early_stopping_rounds`, handles the store×item feature matrix well without scaling. Requires Python ≥3.12 (see above). |
| scikit-learn | **1.9.0** | `TimeSeriesSplit`, metrics (MAE/RMSE), preprocessing (encoders) | `TimeSeriesSplit` is the standard, dependency-light way to do walk-forward/expanding-window CV without pulling in a full forecasting framework (sktime/mlforecast are unnecessary for this scope — see "What NOT to Use"). Supports Python ≥3.10, so no conflict with the 3.12 pin. |
| Streamlit | **≥1.56.0** (latest: **1.59.2**) | Dashboard UI, deployment target | Must be ≥1.56.0 for Pandas 3.x support — this is a hard version floor, not a suggestion. Streamlit supports Python 3.10–3.14. Community Cloud is free, zero-infra, and gives a clickable resume URL, matching the project's $0 budget and "live demo" requirement. |
### Supporting Libraries
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| plotly | **≥6.9.0** | Interactive charts inside the Streamlit dashboard (actual vs. predicted, store/item drill-down) | Use for anything the user interacts with (hover tooltips, zoom, filter-driven re-render) — Streamlit + Plotly is the standard combo for interactive dashboards and avoids Matplotlib's re-render lag on every widget change. |
| matplotlib + seaborn | latest (matplotlib ≥3.9, seaborn ≥0.13) | Static plots for the offline evaluation report (error distributions, residuals, PNG for README) | Use for anything that gets saved as a static image and embedded in the README/report — no need for interactivity there, and matplotlib is simpler for scripted, reproducible figure generation in a pipeline step. |
| typer | latest (≥0.15) | Reproducible pipeline CLI (`raw data → trained model → report` in one command) | Type-hint-driven CLI framework built on Click; gives you `python -m pipeline run` style commands with almost no boilerplate, and is the current standard for "clean CLI" portfolio signal in Python. |
| kagglehub | **≥0.3.1** | Programmatic dataset download for reproducibility | Preferred over the raw `kaggle` CLI for the Store Item Demand Forecasting Challenge because it needs no manual `kaggle.json` placement for public datasets and is the direction Kaggle is pushing new tooling. **Caveat:** this is a *competition* dataset — you still must accept the competition rules on kaggle.com in a browser once before `kagglehub.competition_download(...)` or `kaggle competitions download` will succeed programmatically, even with credentials configured. Document this manual step in the README. |
| kaggle | **2.2.3** | Fallback dataset download / CI-friendly auth via `KAGGLE_USERNAME`/`KAGGLE_KEY` env vars | Use in GitHub Actions CI (as a repo secret) if you decide to fetch data at CI/build time rather than committing a cached copy; env-var auth avoids writing `kaggle.json` to disk in a runner. |
| joblib or XGBoost native format | joblib latest, or built-in | Model persistence | Prefer `Booster.save_model("model.json")` (XGBoost's native serialization) over `pickle`/`joblib` for the trained model — it's version-portable across XGBoost releases and avoids the classic "pickled model breaks after a library upgrade" pitfall. Use `joblib` only if you wrap XGBoost inside a scikit-learn `Pipeline` with preprocessing steps that need joint serialization. |
| PyYAML | latest (≥6.0) | Pipeline config (paths, hyperparameters, CV settings) | Use a small `config.yaml` read at CLI startup so hyperparameters aren't hardcoded — keeps the "one command reproducible pipeline" honest and demo-friendly without pulling in a heavier config framework like Hydra (unnecessary for this scope). |
### Development Tools
| Tool | Purpose | Notes |
|------|---------|-------|
| ruff | Linting + formatting (replaces flake8/black/isort in one tool) | Pin `ruff==0.15.21` in both `pyproject.toml` `[dev]` deps and `.pre-commit-config.yaml` (`astral-sh/ruff-pre-commit` rev `v0.15.21`) so local, pre-commit, and CI all lint identically. Configure `ruff-check` before `ruff-format` in the pre-commit hook order. |
| pre-commit | Git hook runner | Framework itself: `pre-commit==4.6.0`, requires Python ≥3.10. Use it to gate ruff (and optionally a fast pytest smoke run) before every commit — this is what the "engineer, not notebook" signal is checking for. |
| pytest | Test runner for pipeline unit tests | Pin `pytest>=9.0,<10` (latest patch: 9.1.1). Pytest 9.0 (Nov 2025) removed 8.x-cycle deprecations (nose-style setup/teardown, `pytest.collect`, yield tests) — write tests in the modern style from day one; don't copy old Stack Overflow snippets using yield-based fixtures. |
| pytest-cov | Coverage reporting for CI badge | Optional but cheap "engineer" signal — coverage % badge on README alongside the CI badge. |
| GitHub Actions (`actions/checkout`, `actions/setup-python`) | CI: lint, test, (optionally) smoke-run the pipeline CLI | Use `actions/checkout@v6` and `actions/setup-python@v6` with `python-version: "3.12"` and `cache: "pip"` (or `cache: "uv"` if adopting `uv`). Caching cuts install time 60–70% on repeat CI runs — worth it even for a 2-week project since you'll push many commits. |
| uv (optional) | Fast Python package manager / venv tool | Not required, but increasingly the 2025/2026 default for new Python projects — drop-in faster replacement for `pip install -r requirements.txt` / venv creation, with a well-supported `astral-sh/setup-uv` GitHub Action. Adopt only if you're already comfortable with it; don't spend timeline budget learning it under a 2-week deadline. Plain `pip` + `venv` is equally fine here. |
## Installation
# Create and activate venv (Python 3.12 required)
# Core
# Supporting
# Dev dependencies
## Alternatives Considered
| Recommended | Alternative | When to Use Alternative |
|-------------|-------------|-------------------------|
| pandas 3.0.3 | pandas 2.3.x (last widely-battle-tested 2.x line) | If you hit unexpected Copy-on-Write or `datetime64[us]` friction mid-timeline and need to de-risk quickly, downgrade to `pandas==2.3.3` (Python ≥3.9 compatible, no CoW-mandatory behavior, no removed `SettingWithCopyWarning`). This trades "using the current major version" for stability under time pressure — a legitimate call with 2 weeks on the clock. Note: you'd also need to re-check NumPy pin compatibility (drop to NumPy <2.5 series) if you take this path. |
| scikit-learn `TimeSeriesSplit` | `sktime` / `mlforecast` (`SlidingWindowSplitter`, `ExpandingWindowSplitter`) | Only if you outgrow simple expanding-window CV — e.g., need multiple seasonal periods per fold, hierarchical reconciliation, or built-in forecasting-specific metrics. Adds a second framework's API surface for a 2-week single-model project; not worth it here. |
| plotly for dashboard charts | matplotlib for dashboard charts | Only if you specifically want static, print-quality figures inside Streamlit too (e.g., for a PDF export feature) — otherwise plotly's interactivity is strictly better UX for a filterable store/item dashboard. |
| XGBoost | LightGBM | LightGBM is a reasonable substitute (often faster on large tabular data, similar accuracy) but XGBoost has more universal name recognition with non-ML-specialist interviewers/recruiters — matters for a resume-facing project where the reader may only recognize "XGBoost." |
| kagglehub | raw `kaggle` CLI only | Use `kaggle` CLI/API directly (skip kagglehub) if you want a single, well-documented auth path for both local dev and CI without learning two tools — reasonable simplification if kagglehub's competition-download quirks cause friction. |
## What NOT to Use
| Avoid | Why | Use Instead |
|-------|-----|-------------|
| `pandas==3.0.4` (or any unpinned `pandas>=3.0`) | Yanked from PyPI June 28, 2026 for reported segfaults in datetime-related functionality; an unpinned range can still resolve to it in some resolvers/mirrors before the yank fully propagates | Pin exact `pandas==3.0.3` |
| `pickle`/generic `joblib.dump` for the final XGBoost model artifact | Breaks silently across XGBoost minor/major version bumps (a classic "worked on my machine, broke in Streamlit Cloud's fresh install" bug) — especially risky here since Streamlit Cloud will do a clean pip install of a possibly newer XGBoost patch than what trained the model | `Booster.save_model("model.json")` / `XGBRegressor.save_model()`, XGBoost's native, version-portable format |
| Docker for local/CI parity | Explicitly out of scope per project constraints (2-week timeline); also unnecessary since Streamlit Community Cloud does its own environment build from `requirements.txt`/`pyproject.toml`, not a Dockerfile | Plain `requirements.txt`/`pyproject.toml` pins, matched Python version across local/CI/Cloud |
| LSTM/Transformer time-series models | Explicitly out of scope; also drags in TensorFlow/PyTorch as heavy dependencies that inflate Streamlit Cloud's install footprint and slow cold starts against the 1 GB memory ceiling | Seasonal-naive baseline + XGBoost, as scoped |
| Loading the full raw dataset + training a fresh model inside the Streamlit app on every viewer session | Streamlit Community Cloud apps are guaranteed roughly 1 GB RAM; retraining or reloading large frames per session risks the well-documented "This app has gone over its resource limits" shutdown, especially under concurrent viewers (e.g., a recruiter opening the link while you're also live-demoing it) | Train and serialize the model offline (in the pipeline CLI / CI artifact), commit or fetch the small serialized model + a pre-aggregated/pre-filtered parquet of predictions, and use `st.cache_data`/`st.cache_resource` with sensible TTLs so the dashboard only loads once per session, not once per interaction |
| `flake8` + `black` + `isort` as three separate tools | Redundant with ruff, which implements equivalent rule sets in one Rust binary — three tools means three configs to keep in sync in pre-commit and CI, wasted setup time against a 2-week deadline | `ruff` alone (`ruff check` + `ruff format`) |
## Stack Patterns by Variant
- Downgrade to `pandas==2.3.3` and NumPy `<2.5` (last NumPy line supporting older pandas/Python 3.11)
- Because de-risking a bleeding-edge major version swap is cheaper than debugging it under deadline pressure; the "engineer" signal comes from tests/CI/reproducibility, not from which pandas major version you used
- Use `sklearn.model_selection.RandomizedSearchCV` with `cv=TimeSeriesSplit(n_splits=5)` for the "light tuning" mentioned in project constraints, rather than a manual grid or full Optuna study
- Because it's a few lines, respects temporal order, and avoids the setup/study-management overhead of Optuna for a single-model project
- Pre-aggregate to the store/item granularity the dashboard actually filters on, save as Parquet (not CSV — smaller, faster to load, dtype-preserving), and load that instead of raw daily transaction-level data inside the deployed app
- Because the raw dataset only needs to exist during the offline pipeline run (local/CI), not inside the memory-constrained deployed dashboard process
## Version Compatibility
| Package A | Compatible With | Notes |
|-----------|-----------------|-------|
| Python 3.12 | pandas 3.0.3 (needs ≥3.11) ✓, NumPy 2.5.x (needs ≥3.12) ✓, XGBoost 3.3.0 (needs ≥3.12) ✓, scikit-learn 1.9.0 (needs ≥3.10) ✓, Streamlit 1.59.x (supports 3.10–3.14) ✓ | 3.12 is the exact intersection of every library's minimum/supported range as of July 2026 — this is why it's the pin, not just "a recent version." |
| pandas 3.0.3 | Streamlit ≥1.56.0 | Streamlit added Pandas 3.x support starting 1.56.0; anything older will error or silently mis-render dataframes in the dashboard. |
| ruff 0.15.21 | pre-commit 4.6.0 via `astral-sh/ruff-pre-commit` rev `v0.15.21` | Keep the pre-commit hook rev and the `pip install ruff` version identical, or local pre-commit runs and CI ruff runs can disagree on rule sets between ruff releases. |
| pytest ≥9.0 | Test code using yield-style fixtures or nose-style `setup_method`/`teardown_method` | These were removed in pytest 9.0 (Nov 2025) — write fixtures with `@pytest.fixture` decorators only; don't reuse older tutorials/snippets uncritically. |
## Sources
- https://pypi.org/project/xgboost/ — version 3.3.0, June 17 2026, Python ≥3.12 requirement (HIGH confidence, verified via PyPI project page)
- https://xgboost.readthedocs.io/en/latest/changes/v3.0.0.html and GitHub issue dmlc/xgboost#10371 — Python version requirement history (3.0.0 raised floor to ≥3.10; 3.3.0 further raised to ≥3.12) (MEDIUM-HIGH, cross-checked two sources)
- https://pypi.org/project/pandas/#history — pandas 3.0.0–3.0.3 release dates, 3.0.4 yanked June 28 2026 (HIGH, PyPI release history)
- https://pandas.pydata.org/docs/whatsnew/v3.0.0.html — Copy-on-Write, string dtype, datetime resolution, offset breaking changes (HIGH, official release notes)
- https://github.com/streamlit/streamlit/issues/13211 and Streamlit 1.56.0 release notes — Pandas 3.x support added in Streamlit 1.56.0 (MEDIUM-HIGH, GitHub issue + release notes cross-checked)
- https://docs.streamlit.io/deploy/streamlit-community-cloud/status — Python version policy ("only supports released versions still receiving security updates," defaults to newest supported version); no explicit numeric resource limits published on this page (MEDIUM — official docs but numeric limits not disclosed here)
- https://docs.streamlit.io/knowledge-base/deploy/resource-limits and https://discuss.streamlit.io/t/faq-this-app-has-gone-over-its-resource-limits/62973 — behavior/causes of resource-limit shutdowns; ~1 GB RAM figure corroborated by multiple community forum threads but not a current official numeric spec page (LOW-MEDIUM confidence on the exact "1 GB" number — treat as directionally correct, validate empirically once deployed)
- https://pypi.org/project/scikit-learn/ — 1.9.0, Python ≥3.10 (HIGH)
- https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html and multiple XGBoost time-series walk-forward guides (xgboosting.com, machinelearningmastery.com) — TimeSeriesSplit as standard walk-forward CV approach for XGBoost (MEDIUM-HIGH, multiple sources agree)
- https://github.com/astral-sh/ruff-pre-commit and https://pypi.org/project/ruff/ — ruff 0.15.21 (MEDIUM, WebSearch-derived, not cross-verified against a second independent source but internally consistent)
- https://pypi.org/project/pre-commit/ — pre-commit 4.6.0, Python ≥3.10 (MEDIUM)
- https://docs.pytest.org/en/stable/announce/release-9.0.0.html and pytest PyPI history — pytest 9.0 (Nov 2025) removed 8.x deprecations; latest patch 9.1.1 (MEDIUM-HIGH, official release notes + PyPI)
- https://github.com/actions/checkout releases and https://github.com/actions/setup-python — checkout v7.0.0 (June 2026, very recent) vs. v6 as the more broadly documented current major (MEDIUM — recommend v6 for stability, note v7 exists)
- https://github.com/Kaggle/kagglehub and Kaggle product announcement on competition_download — kagglehub ≥0.3.1 competition dataset support, still requires manual rule acceptance on kaggle.com (MEDIUM-HIGH, official GitHub repo + product announcement)
- https://pypi.org/project/kaggle/ — kaggle CLI/API 2.2.3 (MEDIUM)
- https://pypi.org/project/plotly/ — plotly 6.9.0, July 9 2026 (MEDIUM)
- General ecosystem consensus (multiple WebSearch results: dev.to, KDnuggets, Medium comparisons) — Plotly preferred over Matplotlib for interactive Streamlit dashboards specifically due to re-render performance on widget interaction (MEDIUM, multiple independent sources agree, no single authoritative benchmark found)
<!-- GSD:stack-end -->

<!-- GSD:conventions-start source:CONVENTIONS.md -->
## Conventions

Conventions not yet established. Will populate as patterns emerge during development.
<!-- GSD:conventions-end -->

<!-- GSD:architecture-start source:ARCHITECTURE.md -->
## Architecture

Architecture not yet mapped. Follow existing patterns found in the codebase.
<!-- GSD:architecture-end -->

<!-- GSD:skills-start source:skills/ -->
## Project Skills

No project skills found. Add skills to any of: `.claude/skills/`, `.agents/skills/`, `.cursor/skills/`, `.github/skills/`, or `.codex/skills/` with a `SKILL.md` index file.
<!-- GSD:skills-end -->

<!-- GSD:workflow-start source:GSD defaults -->
## GSD Workflow Enforcement

Before using Edit, Write, or other file-changing tools, start work through a GSD command so planning artifacts and execution context stay in sync.

Use these entry points:
- `/gsd-quick` for small fixes, doc updates, and ad-hoc tasks
- `/gsd-debug` for investigation and bug fixing
- `/gsd-execute-phase` for planned phase work

Do not make direct repo edits outside a GSD workflow unless the user explicitly asks to bypass it.
<!-- GSD:workflow-end -->



<!-- GSD:profile-start -->
## Developer Profile

> Profile not yet configured. Run `/gsd-profile-user` to generate your developer profile.
> This section is managed by `generate-claude-profile` -- do not edit manually.
<!-- GSD:profile-end -->
