# Phase 2: Baseline & XGBoost Models with Walk-Forward Validation - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-07-17
**Phase:** 02-baseline-xgboost-models-with-walk-forward-validation
**Areas discussed:** Forecast honesty at the holdout, Seasonal-naive baseline definition, Walk-forward CV configuration
**Areas offered but not selected:** Model scope & light tuning (left to Claude's discretion)

---

## Forecast honesty at the holdout

### Q1: How should XGBoost generate predictions for the Oct–Dec 2017 holdout?

| Option | Description | Selected |
|--------|-------------|----------|
| One-day-ahead backtest | Compute holdout features as-is; lag-1/7 use actual observed sales; simplest, reuses Phase 1 feature builder | |
| True 90-day recursive forecast | Predict day-by-day from 2017-09-30 origin, feeding predictions back into features; honest long-horizon claim but more code and compounding error | |
| Both: backtest headline + recursive demo | One-day-ahead backtest as headline metric, recursive added later only if time allows | ✓ |

**User's choice:** Both — backtest is the headline, recursive is a stretch demo.

### Q2: Where does the recursive 90-day forecast demo live?

| Option | Description | Selected |
|--------|-------------|----------|
| Deferred idea, not in Phase 2 | Captured for after Phase 4 if timeline has slack; zero critical-path risk | ✓ |
| Optional last plan in Phase 2 | Explicitly skippable final plan | |
| Phase 3 stretch (report extra) | Optional add-on to the evaluation report | |

**User's choice:** Deferred idea, not in Phase 2 (recommended option).

### Q3: How should the headline metric be framed, given predictions are one-day-ahead?

| Option | Description | Selected |
|--------|-------------|----------|
| Explicit: 'next-day forecasts' | Headline names the horizon; fully defensible under technical scrutiny | ✓ |
| Generic: 'demand forecasts' | Punchier but risks looking evasive if probed | |

**User's choice:** Explicit "next-day forecasts" framing (recommended option).

---

## Seasonal-naive baseline definition

### Q1: Which seasonal-naive definition is the official baseline (MODL-01)?

| Option | Description | Selected |
|--------|-------------|----------|
| Same weekday last week, lag-7 | Classic seasonal naive for daily data (m=7); strong, credible baseline | |
| Same weekday last year, lag-364 | Yearly seasonality with weekday alignment; weaker, inflates % improvement | |
| Report both, lag-7 as headline | Score both naives on identical rows; headline uses the stronger lag-7; nearly free | ✓ |

**User's choice:** Report both, lag-7 as headline.

### Q2: When to sanity-check that XGBoost can plausibly beat the lag-7 baseline?

| Option | Description | Selected |
|--------|-------------|----------|
| Early gate on validation block | Score naives on Jul–Sep 2017 validation before touching the holdout; compare XGBoost there first | ✓ |
| Holdout-only, compare at the end | Simpler but discovers a ~0% improvement at the worst moment | |

**User's choice:** Early gate on validation block (recommended option). Resolves the STATE.md blocker.

### Q3: Which metric drives Phase 2's internal comparisons?

| Option | Description | Selected |
|--------|-------------|----------|
| WAPE primary | Matches the designated headline % metric; small helper extended by Phase 3 | ✓ |
| RMSE primary | Matches XGBoost's training objective but diverges from the headline metric | |

**User's choice:** WAPE primary, RMSE secondary (recommended option).

---

## Walk-forward CV configuration

### Q1: How many walk-forward folds, and what test window per fold?

| Option | Description | Selected |
|--------|-------------|----------|
| 3 expanding folds, ~90-day tests | ≥2.5 years train per fold, test mirrors real horizon, low total fit count | ✓ |
| 5 expanding folds, ~90-day tests | More stable signal, ~1.7× compute | |
| 5 folds, sklearn default windows | Zero config but ~7-month test windows stop resembling the horizon | |

**User's choice:** 3 expanding folds, ~90-day test windows (recommended option). Escalate to 5 only if tuning looks noisy.

### Q2: Gap between each fold's train and test windows?

| Option | Description | Selected |
|--------|-------------|----------|
| No gap, gap=0 | Features leakage-safe by construction; adjacent days are the deployment scenario for next-day forecasting | ✓ |
| Gap = 7 days | Safety buffer; costs test data and contradicts the Phase 1 leakage-test story | |

**User's choice:** gap=0 (recommended option), with rationale documented in code.

---

## Claude's Discretion

- Model scope: global XGBoost model vs per-store models (default: one global model with store/item as categorical features)
- Light tuning specifics: method (RandomizedSearchCV vs hand-picked + early stopping), parameter grid, iteration count — per STACK.md, kept light
- Config key naming for CV/model settings in `config.yaml`
- Module layout under `src/forecasting/` and artifact file locations

## Deferred Ideas

- Recursive 90-day multi-step forecast demo — revisit after Phase 4 if the 2-week timeline has slack
