# Phase 1: Scaffold, Data Ingestion & Feature Engineering - Context

**Gathered:** 2026-07-15
**Status:** Ready for planning

<domain>
## Phase Boundary

Raw Kaggle Store Item Demand data becomes a reproducible, leakage-safe foundation: one documented fetch command, schema-validated typed interim parquet, calendar/lag/rolling features computed per (store, item) group with shift-before-rolling, a single chronological split function owning all cutoffs, leakage unit tests on synthetic fixtures, and ruff + pre-commit hygiene enforced from day one. Covers DATA-01, DATA-02, FEAT-01, FEAT-02, FEAT-03, REPO-04. Model training, evaluation, and the dashboard are later phases.

</domain>

<decisions>
## Implementation Decisions

### Split cutoff strategy
- **D-01:** Final holdout = last 3 months of data (Oct–Dec 2017), never touched until the final reported metric. Matches the Kaggle competition's 3-month forecast horizon.
- **D-02:** A fixed validation block (Jul–Sep 2017) sits between train and holdout, used for XGBoost early stopping / light tuning in Phase 2. Walk-forward CV (`TimeSeriesSplit`) operates only on data before the validation block.
- **D-03:** Cutoffs are explicit calendar dates (train ends 2017-06-30; validation 2017-07-01 to 2017-09-30; holdout 2017-10-01 to 2017-12-31) — deterministic, greppable, quotable verbatim in the README's no-leakage methodology section. Verify exact dataset date range on first load; adjust dates only if the data ends on a different date than 2017-12-31.
- **D-04:** Cutoff dates and all pipeline settings live in a single `config.yaml`, parsed into a typed dataclass by a small `config.py` loader. This resolves the mild conflict between ARCHITECTURE.md (config.py constants) and STACK.md (config.yaml) in favor of config.yaml + loader.

### Rolling windows & NaN policy
- **D-05:** Rolling windows: 7-day and 28-day, computed on the already-shifted (shift ≥ 1) series per (store, item) group.
- **D-06:** Rolling stats: mean + std per window (4 rolling features total). No min/max — keeps the feature-importance story legible.
- **D-07:** Rows with any NaN lag/rolling feature are dropped at the end of the feature stage — training effectively starts in 2014. Every training row is fully defined, leakage tests stay crisp, and it mirrors the seasonal-naive baseline's inability to forecast year one (~730K usable rows remain).
- **D-08:** Feature matrix stays strictly within FEAT-01's three families: calendar, lags (1/7/14/28/365), rolling (per D-05/D-06). No cross-series or global aggregate features (store means, item popularity, target encoding) — those are the subtlest leakage vector (PITFALLS.md #3) and out of budget for this phase.

### Claude's Discretion
- Data fetch implementation (DATA-01): kagglehub vs kaggle CLI as primary, credentials-missing error UX, skip-if-already-downloaded behavior. Follow STACK.md guidance (kagglehub preferred, kaggle CLI fallback; document the one-time competition-rules acceptance step).
- Calendar feature list: exact set of date-derived features (day-of-week, month, day-of-month, week-of-year, etc.). Whether to include US-holiday flags via the `holidays` package is Claude's call — lean toward skipping the extra dependency on this clean/synthetic dataset unless it's nearly free.
- Package scaffold details: module naming within `src/forecasting/`, pyproject.toml layout, exact ruff rule selection, pre-commit hook ordering (ruff-check before ruff-format per STACK.md).
- Synthetic fixture design for leakage tests (FEAT-03), as long as tests prove: no cross-series contamination between (store, item) groups, lag_k at day t equals the same group's value at t−k, NaN counts align with group starts, and rolling features never include the current/future day.

</decisions>

<specifics>
## Specific Ideas

- The split function is the *only* place cutoffs are defined — every later model stage imports it (FEAT-02, ARCHITECTURE.md Pattern 3).
- Explicit cutoff dates were chosen specifically so the README (DOCS-02, Phase 4) can quote the exact train/validation/holdout windows.

</specifics>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Architecture & structure
- `.planning/research/ARCHITECTURE.md` — Recommended repo layout (`src/forecasting/` installable package), stage-as-pure-function pattern, artifact layer design, gitignore policy (raw/interim ignored, processed tracked)
- `.planning/research/STACK.md` — Pinned versions (Python 3.12, pandas 3.0.3 exact, XGBoost 3.3.0, ruff 0.15.21, pytest ≥9), kagglehub/kaggle guidance, tooling configuration notes (also mirrored in CLAUDE.md)

### Leakage prevention (highest-risk work in this phase)
- `.planning/research/PITFALLS.md` — Pitfalls 1–3 (group-boundary lag leakage, temporal splits, global-stats leakage) define exactly what FEAT-03's tests must prove; Pitfall 7 (Kaggle credentials) constrains the ingest design

### Requirements & scope
- `.planning/ROADMAP.md` — Phase 1 goal and success criteria
- `.planning/REQUIREMENTS.md` — DATA-01, DATA-02, FEAT-01, FEAT-02, FEAT-03, REPO-04 definitions

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- None — greenfield repo. Only `.planning/` docs, `CLAUDE.md`, and git history exist; Phase 1 creates the entire scaffold.

### Established Patterns
- ARCHITECTURE.md prescribes the patterns to establish: pure-function stages with thin I/O wrappers, file-based stage handoff (parquet/JSON), `src/forecasting/` package importable by tests and (later) `app.py`.

### Integration Points
- The split function and `config.yaml` schema created here are consumed by Phase 2 (models), Phase 3 (evaluation/CLI), and Phase 4 (dashboard reads processed artifacts) — design them as the stable contract.

</code_context>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope. (STATE.md already tracks the Phase 2 blockers: CV fold/gap sizing and baseline-strength sanity check.)

</deferred>

---

*Phase: 01-scaffold-data-ingestion-feature-engineering*
*Context gathered: 2026-07-15*
