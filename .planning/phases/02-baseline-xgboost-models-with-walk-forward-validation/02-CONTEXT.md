# Phase 2: Baseline & XGBoost Models with Walk-Forward Validation - Context

**Gathered:** 2026-07-17
**Status:** Ready for planning

<domain>
## Phase Boundary

Train a seasonal-naive baseline and an XGBoost model, scored identically under leakage-safe temporal validation, producing the defensible "% improvement" headline number. Covers MODL-01 (baseline forecasts for every (store, item) series), MODL-02 (XGBoost with walk-forward `TimeSeriesSplit`, light tuning only), MODL-03 (both models evaluated on identical holdout rows/dates), and MODL-04 (native `save_model()` JSON serialization). The full metrics suite, plots, and report formatting are Phase 3; the dashboard is Phase 4.

</domain>

<decisions>
## Implementation Decisions

### Holdout evaluation protocol (forecast honesty)
- **D-01:** The official evaluation is a **one-day-ahead backtest**: holdout (Oct–Dec 2017) features are computed as-is by the Phase 1 feature builder, so lag-1/lag-7 use observed actuals. Both baseline and XGBoost are scored on the identical holdout rows (MODL-03) under this same protocol.
- **D-02:** The headline metric is framed **explicitly as next-day forecasting** — e.g., "XGBoost improves next-day demand forecast WAPE by X% over a seasonal-naive baseline on a 3-month holdout." Never claim a 90-day-ahead forecast. This wording feeds Phase 3's report and Phase 4's README.
- **D-03:** A true recursive 90-day multi-step forecast is **out of Phase 2** — captured as a deferred idea to revisit after Phase 4 only if the timeline has slack.

### Seasonal-naive baseline
- **D-04:** Two naive baselines are computed, both trivially derived from existing lag columns: **lag-7 (same weekday last week) is the official headline baseline**; lag-364 (same weekday last year) is reported alongside it in the comparison table. Both scored on identical holdout rows. Using the stronger weekly naive as the headline preempts the "why not the weekly naive?" reviewer question.
- **D-05:** **Early sanity gate:** both naive baselines are scored on the Jul–Sep 2017 validation block before the holdout is ever touched. XGBoost is compared against them on validation first — if it can't beat lag-7 there, adjust (tune within the "light" budget, reframe) before spending the holdout. This resolves the STATE.md blocker about implausible headline risk.
- **D-06:** **WAPE is the primary decision metric** for Phase 2's internal comparisons (validation gate, tuning selection), with RMSE secondary. Phase 2 ships a small metrics helper (WAPE + RMSE) that Phase 3 extends into the full EVAL-01 suite — one metric definition, no drift between phases.

### Walk-forward CV configuration
- **D-07:** `TimeSeriesSplit` with **3 expanding folds and ~90-day test windows**, operating only on pre-July-2017 data (per Phase 1 D-02). Test windows mirror the real 3-month holdout horizon; 3 folds keeps total fits low per the "light tuning" mandate and 2-week clock. Escalate to 5 folds only if tuning results look noisy.
- **D-08:** **gap=0** between each fold's train and test windows. Features are leakage-safe by construction (shifted lags, shift-before-rolling, proven by Phase 1's leakage tests), and one-day-ahead evaluation makes adjacent train/test days the deployment scenario. Document this rationale in the code.

### Claude's Discretion
- **Model scope:** global XGBoost model across all 500 (store, item) series vs per-store models — user left this to Claude. Default to one global model with store/item as categorical features (standard for this dataset scale).
- **Light tuning specifics:** hand-picked params + early stopping vs `RandomizedSearchCV(cv=TimeSeriesSplit)`, parameter grid, iteration count — follow STACK.md guidance, keep it genuinely light. Early stopping uses the fixed Jul–Sep 2017 validation block per Phase 1 D-02.
- **Config placement:** CV fold count/test window and model hyperparameters belong in `config.yaml` parsed by the typed `Config` loader, consistent with Phase 1 D-04 (single source of truth). Exact key naming is Claude's call.
- **Module layout:** naming/structure under `src/forecasting/` for baseline, model, metrics, and training modules; artifact file locations under `data/processed/` or a models dir.

</decisions>

<specifics>
## Specific Ideas

- Headline sentence shape locked: "XGBoost improves **next-day** demand forecast WAPE by X% over a seasonal-naive baseline on a 3-month holdout" — the horizon word is deliberate and must survive into README (DOCS-01/DOCS-02).
- Both naive baselines are just existing lag columns (`lag_7`, and lag-364 derived the same way) — the comparison table costs almost nothing extra.
- The validation-block sanity gate exists so the holdout is spent exactly once, on final numbers.

</specifics>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Prior phase contract (split, features, config)
- `.planning/phases/01-scaffold-data-ingestion-feature-engineering/01-CONTEXT.md` — Locked split cutoffs (D-01..D-04), feature families (D-05..D-08); Phase 2 must not redefine any of these
- `src/forecasting/features/split.py` — `train_val_holdout_split()` is the ONLY split owner; Phase 2 imports it unchanged (FEAT-02)
- `config.yaml` + `src/forecasting/config.py` — Single source of truth for paths, lags, windows, cutoffs; Phase 2 extends it for model/CV settings

### Research (versions, pitfalls, architecture)
- `.planning/research/STACK.md` — Pinned versions (XGBoost 3.3.0, scikit-learn 1.9.0), `RandomizedSearchCV` + `TimeSeriesSplit` light-tuning guidance, native `save_model()` mandate
- `.planning/research/PITFALLS.md` — Temporal leakage pitfalls that constrain CV and evaluation design
- `.planning/research/ARCHITECTURE.md` — Stage-as-pure-function pattern, file-based stage handoff, artifact layer design

### Requirements & scope
- `.planning/ROADMAP.md` — Phase 2 goal and success criteria
- `.planning/REQUIREMENTS.md` — MODL-01..MODL-04 definitions; MAPE-as-primary ban (WAPE is the % headline metric)

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `train_val_holdout_split(df, cfg)` in `src/forecasting/features/split.py` — ready-made train/validation/holdout partition; Phase 2's entire data access goes through it
- `src/forecasting/features/build_features.py` — produces the full feature matrix including `lag_7` (headline baseline is a column read) and lag/rolling features XGBoost consumes
- `Config` dataclass + `load_config()` in `src/forecasting/config.py` — extend with model/CV keys rather than inventing new config surfaces
- `tests/conftest.py` synthetic fixtures — reuse for baseline/metrics/serialization unit tests (CI needs no Kaggle data)

### Established Patterns
- Pure-function stages with thin I/O wrappers; stages hand off via parquet/JSON files
- All tunables live in `config.yaml`, never hardcoded; cutoffs never appear as literals outside config
- ruff + pre-commit enforced; pytest ≥9 style tests on synthetic fixtures

### Integration Points
- Phase 3 consumes: serialized `model.json` (native XGBoost format), holdout predictions (both models), and the WAPE/RMSE metrics helper (extended to full EVAL-01 suite)
- Phase 4 dashboard ultimately reads prediction artifacts derived from this phase's outputs — keep per-model holdout predictions in a tidy, filterable shape (store, item, date, actual, predicted)

</code_context>

<deferred>
## Deferred Ideas

- **Recursive 90-day multi-step forecast demo** — predict day-by-day from a 2017-09-30 origin, feeding predictions back into lag/rolling features; a true "3 months out" forecast to complement the next-day backtest. Revisit after Phase 4 only if the 2-week timeline has slack.

</deferred>

---

*Phase: 02-baseline-xgboost-models-with-walk-forward-validation*
*Context gathered: 2026-07-17*
