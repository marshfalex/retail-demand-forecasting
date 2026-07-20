# Phase 4: Dashboard, Deployment & Documentation - Context

**Gathered:** 2026-07-19
**Status:** Ready for planning

<domain>
## Phase Boundary

A recruiter or hiring manager can open a live, filterable Streamlit dashboard and a README, see actual-vs-predicted demand and the headline result, and understand how to reproduce it — with no live inference or retraining risk. Covers DASH-01..DASH-06 (store/item filters, actual-vs-predicted chart, headline metric cards, error-by-segment and feature-importance views, `st.cache_data`-only artifact loading), DEPL-01/DEPL-02 (one-command local run, Streamlit Community Cloud deployment with deployed-vs-local prediction verification), and DOCS-01..DOCS-03 (recruiter-first README with headline result + live demo link + reproduce steps, no-leakage methodology section, linked screen recording). This is the final phase; everything it displays already exists as committed Phase 3 artifacts.

</domain>

<decisions>
## Implementation Decisions

### Cloud deployment & dependency strategy
- **D-01:** The deployed app installs from a **slim `requirements.txt`** containing only what the dashboard needs: `streamlit`, `plotly`, `pandas==3.0.3`, `pyarrow`. The cloud environment never installs xgboost, matplotlib, kaggle, or dev tooling — faster cold starts, lighter footprint against the ~1GB Community Cloud ceiling, and no model/library version coupling since the app only reads parquet/JSON/PNG artifacts. The full pipeline stack stays in `pyproject.toml` for local dev; the two manifests serve different consumers and both are maintained.
- **D-02:** Streamlit Community Cloud **deploys from `main`**. What a recruiter sees on GitHub is exactly what's live; every push auto-redeploys; CI (ruff + pytest) already gates main. No separate deploy branch.

### Deployed-vs-local verification (DEPL-02)
- **D-03:** Verification is an **in-app data fingerprint**: the dashboard renders a small sidebar-footer caption showing row count, holdout date range, and a short hash of `predictions.parquet` (plus the deployed git SHA when available). Verifying DEPL-02 = run the app locally, open the deployed URL, confirm the fingerprints match. Self-evident to anyone auditing the demo and re-verifiable after every redeploy with zero extra tooling.

### Manual deploy handling
- **D-04:** The browser-side deploy is handled as a **human-verify checkpoint with an exact click-by-click checklist**: plans build everything deploy-ready first (app, `requirements.txt`, `.streamlit/config.toml`), then pause with instructions covering: connect the GitHub repo on share.streamlit.io, set **Python 3.12** in Advanced Settings, record the public app URL. Execution resumes after the user confirms the URL is live; the URL then flows into the README's demo link. (Mirrors the Phase 1 Kaggle rules-acceptance checkpoint pattern.) The dashboard screenshot and screen recording (D-07, DOCS-03) are captured at this same checkpoint while the user has the live app open.

### README structure (DOCS-01)
- **D-05:** **Recruiter-first rewrite** of the README, top-to-bottom: problem statement → locked headline sentence (34.7% next-day WAPE improvement over seasonal-naive, 3-month holdout) → live demo link + hero visual → results table → reproduce steps (`forecast run`) → methodology → setup detail demoted lower. The 30-second skim tells the whole story. Existing Setup/Kaggle-auth content is preserved verbatim where possible, just moved down.
- **D-06:** Methodology section (DOCS-02) is **concise + link out**: exact train/validation/holdout calendar cutoffs quoted verbatim (Phase 1 D-03 dates), per-(store, item) grouped features with shift-before-rolling, `TimeSeriesSplit` walk-forward CV, and one line noting leakage is proven by unit tests — then links to `reports/evaluation.md` and the test files for depth. No inline deep-dive.
- **D-07:** README hero visual is a **static dashboard screenshot** (one PNG committed to the repo, e.g. under `reports/` or `docs/`, showing metric cards + the actual-vs-predicted chart) embedded near the top, with the DOCS-03 screen recording link beside it. No animated GIF in the README.
- **D-08:** Results appear as a **compact metrics table** — WAPE/RMSE/MAE for XGBoost and both naive baselines (lag-7 headline, lag-364 secondary), values sourced from `metrics.json` (never recomputed) — followed by a link to `reports/evaluation.md` for plots and full analysis.

### Claude's Discretion
- **App packaging & run command (DEPL-01):** where the Streamlit entry file lives (repo-root `app.py` is the Streamlit Cloud default and simplest), whether it imports the `forecasting` package or stands alone reading artifacts (note: the slim cloud env per D-01 does NOT install the package — the app must not import xgboost-dependent modules), and the exact documented one-command local run (`streamlit run app.py` and/or a CLI subcommand). Keep it consistent with D-01.
- **Screen recording delivery (DOCS-03):** format and hosting (hosted video link vs small repo-committed file), length, and what it shows. Recording itself is a manual user step at the D-04 checkpoint; plans provide a short shot-list script.
- **Dashboard details within the UI-SPEC:** default store/item selection, Plotly trace styling beyond the locked colors, `.streamlit/config.toml` theme keys, fingerprint hash implementation.
- **README polish:** badge set (CI badge exists; adding a live-demo badge is fine), section headings, screenshot placement details.

</decisions>

<specifics>
## Specific Ideas

- The 30-second recruiter skim is the organizing principle: result → proof → live link → how to reproduce, before any setup detail.
- Headline sentence wording is locked from Phase 2 D-02 (verified value 34.7%): "XGBoost improves next-day demand forecast WAPE by 34.7% over a seasonal-naive baseline on a 3-month holdout." The "next-day" horizon word must survive into the README and dashboard.
- The `forecast run` CLI string is the stable reproduce contract from Phase 3 D-05/D-08 — quote it exactly.
- Metric values shown anywhere (README table, dashboard cards) come from `metrics.json` — never recomputed (extends UI-SPEC's `headline_improvement_pct` rule to the README).
- The in-app fingerprint doubles as demo credibility: an auditing viewer can see the data provenance without cloning anything.

</specifics>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Design contract (locked — do not re-decide)
- `.planning/phases/04-dashboard-deployment-documentation/04-UI-SPEC.md` — Approved UI design contract: page layout, component choices (Plotly chart for DASH-02, static PNG embeds for DASH-04/05), spacing/typography/color (steelblue `#4682B4` accent), all copy (empty/error states, CTAs), metric-card formatting rules

### Prior phase contracts (locked decisions this phase must respect)
- `.planning/phases/03-evaluation-report-testing-ci/03-CONTEXT.md` — Wide `predictions.parquet` contract (D-04: `store, item, date, actual, pred_baseline_lag7, pred_baseline_lag364, pred_xgboost`), committed report/artifacts (D-02), CLI shape and `forecast run` contract (D-05, D-08)
- `.planning/phases/02-baseline-xgboost-models-with-walk-forward-validation/02-CONTEXT.md` — Locked headline wording (D-02), dual baselines (D-04), WAPE-primary metric policy (D-06)
- `.planning/phases/01-scaffold-data-ingestion-feature-engineering/01-CONTEXT.md` — Exact split cutoff dates (D-03) the methodology section quotes verbatim; config.yaml single-source-of-truth pattern

### Artifacts the dashboard consumes (existing, committed)
- `data/processed/predictions.parquet` — 414 KB wide holdout predictions; the dashboard's only chart data source
- `reports/metrics.json` — All metric values incl. `headline_improvement_pct`; single source for cards and README table
- `reports/figures/error_by_segment.png`, `reports/figures/feature_importance.png` — embedded via `st.image` (DASH-04/05)
- `reports/evaluation.md` — The committed report the README links to

### Research (versions, pitfalls)
- `.planning/research/STACK.md` — Streamlit ≥1.56.0 floor (Pandas 3.x support), plotly ≥6.9.0, Python 3.12 pin for Streamlit Cloud Advanced Settings, `st.cache_data` guidance, Community Cloud ~1GB memory guidance
- `.planning/research/PITFALLS.md` — Streamlit Cloud resource-limit shutdown pitfall (motivates D-01 slim deps + precomputed-artifacts-only rule)

### Requirements & scope
- `.planning/ROADMAP.md` — Phase 4 goal and success criteria
- `.planning/REQUIREMENTS.md` — DASH-01..06, DEPL-01..02, DOCS-01..03 definitions; out-of-scope table (no live inference, no Docker)

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- All dashboard data already exists committed: `predictions.parquet` (414 KB), `metrics.json` (717 B), four report PNGs (15–32 KB each), `reports/evaluation.md` — Phase 4 writes no pipeline code, only the app, deploy config, and docs
- `src/forecasting/cli.py` — unified Typer app (`forecast` console script); a `dashboard` subcommand could wrap `streamlit run` if Claude chooses, but `streamlit run app.py` alone satisfies DEPL-01
- README.md — Setup section (Kaggle auth, install) is complete and accurate; reuse its content in the demoted setup section during the D-05 rewrite
- `.github/workflows/ci.yml` — existing ruff + pytest gate on main; the new `app.py`/`requirements.txt` must stay ruff-clean and not break CI

### Established Patterns
- All tunables in `config.yaml` via typed `Config` — but note the deployed app cannot import the full package under D-01's slim env; artifact paths in the app should be simple module-level constants or read via a light mechanism, not the xgboost-importing `Config` chain (Claude resolves exact approach)
- Artifacts are git-tracked under `data/processed/` and `reports/` (already true — no gitignore changes needed)
- pytest ≥9 on synthetic fixtures; any dashboard helper functions worth testing follow the same pattern

### Integration Points
- No `app.py`, no `.streamlit/`, no `requirements.txt` exist yet — Phase 4 creates all three
- streamlit/plotly are not in `pyproject.toml` — add to local dev deps (so the dashboard runs in the dev venv) AND to the slim `requirements.txt` (D-01); keep versions consistent between the two
- The Streamlit Cloud public URL produced at the D-04 checkpoint feeds the README demo link and the DEPL-02 verification
- `data/processed/features.parquet` (19.5 MB, gitignored) must never be a dashboard dependency — the app reads only committed artifacts

</code_context>

<deferred>
## Deferred Ideas

None new — discussion stayed within phase scope. (Standing deferrals: Phase 2's recursive 90-day forecast demo, revisit only if post-Phase-4 slack exists; v2 items DASH-07 downloadable CSV, EVAL-05 MASE, EVAL-06 prediction intervals per REQUIREMENTS.md.)

</deferred>

---

*Phase: 04-dashboard-deployment-documentation*
*Context gathered: 2026-07-19*
