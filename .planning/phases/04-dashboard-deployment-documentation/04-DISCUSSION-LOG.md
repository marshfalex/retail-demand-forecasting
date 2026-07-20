# Phase 4: Dashboard, Deployment & Documentation - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-07-19
**Phase:** 04-dashboard-deployment-documentation
**Areas discussed:** Cloud deploy & verification, README structure

---

## Cloud deploy & verification

### Q1 — Streamlit Cloud dependency strategy

| Option | Description | Selected |
|--------|-------------|----------|
| Slim requirements.txt (Recommended) | Only streamlit, plotly, pandas==3.0.3, pyarrow; cloud never installs xgboost/matplotlib/kaggle | ✓ |
| Full package install | Point cloud at pyproject.toml; env matches local exactly but heavier install | |
| You decide | Claude picks during planning | |

**User's choice:** Slim requirements.txt

### Q2 — Deploy source branch

| Option | Description | Selected |
|--------|-------------|----------|
| Deploy from main (Recommended) | Simplest; every push auto-redeploys; CI already gates main | ✓ |
| Dedicated deploy branch | Live demo isolated from in-progress work, but adds promotion step | |
| You decide | Claude picks during planning | |

**User's choice:** Deploy from main

### Q3 — DEPL-02 deployed-vs-local verification

| Option | Description | Selected |
|--------|-------------|----------|
| In-app data fingerprint (Recommended) | Sidebar footer caption: row count, date range, short hash of predictions.parquet, deployed git SHA | ✓ |
| Documented manual spot check | Compare 2–3 series by eye between local and deployed | |
| Verification script | Compare local hash vs deployed commit blob via GitHub API | |

**User's choice:** In-app data fingerprint

### Q4 — Handling the manual browser deploy

| Option | Description | Selected |
|--------|-------------|----------|
| Checkpoint + checklist (Recommended) | Build deploy-ready, pause at human-verify checkpoint with click-by-click checklist (incl. Python 3.12 setting), resume once URL live | ✓ |
| Docs-only, deploy later | Write DEPLOY.md and finish without waiting; DEPL-02/DOCS-01 unverified at phase end | |
| You decide | Claude picks the flow during planning | |

**User's choice:** Checkpoint + checklist

---

## README structure

### Q1 — Rewrite vs extend

| Option | Description | Selected |
|--------|-------------|----------|
| Recruiter-first rewrite (Recommended) | Problem → headline → demo link + visual → results table → reproduce → methodology → setup demoted | ✓ |
| Extend in place | Keep Setup-first order, add headline banner and fill stubs | |
| You decide | Claude picks structure during planning | |

**User's choice:** Recruiter-first rewrite

### Q2 — Methodology depth (DOCS-02)

| Option | Description | Selected |
|--------|-------------|----------|
| Concise + link out (Recommended) | Exact cutoffs, grouped shift-before-rolling features, walk-forward CV, leakage-tests line; link to report/tests for depth | ✓ |
| Full technical deep-dive | Each leakage vector and defense explained inline | |
| You decide | Claude calibrates during planning | |

**User's choice:** Concise + link out

### Q3 — README hero visual

| Option | Description | Selected |
|--------|-------------|----------|
| Static dashboard screenshot (Recommended) | One committed PNG near the top; recording link beside it | ✓ |
| Animated GIF | Shows interactivity but heavy/fuzzy and duplicates the recording | |
| No visual, links only | Lightest repo but first screen shows no product | |

**User's choice:** Static dashboard screenshot

### Q4 — Results presentation

| Option | Description | Selected |
|--------|-------------|----------|
| Compact metrics table + link (Recommended) | WAPE/RMSE/MAE for XGBoost + both baselines from metrics.json, link to evaluation.md | ✓ |
| Link to report only | Headline sentence + report link; comparison hidden a click away | |
| Embed report plots too | Table plus 1–2 evaluation PNGs inline | |

**User's choice:** Compact metrics table + link

---

## Claude's Discretion

- App packaging & run command (DEPL-01): entry-file location, package-vs-standalone imports under the slim cloud env, exact one-command invocation (area offered for discussion; user left it to Claude)
- Screen recording delivery (DOCS-03): format, hosting, length, shot list (area offered for discussion; user left it to Claude — recording itself is a manual user step at the deploy checkpoint)
- Dashboard details within the approved UI-SPEC: default filter selection, trace styling, `.streamlit/config.toml` keys, fingerprint implementation
- README polish: badges, headings, screenshot placement

## Deferred Ideas

None new this discussion. Standing: recursive 90-day forecast demo (Phase 2 deferral), v2 items (DASH-07, EVAL-05, EVAL-06).
