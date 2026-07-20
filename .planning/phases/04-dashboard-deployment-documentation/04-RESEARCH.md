# Phase 4: Dashboard, Deployment & Documentation - Research

**Researched:** 2026-07-19
**Domain:** Streamlit dashboard (read-only, precomputed-artifact-only), Streamlit Community Cloud deployment, recruiter-facing README
**Confidence:** HIGH (all package versions and Streamlit API signatures verified directly against the installed 1.59.2/6.9.0 packages and official docs; deployment-file-priority and dependency-graph findings verified live against this repo's actual files)

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**Cloud deployment & dependency strategy**
- **D-01:** The deployed app installs from a **slim `requirements.txt`** containing only what the dashboard needs: `streamlit`, `plotly`, `pandas==3.0.3`, `pyarrow`. The cloud environment never installs xgboost, matplotlib, kaggle, or dev tooling — faster cold starts, lighter footprint against the ~1GB Community Cloud ceiling, and no model/library version coupling since the app only reads parquet/JSON/PNG artifacts. The full pipeline stack stays in `pyproject.toml` for local dev; the two manifests serve different consumers and both are maintained.
- **D-02:** Streamlit Community Cloud **deploys from `main`**. What a recruiter sees on GitHub is exactly what's live; every push auto-redeploys; CI (ruff + pytest) already gates main. No separate deploy branch.

**Deployed-vs-local verification (DEPL-02)**
- **D-03:** Verification is an **in-app data fingerprint**: the dashboard renders a small sidebar-footer caption showing row count, holdout date range, and a short hash of `predictions.parquet` (plus the deployed git SHA when available). Verifying DEPL-02 = run the app locally, open the deployed URL, confirm the fingerprints match. Self-evident to anyone auditing the demo and re-verifiable after every redeploy with zero extra tooling.

**Manual deploy handling**
- **D-04:** The browser-side deploy is handled as a **human-verify checkpoint with an exact click-by-click checklist**: plans build everything deploy-ready first (app, `requirements.txt`, `.streamlit/config.toml`), then pause with instructions covering: connect the GitHub repo on share.streamlit.io, set **Python 3.12** in Advanced Settings, record the public app URL. Execution resumes after the user confirms the URL is live; the URL then flows into the README's demo link. (Mirrors the Phase 1 Kaggle rules-acceptance checkpoint pattern.) The dashboard screenshot and screen recording (D-07, DOCS-03) are captured at this same checkpoint while the user has the live app open.

**README structure (DOCS-01)**
- **D-05:** **Recruiter-first rewrite** of the README, top-to-bottom: problem statement → locked headline sentence (34.7% next-day WAPE improvement over seasonal-naive, 3-month holdout) → live demo link + hero visual → results table → reproduce steps (`forecast run`) → methodology → setup detail demoted lower. The 30-second skim tells the whole story. Existing Setup/Kaggle-auth content is preserved verbatim where possible, just moved down.
- **D-06:** Methodology section (DOCS-02) is **concise + link out**: exact train/validation/holdout calendar cutoffs quoted verbatim (Phase 1 D-03 dates), per-(store, item) grouped features with shift-before-rolling, `TimeSeriesSplit` walk-forward CV, and one line noting leakage is proven by unit tests — then links to `reports/evaluation.md` and the test files for depth. No inline deep-dive.
- **D-07:** README hero visual is a **static dashboard screenshot** (one PNG committed to the repo, e.g. under `reports/` or `docs/`, showing metric cards + the actual-vs-predicted chart) embedded near the top, with the DOCS-03 screen recording link beside it. No animated GIF in the README.
- **D-08:** Results appear as a **compact metrics table** — WAPE/RMSE/MAE for XGBoost and both naive baselines (lag-7 headline, lag-364 secondary), values sourced from `metrics.json` (never recomputed) — followed by a link to `reports/evaluation.md` for plots and full analysis.

### Claude's Discretion
- **App packaging & run command (DEPL-01):** where the Streamlit entry file lives (repo-root `app.py` is the Streamlit Cloud default and simplest), whether it imports the `forecasting` package or stands alone reading artifacts (note: the slim cloud env per D-01 does NOT install the package — the app must not import xgboost-dependent modules), and the exact documented one-command local run (`streamlit run app.py` and/or a CLI subcommand). Keep it consistent with D-01.
- **Screen recording delivery (DOCS-03):** format and hosting (hosted video link vs small repo-committed file), length, and what it shows. Recording itself is a manual user step at the D-04 checkpoint; plans provide a short shot-list script.
- **Dashboard details within the UI-SPEC:** default store/item selection, Plotly trace styling beyond the locked colors, `.streamlit/config.toml` theme keys, fingerprint hash implementation.
- **README polish:** badge set (CI badge exists; adding a live-demo badge is fine), section headings, screenshot placement details.

### Deferred Ideas (OUT OF SCOPE)
None new — discussion stayed within phase scope. (Standing deferrals: Phase 2's recursive 90-day forecast demo, revisit only if post-Phase-4 slack exists; v2 items DASH-07 downloadable CSV, EVAL-05 MASE, EVAL-06 prediction intervals per REQUIREMENTS.md.)
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| DASH-01 | User can filter by store and item | `st.sidebar.selectbox` pattern verified against installed Streamlit 1.59.2 signatures; predictions.parquet has 10 stores × 50 items, confirmed via direct read |
| DASH-02 | User sees actual vs. predicted demand chart for the selected series | Plotly `go.Scatter` (2-trace: `actual` neutral ink, `pred_xgboost` steelblue) fed by `st.cache_data`-loaded, filtered slice of `predictions.parquet` |
| DASH-03 | User sees headline metric cards (RMSE/MAE/WAPE + % improvement) | `st.metric`/`st.columns` signatures verified; all values sourced verbatim from `reports/metrics.json` (schema confirmed below), never recomputed |
| DASH-04 | User can view error-by-segment breakdown | `st.image` verified signature; embeds committed `reports/figures/error_by_segment.png` (15KB), no live rendering |
| DASH-05 | User can view feature importance in-app | `st.image` embeds committed `reports/figures/feature_importance.png` (31KB) |
| DASH-06 | Dashboard loads only precomputed artifacts via `st.cache_data` | Confirmed pattern: `@st.cache_data` around `pd.read_parquet`/`json.load` calls; no model, no training code, no `forecasting` package import in the deployed slim env |
| DEPL-01 | Dashboard runs locally with one command | `streamlit run app.py` from repo root (Streamlit Cloud's default entrypoint convention); documented as the one command |
| DEPL-02 | Deployed to Streamlit Community Cloud, deployed predictions verified against local | Fingerprint pattern (row count + holdout range from `metrics.json`, sha256 hash of `predictions.parquet`, best-effort git SHA) — deployment file-priority and Python-version-selection mechanics verified against official docs |
| DOCS-01 | README leads with problem, headline %, live demo link, reproduce steps | D-05 structure locked; existing README content inventoried below for reuse |
| DOCS-02 | README no-leakage methodology section | D-06 structure locked; exact split dates sourced from `config.yaml` (verified below) |
| DOCS-03 | Screen recording linked in README | Delivery mechanics (Claude's discretion) — recommendation below |
</phase_requirements>

## Summary

Phase 4 builds a **read-only** Streamlit dashboard over artifacts that Phase 3 already produced (`data/processed/predictions.parquet`, `reports/metrics.json`, `reports/figures/*.png`), deploys it to Streamlit Community Cloud, and rewrites the README for a 30-second recruiter skim. There is no new pipeline code — the entire phase is presentation and packaging. The two things that make this phase easy to get subtly wrong are (1) **dependency-manifest collision** and (2) **artifacts not actually being in git yet**, both confirmed as live issues in this repo right now, not hypothetical risks.

**Critical, repo-verified finding #1 — dependency manifest collision:** Streamlit Community Cloud searches for a dependency file in a fixed priority order (`uv.lock` → `Pipfile` → `environment.yml` → `requirements.txt` → `pyproject.toml`) and uses **only the first one found**, checking the entrypoint's directory first, then the repo root [CITED: docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies]. This repo already has a root-level `requirements.txt` (currently listing the **full pipeline stack including `xgboost`, `kaggle`, `pandera`** — the opposite of the D-01 slim list) which will be picked up **ahead of** `pyproject.toml` on Streamlit Cloud. If Phase 4 doesn't overwrite this file with the slim D-01 list, the deploy will either fail (no `streamlit`/`plotly` in requirements) or bloat massively installing xgboost/kaggle for a dashboard that never imports them.

**Critical, repo-verified finding #2 — artifacts not yet committed:** `git status` shows `data/processed/predictions.parquet` and the entire `reports/` directory (`metrics.json`, `evaluation.md`, all 4 PNGs) as **untracked**, and the local branch is 7 commits ahead of `origin/master` (not yet pushed). Since D-02 deploys from `main` on GitHub, the dashboard will have nothing to read on Streamlit Cloud until these files are committed and pushed. This must be an explicit early task in Phase 4, not an assumption inherited from Phase 3's "already committed" framing in CONTEXT.md.

**Critical, repo-verified finding #3 — stale artifact trap:** `data/processed/holdout_predictions.parquet` (old Phase 2 filename, still tracked in git) coexists with the new `data/processed/predictions.parquet` (Phase 3's D-04 wide-contract file, currently untracked). The two have **different column names** (`xgboost_pred` vs `pred_xgboost`, `baseline_lag7_pred` vs `pred_baseline_lag7`). The dashboard must read `predictions.parquet` exclusively — pointing at the old file is an easy, silent mistake since it's the only one of the two currently visible in `git status` as "already there."

**Primary recommendation:** Build `app.py` at repo root as a fully standalone script with **zero imports from the `forecasting` package** — not even `forecasting.config` — using hardcoded module-level `Path` constants for the four artifacts it needs (`predictions.parquet`, `metrics.json`, two PNGs). This keeps the slim `requirements.txt` genuinely minimal (no `pyyaml` needed either) and makes local vs. deployed behavior identical by construction, since the package is never on the import path in either environment for `app.py`.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Store/item filtering (DASH-01) | Frontend Server (Streamlit script) | Browser (widget rendering) | Streamlit re-executes the whole script server-side on every widget interaction; filter state lives in `st.sidebar.selectbox` return values, not client-side JS |
| Actual-vs-predicted chart (DASH-02) | Frontend Server (data slicing/prep) | Browser (Plotly.js rendering) | Pandas filtering happens server-side in the Streamlit process; Plotly renders the interactive chart client-side in the browser via embedded JS |
| Headline metric cards (DASH-03) | Frontend Server | — | Pure read of `metrics.json`, formatted and handed to `st.metric`; no client-side computation |
| Error-by-segment / feature-importance images (DASH-04/05) | Frontend Server | — | Static PNG bytes served as-is via `st.image`; zero processing, zero interactivity |
| No live inference/retraining (DASH-06) | N/A (architectural constraint) | — | Explicitly forbidden tier: no model-serving tier exists in this phase at all |
| Local run / packaging (DEPL-01) | Frontend Server | — | `streamlit run app.py` starts a local Tornado server; no separate build step |
| Cloud deployment + fingerprint verification (DEPL-02) | Frontend Server (Streamlit Cloud host) | Database/Storage (git-committed artifacts as the data source) | Streamlit Cloud clones the repo and runs the same server-side script; "storage" here is just the committed parquet/JSON/PNG files, not a live database |
| README (DOCS-01/02/03) | Documentation (non-runtime) | — | Static Markdown on GitHub; not part of the running app's tiers |

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| streamlit | **1.59.2** [VERIFIED: PyPI registry, `pip index versions` — latest as of this research] | Dashboard framework, deployment target | Already the locked stack choice (CLAUDE.md, `.planning/research/STACK.md`); confirmed importable and functional against the project's pinned `pandas==3.0.3` in this exact environment |
| plotly | **6.9.0** [VERIFIED: PyPI registry] | Interactive actual-vs-predicted chart (DASH-02) | Locked stack choice; only chart in the app that needs interactivity (hover/zoom on filter change) |
| pandas | **3.0.3** (already pinned project-wide) | Reading/filtering `predictions.parquet` in the app | Must match the pin used to write the parquet file — already the project-wide pin, no new decision needed |
| pyarrow | **currently `>=13.0.0`, resolves to 24.0.0 with streamlit installed** [VERIFIED: direct install test in this repo] | Parquet read engine for `pd.read_parquet` | Streamlit's own dependency graph constrains `pyarrow<25,>=7.0`; installing streamlit into this repo's existing venv (which had pyarrow 25.0.0 from elsewhere) downgraded it to 24.0.0 with **zero test failures** (51/51 pytest still pass) |

**Version verification performed:** `pip index versions streamlit` and `pip index versions plotly` run directly against PyPI (2026-07-19) confirm 1.59.2 and 6.9.0 are current and match `.planning/research/STACK.md`'s existing recommendation — no drift since that research was written 4 days ago.

**Installation (slim, deployed):**
```bash
# requirements.txt (repo root) — D-01, replaces the current full-pipeline file
streamlit>=1.56.0
plotly>=6.9.0
pandas==3.0.3
pyarrow>=13.0.0,<25
```

**Installation (local dev, added to `pyproject.toml`):**
```bash
pip install "streamlit>=1.56.0" "plotly>=6.9.0"
```
Add both to `pyproject.toml`'s main `dependencies` list (not `[dev]` extras) — the dashboard is a first-class part of the shipped product, not a dev-only tool, and CI doesn't need to run it, but a fresh `pip install -e ".[dev]"` clone should still be able to `streamlit run app.py` immediately without a second install step.

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| hashlib (stdlib) | n/a | `predictions.parquet` fingerprint hash for DEPL-02 | `hashlib.sha256(path.read_bytes()).hexdigest()[:10]` — no third-party hashing library needed; verified working in this repo (`63a89d2cbb` on the current file, 423,756 bytes) |
| subprocess (stdlib) | n/a | Best-effort deployed git SHA for the D-03 fingerprint | `subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, timeout=2)` wrapped in try/except — see Open Questions on Streamlit Cloud git availability |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Hardcoded `Path` constants in `app.py` | Reusing `forecasting.config.load_config()` for paths | `load_config()` itself has zero xgboost dependency (verified: only `dataclasses`/`datetime`/`pathlib`/`yaml`), but the **package itself is not installed at all** in the D-01 slim env (no `pip install -e .` step) — importing `forecasting.config` would raise `ModuleNotFoundError` on Streamlit Cloud even though the module's own code is harmless. Hardcoded constants avoid this entirely and avoid adding `pyyaml` as a 5th slim dependency. |
| `st.image` for error-by-segment/feature-importance | Re-deriving interactive Plotly versions of these plots in `app.py` | UI-SPEC already locks this decision (Pattern 3): these views don't change with the store/item filter, so static PNG embed is correct — re-deriving would require loading `features.parquet` (19.5MB, gitignored, never shipped to the deployed app) or re-running matplotlib logic, both violating DASH-06 |
| Streamlit's built-in secrets/env for git SHA | A build-time file written by CI listing the SHA | Not pursued in this research (CONTEXT.md's Claude's Discretion leaves fingerprint implementation open) — subprocess `git rev-parse` is simpler and needs no CI changes, but carries availability risk (see Open Questions) |

## Package Legitimacy Audit

| Package | Registry | Age | Downloads | Source Repo | slopcheck | Disposition |
|---------|----------|-----|-----------|-------------|-----------|-------------|
| streamlit | PyPI | ~8 yrs (est., first release 2019) | Very high (millions/mo) | github.com/streamlit/streamlit | [OK] | Approved |
| plotly | PyPI | ~10 yrs (est., first release 2013) | Very high (millions/mo) | github.com/plotly/plotly.py | [OK] | Approved |

Both packages already exist as dependencies of the project (recommended in `.planning/research/STACK.md`, listed in `CLAUDE.md`'s Technology Stack table) and were installed and imported successfully in this environment via `slopcheck install streamlit plotly --ecosystem pypi`, which reported `[OK]` for both and completed the install with no flagged transitive dependencies. No new/unfamiliar packages are introduced by this phase — `pandas` and `pyarrow` are already project dependencies.

**Packages removed due to slopcheck [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│  Browser (recruiter's machine)                                   │
│  ┌──────────────┐   ┌───────────────────┐   ┌──────────────┐    │
│  │ Sidebar:      │   │ Plotly chart       │   │ Static <img>  │    │
│  │ store/item    │──▶│ (actual vs pred)   │   │ (segment/FI)  │    │
│  │ selectboxes   │   │ [Browser-rendered] │   │               │    │
│  └──────┬────────┘   └────────▲───────────┘   └──────▲────────┘    │
└─────────┼──────────────────────┼──────────────────────┼───────────┘
          │ widget change → script rerun (Streamlit protocol)
          ▼                      │                       │
┌─────────────────────────────────────────────────────────────────┐
│  Frontend Server tier — app.py (Streamlit process)                │
│                                                                     │
│  ┌───────────────────┐  ┌─────────────────┐  ┌─────────────────┐  │
│  │ @st.cache_data     │  │ @st.cache_data   │  │ st.image() reads │  │
│  │ load_predictions() │  │ load_metrics()   │  │ PNG bytes as-is  │  │
│  │ pd.read_parquet    │  │ json.load         │  │ (no processing)  │  │
│  └─────────┬──────────┘  └────────┬─────────┘  └─────────▲───────┘  │
│            │ filter by (store,item)│ headline_improvement_pct        │
│            ▼                       ▼                       │        │
│  ┌───────────────────┐  ┌─────────────────┐                │        │
│  │ Filtered DataFrame │  │ st.metric() ×4   │                │        │
│  │ → go.Scatter ×2    │  │ (RMSE/MAE/WAPE/  │                │        │
│  │ (actual, pred_xgb) │  │  % improvement)   │                │        │
│  └───────────────────┘  └─────────────────┘                │        │
│                                                                     │
│  Fingerprint caption: sha256(predictions.parquet) + row count +    │
│  holdout range (from metrics.json) + best-effort git SHA           │
└──────────────────────────────┬──────────────────────────────────────┘
                                │ reads (never writes)
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│  Database/Storage tier — committed git artifacts, read-only        │
│  data/processed/predictions.parquet   reports/metrics.json         │
│  reports/figures/error_by_segment.png  reports/figures/             │
│  feature_importance.png                                             │
│  (NO features.parquet — gitignored, never ships to the app)        │
└─────────────────────────────────────────────────────────────────┘
```

No arrow ever points from the app back into a training/inference path — DASH-06 is structurally enforced by `app.py` never importing `xgboost`, `forecasting.models.*`, or reading `features.parquet`.

### Recommended Project Structure

```
retail-demand-forecasting/
├── app.py                      # NEW — Streamlit entrypoint, repo root (Streamlit Cloud default)
├── .streamlit/
│   └── config.toml             # NEW — theme (steelblue accent per UI-SPEC), no secrets here
├── requirements.txt            # REPLACED — slim D-01 list (currently full pipeline stack — must overwrite)
├── pyproject.toml              # EXTENDED — add streamlit/plotly to main deps
├── data/processed/
│   └── predictions.parquet     # MUST BE COMMITTED (currently untracked) — the only prediction file app.py reads
├── reports/
│   ├── metrics.json            # MUST BE COMMITTED (currently untracked)
│   ├── evaluation.md           # MUST BE COMMITTED (currently untracked)
│   ├── dashboard_screenshot.png # NEW — captured at D-04 checkpoint, embedded in README (D-07)
│   └── figures/
│       ├── error_by_segment.png    # MUST BE COMMITTED
│       └── feature_importance.png  # MUST BE COMMITTED
├── README.md                   # REWRITTEN per D-05..D-08
└── tests/
    └── test_app.py             # NEW (optional but recommended) — unit tests for app.py's pure helper functions
```

### Pattern 1: Standalone artifact-reading app (no package import)

**What:** `app.py` defines its own `Path` constants and never imports `forecasting.*`.
**When to use:** Always, in this phase — it's the only way to guarantee the deployed slim environment (which never installs the `forecasting` package) behaves identically to local dev.
**Example:**
```python
# app.py — module-level constants, verified pattern (no forecasting import)
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import pandas as pd
import streamlit as st

PREDICTIONS_PATH = Path("data/processed/predictions.parquet")
METRICS_PATH = Path("reports/metrics.json")
ERROR_BY_SEGMENT_PATH = Path("reports/figures/error_by_segment.png")
FEATURE_IMPORTANCE_PATH = Path("reports/figures/feature_importance.png")
```

### Pattern 2: `st.cache_data` for all artifact loading (DASH-06)

**What:** Every disk read is wrapped in `@st.cache_data` so repeated filter interactions never re-hit disk.
**When to use:** `predictions.parquet` load, `metrics.json` load. Do NOT cache `st.image()` calls themselves — Streamlit already handles static image serving efficiently; caching is for the *data loading* functions, not the display calls.
**Example:**
```python
# Source: Context7 unavailable this session; verified via installed streamlit==1.59.2 introspection
# + https://docs.streamlit.io/develop/api-reference/caching-and-state/st.cache_data
@st.cache_data
def load_predictions() -> pd.DataFrame:
    return pd.read_parquet(PREDICTIONS_PATH)


@st.cache_data
def load_metrics() -> dict:
    return json.loads(METRICS_PATH.read_text())
```
`st.cache_data` is correct here (not `st.cache_resource`) because both return values are data (a DataFrame and a dict), not a stateful resource/connection — this is the documented decision rule between the two decorators [CITED: docs.streamlit.io/develop/concepts/architecture/caching].

### Pattern 3: DEPL-02 fingerprint caption (D-03)

**What:** A small sidebar-footer caption showing row count, holdout date range (from `metrics.json`, not recomputed), a short hash of `predictions.parquet`, and best-effort git SHA.
**When to use:** Rendered once per session load, near the "View source on GitHub" link per UI-SPEC layout.
**Example:**
```python
# Verified: hashlib pattern tested directly against this repo's actual
# predictions.parquet (423,756 bytes -> sha256[:10] == "63a89d2cbb")
def compute_fingerprint(predictions_path: Path, metrics: dict) -> dict:
    file_bytes = predictions_path.read_bytes()
    df_hash = hashlib.sha256(file_bytes).hexdigest()[:10]
    row_count = len(pd.read_parquet(predictions_path))  # or reuse cached load_predictions()
    return {
        "row_count": row_count,
        "holdout_start": metrics["holdout"]["start"],
        "holdout_end": metrics["holdout"]["end"],
        "hash": df_hash,
        "git_sha": _best_effort_git_sha(),
    }


def _best_effort_git_sha() -> str | None:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True, text=True, timeout=2, check=True,
        )
        return result.stdout.strip()
    except Exception:
        return None
```
This function is deliberately a **pure function taking explicit arguments** (not reading globals/`st.*` internally), so it can be unit-tested without a running Streamlit app — matches the project's established pure-function + thin-I/O-wrapper convention (see `.planning/phases/03-.../03-PATTERNS.md`).

### Pattern 4: Plotly actual-vs-predicted chart

**What:** Two-trace `go.Scatter` chart for the filtered `(store, item)` series.
**When to use:** DASH-02, re-rendered on every sidebar filter change.
**Example:**
```python
import plotly.graph_objects as go

def build_chart(df: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df["date"], y=df["actual"], name="Actual",
        line=dict(color="#31333F"),  # Streamlit's default text ink, per UI-SPEC
    ))
    fig.add_trace(go.Scatter(
        x=df["date"], y=df["pred_xgboost"], name="Predicted",
        line=dict(color="#4682B4"),  # steelblue accent, per UI-SPEC
    ))
    return fig
```

### Anti-Patterns to Avoid
- **Importing `forecasting.*` anywhere in `app.py`:** Breaks on Streamlit Cloud (package not installed in the D-01 slim env) even if the specific imported module has no xgboost dependency itself — the package as a whole isn't on the deployed Python path.
- **Reading `data/processed/holdout_predictions.parquet` instead of `predictions.parquet`:** Wrong file, wrong column names (`xgboost_pred` vs `pred_xgboost`), silently produces a broken or empty chart depending on how the mismatch is handled.
- **Recomputing any metric shown on a card:** UI-SPEC and CONTEXT.md both lock every displayed number to come verbatim from `metrics.json`'s `headline_improvement_pct` and per-model fields — never recompute WAPE/RMSE/MAE inside `app.py`.
- **Loading `features.parquet` for anything:** It's gitignored (19.5MB) and never shipped to the deployed environment; any code path that touches it will work locally and fail (FileNotFoundError) on Streamlit Cloud.
- **Committing a `requirements.txt` that still lists xgboost/kaggle/pandera:** The file that exists in this repo right now does exactly this — it must be fully replaced, not appended to.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|--------------|-----|
| Data caching across Streamlit reruns | A manual `functools.lru_cache` or global-dict cache | `st.cache_data` | Streamlit's own reruns-the-whole-script-on-every-interaction model means naive module-level caching (e.g., a global variable set once) can behave unpredictably across sessions; `st.cache_data` is purpose-built, hashes function args + source, and is the documented standard [CITED: docs.streamlit.io/develop/concepts/architecture/caching] |
| Theming/CSS | Custom `st.markdown("<style>...")` injection for colors | `.streamlit/config.toml` `[theme]` keys (`primaryColor`, `backgroundColor`, `secondaryBackgroundColor`) | UI-SPEC explicitly locks this — official, supported theming API vs. fragile unsupported CSS hacks that can break across Streamlit versions |
| Markdown report templating | Jinja2 for the README/evaluation report | Plain f-string/`.format()` (already the established `render.py` pattern from Phase 3) | Project-wide convention already rejects Jinja2 at this scope; README rewrite should follow the same plain-templating discipline for any auto-filled numbers (headline %, metrics table) |
| Git SHA discovery | A custom CI step that writes a version file into the repo | `subprocess.run(["git", "rev-parse", ...])` with a try/except fallback to `None` | Simpler, no CI changes needed; the fingerprint caption already documents to the viewer that the SHA is best-effort ("when available" per D-03's own wording) |

**Key insight:** This phase's entire "don't hand-roll" risk surface is about **not rebuilding what Phase 3 already computed**. Every number, plot, and prediction the dashboard shows already exists as a file; the only new code is I/O, filtering, and layout.

## Common Pitfalls

### Pitfall 1: `requirements.txt` priority collision (repo-verified, HIGH severity)
**What goes wrong:** Streamlit Community Cloud finds and uses the repo-root `requirements.txt` before ever looking at `pyproject.toml`. This repo's current `requirements.txt` lists the full pipeline stack (`xgboost==3.3.0`, `kaggle==2.2.3`, `pandera[pandas]==0.32.1`, etc.) and is **missing** `streamlit` and `plotly` entirely.
**Why it happens:** The file was created during Phase 1/3 pipeline work for a different purpose (likely a leftover or CI-adjacent artifact) and was never revisited for the dashboard's needs.
**How to avoid:** Overwrite `requirements.txt` at repo root with exactly the D-01 slim list before the D-04 deploy checkpoint. Verify by re-reading the file's contents in the plan, not just writing it once.
**Warning signs:** Streamlit Cloud build logs show `xgboost` or `kaggle` being installed for a dashboard that doesn't import them; deploy either fails (missing streamlit) or takes much longer / uses more memory than expected.

### Pitfall 2: Artifacts never committed/pushed (repo-verified, HIGH severity)
**What goes wrong:** `data/processed/predictions.parquet` and all of `reports/` are untracked in git right now, and the local branch is 7 commits ahead of `origin/master`. A deploy from `main` on GitHub will see none of these files.
**Why it happens:** Phase 3's completion docs describe these as "committed" artifacts in the CONTEXT.md's canonical-references framing, but the actual git state doesn't match that assumption at research time.
**How to avoid:** Add an explicit early Phase 4 task: `git add data/processed/predictions.parquet reports/` (excluding nothing under `reports/` since none of it is currently tracked), commit, and push to `origin/master` before or as part of the D-04 deploy checkpoint. Re-verify with `git status` and `git ls-files` before pointing the user at share.streamlit.io.
**Warning signs:** Local `streamlit run app.py` works fine (reads from the working tree) but the deployed app shows the DASH-06 error state ("Dashboard data not found...") because the cloned repo on Streamlit Cloud has no `data/processed/predictions.parquet`.

### Pitfall 3: Stale `holdout_predictions.parquet` used by mistake (repo-verified, MEDIUM severity)
**What goes wrong:** The old, tracked `data/processed/holdout_predictions.parquet` (Phase 2 naming, `xgboost_pred`/`baseline_lag7_pred` columns) is easy to reach for if a plan or Claude searches the repo for "predictions" and finds the tracked file first (since the correct one is still untracked at research time).
**Why it happens:** Two files with very similar names and near-identical schemas coexist; only one is currently visible as "already in the repo" via a naive `git ls-files` check.
**How to avoid:** Hardcode the path explicitly as `data/processed/predictions.parquet` (not a glob or "find the predictions file" search) in `app.py`'s constants. Add a code comment noting the old filename is legacy and must not be used.
**Warning signs:** `KeyError: 'pred_xgboost'` or similar column-name mismatch at runtime if the wrong file is loaded.

### Pitfall 4: Streamlit Cloud cold-start / resource limits (CITED from `.planning/research/PITFALLS.md` Pitfall 6, still applicable)
**What goes wrong:** First load after inactivity can take 10-30s; loading anything beyond the small precomputed artifacts risks the ~1GB memory ceiling.
**Why it happens:** Free-tier apps sleep after inactivity; naive re-computation on every rerun accumulates memory.
**How to avoid:** This phase's design (precomputed-only, `st.cache_data` everywhere, no `features.parquet`) already avoids the memory risk by construction. For cold start, no code fix is possible — document it as expected behavior in the D-04 checkpoint instructions so the user isn't surprised when verifying the live URL.
**Warning signs:** "This app has gone over its resource limits" — should not occur given this phase's precomputed-only design, but re-verify manually per D-04's checkpoint instructions.

### Pitfall 5: `pyarrow` version drift when adding streamlit to `pyproject.toml`
**What goes wrong:** This repo's `pyproject.toml` currently pins `pyarrow>=13.0.0` with no upper bound. Installing `streamlit` (which requires `pyarrow<25,>=7.0`) into the same environment downgrades pyarrow if a newer version was previously resolved.
**Why it happens:** `pandera[pandas]==0.32.1` and other deps may resolve a newer pyarrow than streamlit tolerates.
**How to avoid:** Verified in this session — downgrading to pyarrow 24.0.0 caused **zero pytest failures** (51/51 still pass) and read the existing parquet files correctly. No code change needed, but consider tightening the pin to `pyarrow>=13.0.0,<25` in `pyproject.toml` to make the constraint explicit rather than implicit/discovered-at-install-time.
**Warning signs:** `pip install` dependency resolver conflicts if streamlit is added without any pyarrow upper bound awareness.

### Pitfall 6: MAPE-style card mislabeling
**What goes wrong:** `metrics.json` contains `mape_floor_guarded` per model but the project's headline metric policy (CLAUDE.md, `.planning/research/STACK.md`) is WAPE-primary, MAPE-secondary-only. The DASH-03 metric cards (per UI-SPEC) show RMSE/MAE/WAPE + % improvement — MAPE should not appear as a primary card.
**Why it happens:** Easy to reach for all four available numbers in `metrics.json` without checking which are locked as primary vs. supplementary.
**How to avoid:** UI-SPEC already specifies the card set explicitly (RMSE, MAE, WAPE, % improvement) — follow it exactly; MAPE stays in `reports/evaluation.md` only, per D-08's README table which also excludes it.

## Code Examples

### Reading and filtering predictions (verified against the actual file schema)
```python
# Verified: data/processed/predictions.parquet columns and dtypes
# store: int64, item: int64, date: datetime64[ns], actual: int64,
# pred_baseline_lag7: float64, pred_baseline_lag364: float64, pred_xgboost: float32
# 46,000 rows = 10 stores x 50 items x 92 holdout days (2017-10-01..2017-12-31)

@st.cache_data
def load_predictions() -> pd.DataFrame:
    return pd.read_parquet(PREDICTIONS_PATH)


def filter_series(df: pd.DataFrame, store: int, item: int) -> pd.DataFrame:
    return df[(df["store"] == store) & (df["item"] == item)].sort_values("date")
```

### Reading metrics.json (verified against actual file contents)
```python
# Verified: reports/metrics.json schema
# {
#   "holdout": {"start": "2017-10-01", "end": "2017-12-31"},
#   "mape_floor": 1.0,
#   "headline_improvement_pct": 34.66740139862796,
#   "models": {
#     "baseline_lag7":   {"rmse": ..., "mae": ..., "wape": ..., "mape_floor_guarded": ...},
#     "baseline_lag364": {"rmse": ..., "mae": ..., "wape": ..., "mape_floor_guarded": ...},
#     "xgboost":         {"rmse": ..., "mae": ..., "wape": ..., "mape_floor_guarded": ...}
#   }
# }

@st.cache_data
def load_metrics() -> dict:
    return json.loads(METRICS_PATH.read_text())


def render_metric_cards(metrics: dict) -> None:
    xgb = metrics["models"]["xgboost"]
    cols = st.columns(4, gap="small")
    cols[0].metric("RMSE", f"{xgb['rmse']:.2f} units/day")
    cols[1].metric("MAE", f"{xgb['mae']:.2f} units/day")
    cols[2].metric("WAPE", f"{xgb['wape'] * 100:.1f}%")
    cols[3].metric("% Improvement", f"{metrics['headline_improvement_pct']:.1f}%")
```
Note: `wape` in `metrics.json` is stored as a fraction (`0.1085` = 10.85%), confirmed by direct read of the current file — multiply by 100 for the UI-SPEC's "1 decimal, %" formatting rule.

### `.streamlit/config.toml` (verified keys against installed Streamlit's theming system)
```toml
# Source: https://docs.streamlit.io/develop/api-reference/configuration/config.toml
[theme]
primaryColor = "#4682B4"           # steelblue accent, per UI-SPEC
backgroundColor = "#FFFFFF"
secondaryBackgroundColor = "#F0F2F6"
textColor = "#31333F"
```

### `st.link_button` (verified signature from installed streamlit==1.59.2)
```python
# Verified via: inspect.signature(st.link_button) on installed 1.59.2
# (label, url, *, key=None, on_click='ignore', args=None, kwargs=None,
#  help=None, type='secondary', icon=None, icon_position='left',
#  disabled=False, use_container_width=None, width='content', shortcut=None)
st.link_button("View source on GitHub", "https://github.com/marshfalex/retail-demand-forecasting")
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|---------------|--------|
| Matplotlib-only static dashboards | Streamlit + Plotly for interactive, matplotlib retained for pipeline-generated static report figures | Established project-wide (CLAUDE.md) | Already the locked choice; no change needed this phase |
| `st.cache` (deprecated single decorator) | `st.cache_data` / `st.cache_resource` split | Streamlit 1.18+ (2023) | `st.cache` is fully removed in current Streamlit; only the newer decorators exist in 1.59.2 — verified no `st.cache` symbol needed |

**Deprecated/outdated:**
- `st.cache`: fully replaced by `st.cache_data`/`st.cache_resource` in all current Streamlit versions; not present as a usable API in 1.59.2.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|----------------|
| A1 | Streamlit Community Cloud's deployed container has a `git` binary and `.git` directory available to `subprocess.run(["git", "rev-parse", ...])`, since Streamlit Cloud deploys by cloning the GitHub repo | Pattern 3 / Code Examples | If wrong, the git-SHA portion of the fingerprint caption silently falls back to `None` (already handled by the try/except) — low risk, purely cosmetic degradation, not a functional break |
| A2 | The `age`/`downloads` figures for streamlit/plotly in the Package Legitimacy Audit table are estimates (not pulled from a live PyPI stats API this session) | Package Legitimacy Audit | Negligible — both packages are unambiguously legitimate, widely-known, already project dependencies; the estimate imprecision doesn't affect the OK/SUS/SLOP disposition |

**If this table is empty:** N/A — two low-risk assumptions logged above, both cosmetic/non-blocking if wrong.

## Open Questions (RESOLVED)

1. **[RESOLVED] Does Streamlit Community Cloud's runtime container expose a working `git` binary + `.git` history to the deployed app process?**
   - What we know: Streamlit itself depends on `gitpython` (confirmed via this session's `pip install streamlit` dependency tree), which suggests git tooling is present in Streamlit's own dev-mode file-watching, but this doesn't guarantee the deployed production container retains `.git` or a `git` CLI binary accessible to app-level `subprocess` calls.
   - What's unclear: No official Streamlit Cloud doc confirms or denies `git` CLI availability inside the deployed sandbox; WebSearch found no explicit environment variable exposing the commit SHA either.
   - Recommendation: Implement the git-SHA fetch as best-effort with a try/except returning `None` (already reflected in the Pattern 3 code example), and phrase the fingerprint caption's copy to read naturally with or without a SHA present (D-03's own wording already says "plus the deployed git SHA when available", anticipating this).

2. **[RESOLVED] Exact wording/placement for the `pyproject.toml` `pyarrow` upper bound.**
   - What we know: `pyarrow>=13.0.0,<25` is confirmed compatible (tested, 51/51 tests pass) with streamlit 1.59.2's constraint.
   - What's unclear: Whether a future pyarrow 25.x+ release (once streamlit itself raises its own upper bound) would need this pin revisited — not a Phase 4 blocker, just a maintenance note.
   - Recommendation: Add the upper bound now for explicitness; no further action needed this phase.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|-------------|-----------|---------|-----------|
| streamlit | app.py, local run (DEPL-01) | ✓ (installed this session) | 1.59.2 | — |
| plotly | app.py DASH-02 chart | ✓ (installed this session) | 6.9.0 | — |
| pandas | app.py data loading | ✓ (already project-wide) | 3.0.3 | — |
| pyarrow | parquet reading | ✓ (downgraded to compatible version this session) | 24.0.0 | — |
| git CLI | DEPL-02 fingerprint SHA (local) | ✓ (verified: `git rev-parse --short HEAD` → `7758aac`) | — | Fingerprint caption omits SHA if unavailable |
| Streamlit Community Cloud account/access | D-04 deploy checkpoint | Not verifiable from this environment — requires the user's browser session | — | This is the entire reason D-04 is a human-verify checkpoint, not automatable |

**Missing dependencies with no fallback:** None — all code-level dependencies are available and verified working.

**Missing dependencies with fallback:** git SHA on the deployed Cloud container (Open Question 1) — falls back to omitting the SHA from the fingerprint caption, which is already the designed behavior per D-03's "when available" wording.

## Security Domain

> `security_enforcement` is absent from `.planning/config.json` — treated as enabled per protocol default. Scope is narrow: this is a read-only, no-auth, no-user-input-persisted dashboard reading only pre-vetted, repo-committed static files.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|----------------|---------|--------------------|
| V2 Authentication | No | No login/auth surface exists or is planned; dashboard is intentionally public |
| V3 Session Management | No | Streamlit's own session-state mechanism is framework-managed; app introduces no custom session handling |
| V4 Access Control | No | No differentiated access levels; every visitor sees the same read-only view |
| V5 Input Validation | Yes (narrow) | The only "input" is `st.selectbox` choices constrained to the exact set of `(store, item)` values present in `predictions.parquet` — Streamlit selectboxes cannot submit arbitrary free-text, so injection-style validation concerns don't apply the way they would to a text field |
| V6 Cryptography | No | The sha256 fingerprint hash (D-03) is an integrity/identification aid, not a security control — no secrets, no cryptographic guarantees are claimed or needed |

### Known Threat Patterns for this stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|-----------------------|
| Path traversal via crafted filter values | Tampering | Not applicable — `st.selectbox` options are populated from `df["store"].unique()`/`df["item"].unique()`, a closed set from the loaded parquet, not user-typed strings; no file path is ever constructed from user input |
| Secrets leakage via `.streamlit/config.toml` or committed files | Information Disclosure | No secrets are needed by this app at all (no API keys, no DB credentials) — `.streamlit/config.toml` in this phase contains only theme colors, which is safe to commit; do not add a `secrets.toml` unless a future need arises |
| Denial of service via unbounded resource use | Denial of Service | Already addressed architecturally: `st.cache_data` prevents redundant recomputation per PITFALLS.md Pitfall 6; no user-triggerable expensive operation exists (no retraining, no arbitrary file reads) |

## Sources

### Primary (HIGH confidence)
- Direct introspection of installed `streamlit==1.59.2` via `inspect.signature()` — `st.link_button`, `st.set_page_config`, `st.metric`, `st.columns`, `st.container`, `st.image`, `st.tabs`
- Direct file reads of this repo: `data/processed/predictions.parquet` (schema/shape via `pandas.read_parquet`), `reports/metrics.json` (full contents), `config.yaml`, `pyproject.toml`, `requirements.txt`, `.gitignore`, `src/forecasting/**/*.py`, `.github/workflows/ci.yml`
- `git status`, `git log --oneline --all`, `git ls-files` run directly against this repo — confirmed untracked artifacts and stale `holdout_predictions.parquet`
- `pip index versions streamlit` / `pip index versions plotly` — direct PyPI queries, 2026-07-19
- `slopcheck install streamlit plotly --ecosystem pypi` — both `[OK]`, install succeeded, 51/51 existing pytest suite still passes afterward

### Secondary (MEDIUM confidence)
- [App dependencies for your Community Cloud app — Streamlit Docs](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies) — dependency-file search order and priority (WebFetch, official docs)
- [st.cache_data — Streamlit Docs](https://docs.streamlit.io/develop/api-reference/caching-and-state/st.cache_data) and [Caching overview](https://docs.streamlit.io/develop/concepts/architecture/caching) — cache_data vs cache_resource decision rule (WebSearch, cross-referenced with official docs domain)
- [Streamlit config.toml reference](https://docs.streamlit.io/develop/api-reference/configuration/config.toml) — theme key names (WebSearch, official docs domain)
- `.planning/research/STACK.md` and `.planning/research/PITFALLS.md` — prior-phase research, already HIGH/MEDIUM confidence per their own sourcing, reused here for Streamlit Cloud memory-limit and version-drift pitfalls

### Tertiary (LOW confidence)
- Streamlit Community Cloud git-SHA/commit-tracking behavior inside the deployed sandbox — no authoritative source found confirming or denying `git` CLI availability at runtime; flagged as Open Question 1, mitigated by a try/except fallback in the recommended implementation

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — versions verified live against PyPI and installed/imported in this exact environment, not just cited from training data
- Architecture: HIGH — the "no forecasting package import" constraint and the requirements.txt collision were both discovered by directly inspecting this repo's actual files and Streamlit Cloud's documented file-priority behavior, not assumed
- Pitfalls: HIGH for the three repo-verified pitfalls (dependency collision, uncommitted artifacts, stale file); MEDIUM for the Streamlit Cloud cold-start/memory pitfall (inherited from prior-phase research, itself LOW-MEDIUM per community-only corroboration)

**Research date:** 2026-07-19
**Valid until:** 2026-08-18 (30 days — Streamlit/Plotly are fast-moving but this phase pins version floors, not exact versions, so minor point releases won't invalidate the plan; the repo-state findings — untracked files, requirements.txt collision — are point-in-time and should be re-verified if execution is delayed)
