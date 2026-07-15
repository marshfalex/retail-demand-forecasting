# Phase 1: Scaffold, Data Ingestion & Feature Engineering - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-07-15
**Phase:** 01-Scaffold, Data Ingestion & Feature Engineering
**Areas discussed:** Split cutoff strategy, Rolling windows & NaN policy
**Areas offered but not selected:** Data fetch behavior, Calendar & holiday features (left to Claude's discretion)

---

## Split cutoff strategy

### Q1: Holdout window length

| Option | Description | Selected |
|--------|-------------|----------|
| Last 3 months (Recommended) | Matches the Kaggle competition's 3-month forecast horizon; covers a full quarter of seasonality (Oct–Dec 2017) | ✓ |
| Last 8 weeks | Smaller holdout, more training data, less seasonal variety | |
| Last 6 months | More robust but sacrifices training data | |

**User's choice:** Last 3 months

### Q2: Fixed validation block vs CV-only

| Option | Description | Selected |
|--------|-------------|----------|
| Fixed validation block (Recommended) | Jul–Sep 2017 dedicated window for early stopping/tuning; TimeSeriesSplit CV only on data before it | ✓ |
| CV-only, no fixed val block | Split function defines only the holdout cutoff | |
| You decide | Claude's discretion | |

**User's choice:** Fixed validation block

### Q3: Cutoff specification

| Option | Description | Selected |
|--------|-------------|----------|
| Explicit dates (Recommended) | Hardcoded calendar dates in config; deterministic and quotable in README | ✓ |
| Relative offsets | Computed from data's max date | |
| You decide | Claude's discretion | |

**User's choice:** Explicit dates

### Q4: Config home

| Option | Description | Selected |
|--------|-------------|----------|
| config.yaml + loader (Recommended) | Single config.yaml parsed into a typed dataclass by config.py loader; matches STACK.md PyYAML plan | ✓ |
| config.py constants only | Plain Python constants module | |
| You decide | Claude's discretion | |

**User's choice:** config.yaml + loader
**Notes:** Resolves the mild ARCHITECTURE.md (config.py) vs STACK.md (config.yaml) conflict.

---

## Rolling windows & NaN policy

### Q1: Rolling windows

| Option | Description | Selected |
|--------|-------------|----------|
| 7 & 28 days (Recommended) | Weekly and monthly signal; lean, explainable feature matrix | ✓ |
| 7, 14 & 28 days | Adds bi-weekly window, mostly redundant with 14-day lag | |
| 7, 28 & 91 days | Adds quarterly trend, overlaps lag-365 + calendar | |

**User's choice:** 7 & 28 days

### Q2: Rolling statistics

| Option | Description | Selected |
|--------|-------------|----------|
| Mean + std (Recommended) | Level + volatility; 4 rolling features total | ✓ |
| Mean only | Minimal, loses volatility signal | |
| Mean + std + min/max | 8 features, dilutes feature-importance story | |

**User's choice:** Mean + std

### Q3: NaN policy for lag-created gaps

| Option | Description | Selected |
|--------|-------------|----------|
| Drop incomplete rows (Recommended) | Drop rows with any NaN feature — training starts 2014; crisp leakage tests; mirrors baseline's year-one limitation (~730K rows remain) | ✓ |
| Keep NaNs for XGBoost | Native missing handling, more data, train-regime mismatch vs baseline | |
| Hybrid: drop lag-365 only | Conditional feature logic, extra complexity | |

**User's choice:** Drop incomplete rows

### Q4: Feature-matrix breadth

| Option | Description | Selected |
|--------|-------------|----------|
| Strict FEAT-01 only (Recommended) | Calendar + lags + rolling per (store, item); avoids global-aggregate leakage vector (PITFALLS.md #3) | ✓ |
| Add train-only aggregates | Store/item historical means fit before cutoff; extra fit/transform discipline | |
| You decide | Claude's discretion | |

**User's choice:** Strict FEAT-01 only

---

## Claude's Discretion

- Data fetch implementation (kagglehub vs kaggle CLI primary, credentials UX, skip-if-downloaded) — area offered but not selected for discussion
- Calendar feature list and whether to include US-holiday flags (`holidays` package) — area offered but not selected for discussion
- Package scaffold details (module naming, pyproject layout, ruff rules, pre-commit hook order)
- Synthetic fixture design for FEAT-03 leakage tests

## Deferred Ideas

None — discussion stayed within phase scope.
