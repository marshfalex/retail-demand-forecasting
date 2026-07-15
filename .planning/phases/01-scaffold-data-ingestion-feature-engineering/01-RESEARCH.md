# Phase 1: Scaffold, Data Ingestion & Feature Engineering - Research

**Researched:** 2026-07-15
**Domain:** Batch data pipeline scaffolding — Kaggle CSV ingestion, pandera schema validation, per-group time-series feature engineering (pandas), leakage-safe chronological splitting, repo hygiene (ruff/pre-commit)
**Confidence:** HIGH

## Summary

Phase 1 builds the entire foundation the rest of the project stands on: a greenfield installable Python package (`src/forecasting/`), a documented Kaggle fetch step, a schema-validated cleaning stage, group-wise leakage-safe feature engineering, one canonical chronological split function, and lint/format hygiene enforced via pre-commit. Nothing in this phase touches modeling — it produces `data/processed/*.parquet` artifacts and a reusable `split.py` contract that Phases 2–4 will import unchanged.

The two highest-risk areas are (1) **feature leakage** — lag/rolling features must be computed strictly within `(store, item)` groups on an already-shifted series, verified by synthetic-fixture unit tests (FEAT-03), and (2) **schema/config drift** — the interim parquet's dtypes and the chronological cutoffs must be defined in exactly one place each (pandera schema for data shape, `config.yaml` + a typed dataclass loader for cutoffs/paths) so every later phase inherits correctness rather than re-deriving it. CONTEXT.md has already locked the cutoff dates (train ≤2017-06-30, validation 2017-07-01–09-30, holdout 2017-10-01–12-31), the rolling windows (7/28-day mean+std on shifted data), and the NaN policy (drop incomplete rows, ~730K usable rows remain) — this research validates those decisions against the verified dataset schema and fills in the one gap CONTEXT.md left open: how to implement schema validation (DATA-02) idiomatically.

**Primary recommendation:** Use `pandera`'s `DataFrameModel` (class-based, pydantic-like) for schema validation in the clean stage, pin it via `pandera[pandas]` alongside the versions already locked in CLAUDE.md/STACK.md, and follow the ARCHITECTURE.md pure-function-stage pattern throughout — every stage is `(df, config) -> df` with a thin I/O wrapper, which is what makes FEAT-03's synthetic-fixture tests trivial to write.

## Architectural Responsibility Map

This phase is a batch data pipeline, not a client/server web app — the standard Browser/Frontend/API/CDN/DB tier table does not map cleanly. The applicable decomposition is **pipeline stage ownership**, which serves the same purpose (preventing capability misassignment across later phases).

| Capability | Owning Stage | Secondary | Rationale |
|------------|-------------|-----------|-----------|
| Raw data acquisition (Kaggle fetch, credential handling) | `data/ingest.py` | — | Only place that talks to the Kaggle API/CLI; must never run inside CI or the future Streamlit app (PITFALLS.md #7) |
| Schema/dtype enforcement | `data/clean.py` (pandera schema) | — | One schema, one place; downstream stages trust the interim parquet's dtypes without re-checking |
| Calendar/lag/rolling feature computation | `features/build_features.py` | — | Owns the `(store, item)` groupby + shift-before-rolling discipline (FEAT-01) |
| Chronological cutoffs (train/val/holdout dates) | `features/split.py` (or `config.py`, per D-04) | Phase 2 (models), Phase 3 (evaluation) import it | Single source of truth per Pattern 3 in ARCHITECTURE.md and FEAT-02 — this is the contract every later phase depends on |
| Pipeline settings (paths, lags, windows, cutoffs) | `config.yaml` + `config.py` dataclass loader | All stages | D-04 resolves the config.py-vs-config.yaml ambiguity from earlier research in favor of yaml + typed loader |
| Lint/format enforcement | `.pre-commit-config.yaml` + `pyproject.toml [tool.ruff]` | CI (Phase 3) | REPO-04 scopes only the local pre-commit hook here; GitHub Actions wiring is Phase 3 (REPO-03) |
| Leakage verification | `tests/test_build_features.py` (synthetic fixtures) | — | FEAT-03 — must exist before Phase 2 trusts the feature pipeline's output |

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| DATA-01 | Fetch Kaggle Store Item Demand dataset via one documented command; `kaggle.json`/raw data gitignored | Verified dataset identity/schema (`date, store, item, sales`; 913K rows, 10 stores × 50 items × 2013-01-01–2017-12-31); kagglehub 1.0.2 + kaggle 2.2.3 fallback pattern from STACK.md; credential handling per PITFALLS.md #7 |
| DATA-02 | Cleaning stage validates schema, converts raw CSV to typed interim parquet | pandera 0.32.1 `DataFrameModel` pattern (verified via PyPI wheel metadata, compatible with pandas≥2.1.1/numpy≥1.24.4); pyarrow≥13.0.0 required for `.to_parquet()` (verified via pandas 3.0.3 wheel metadata) |
| FEAT-01 | Calendar, lag (1/7/14/28/365), rolling-window features per (store, item) group, shift-before-rolling | PITFALLS.md #1 (group-boundary leakage) and FEATURES.md table-stakes section; CONTEXT.md D-05/D-06/D-08 lock windows/stats/scope |
| FEAT-02 | Single chronological split function owning all cutoffs, reused by every model | ARCHITECTURE.md Pattern 3; CONTEXT.md D-01–D-04 lock exact dates |
| FEAT-03 | Unit tests on synthetic fixtures proving no cross-series/future leakage | PITFALLS.md #1 warning signs and test design; CONTEXT.md discretion note on fixture design |
| REPO-04 | ruff + pre-commit configured for lint/format | STACK.md pins (ruff 0.15.21, pre-commit 4.6.0) — verified current on PyPI |
</phase_requirements>

## Standard Stack

### Core (already pinned in CLAUDE.md — treated as canonical, re-verified against registry this session)

| Library | Version | Purpose | Verification |
|---------|---------|---------|---------------|
| Python | 3.12 | Runtime | `[VERIFIED: local environment]` — 3.12.10 confirmed installed via `python --version` |
| pandas | 3.0.3 (exact pin) | DataFrame ops, feature engineering, parquet I/O | `[CITED: CLAUDE.md]` — already verified in prior research session |
| pyarrow | ≥13.0.0 (latest 25.0.0) | Required backend for `pandas.to_parquet()`/`read_parquet()` | `[VERIFIED: PyPI]` — confirmed via pandas 3.0.3 wheel metadata (`Requires-Dist: pyarrow>=13.0.0; extra == "parquet"`) and `pip index versions pyarrow` (25.0.0 latest) this session |
| pandera | 0.32.1 (install as `pandera[pandas]`) | Schema/dtype validation for the interim parquet (DATA-02) | `[VERIFIED: PyPI]` — confirmed via `pip index versions pandera` (0.32.1 latest) and wheel METADATA inspection this session: `Requires-Python >=3.10`, pandas extra requires `pandas>=2.1.1, numpy>=1.24.4` — compatible with the pinned pandas 3.0.3/NumPy 2.5.x stack |
| PyYAML | ≥6.0 | `config.yaml` parsing (D-04) | `[CITED: STACK.md]` |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| kagglehub | ≥0.3.1 (latest 1.0.2) | Primary programmatic dataset download | `[VERIFIED: PyPI]` — `pip index versions kagglehub` confirms 1.0.2 latest, satisfies the ≥0.3.1 floor. Still requires one-time browser-based competition rule acceptance before `kagglehub.competition_download()` works (STACK.md caveat, unchanged) |
| kaggle | 2.2.3 | Fallback CLI/API, CI-friendly env-var auth | `[VERIFIED: PyPI]` — confirmed current via registry check |
| typer | ≥0.15 (latest 0.27.0) | CLI orchestrator for pipeline stages (used lightly in this phase for `ingest`/`clean`/`build-features` subcommands; full `run-all` wiring is Phase 3's REPO-01) | `[VERIFIED: PyPI]` |
| dataclasses (stdlib) | — | Typed config object loaded from `config.yaml` (D-04) | No extra dependency — `@dataclass` + `yaml.safe_load()` is sufficient for this scope; do not reach for pydantic/Hydra here |

### Development Tools (already pinned in CLAUDE.md, re-verified this session)

| Tool | Version | Verification |
|------|---------|---------------|
| ruff | 0.15.21 | `[VERIFIED: PyPI]` — `pip index versions ruff` confirms 0.15.21 latest |
| pre-commit | 4.6.0 | `[VERIFIED: PyPI]` — `pip index versions pre-commit` confirms 4.6.0 latest |
| pytest | ≥9.0,<10 (latest 9.1.1) | `[VERIFIED: PyPI]` — `pip index versions pytest` confirms 9.1.1 latest |
| pytest-cov | latest | `[VERIFIED: PyPI]` — slopcheck flags "no linked source repo" (info-level, not blocking; see Package Legitimacy Audit) |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| pandera `DataFrameModel` | Hand-rolled `assert`/`if` schema checks | Faster to write initially, but scattered checks don't produce a single readable schema artifact, don't coerce dtypes consistently, and don't give a structured error report — pandera is nearly free for a 4-column dataset and directly satisfies "validates schema" in DATA-02's wording |
| pandera | `great_expectations` | GE is a much heavier framework (its own config/checkpoint system) built for data-quality monitoring in production pipelines with many tables — overkill for a single 4-column CSV in a 2-week solo project |
| `@dataclass` + PyYAML | Pydantic `BaseSettings` | Pydantic gives free validation/coercion but is already a pandera transitive dependency (pandera depends on pydantic) — using pydantic directly for config is a legitimate lighter-weight alternative if the dataclass loader proves too manual; stick with dataclass per D-04's explicit wording ("typed dataclass") unless friction appears |
| pyarrow parquet engine | fastparquet | fastparquet is less actively maintained and pandas' own docs steer toward pyarrow as the default/recommended engine for pandas 2.x/3.x; no reason to deviate |

**Installation:**
```bash
pip install "pandera[pandas]==0.32.1" "pyarrow>=13.0.0" "pyyaml>=6.0" "kagglehub>=0.3.1" "kaggle==2.2.3" "typer>=0.15"
pip install "ruff==0.15.21" "pre-commit==4.6.0" "pytest>=9.0,<10" "pytest-cov"
```

**Version verification:** All versions above were checked against the live PyPI registry this session (`pip index versions <pkg>`) and, for pandera and pandas, cross-checked against wheel METADATA for actual dependency constraints (not just registry existence). Training-data knowledge was not relied on for version numbers.

## Package Legitimacy Audit

slopcheck was installed successfully (`pip install slopcheck` → 0.6.1) and run against every new package this phase introduces (`slopcheck scan <pkg> --pkg pypi --json`).

| Package | Registry | slopcheck | Disposition |
|---------|----------|-----------|-------------|
| pandera | PyPI | OK | Approved |
| pyarrow | PyPI | OK | Approved |
| typer | PyPI | OK | Approved |
| kagglehub | PyPI | OK | Approved |
| kaggle | PyPI | OK | Approved |
| pyyaml | PyPI | OK | Approved |
| pandas | PyPI | OK | Approved (already pinned in CLAUDE.md) |
| xgboost | PyPI | OK | Approved (pinned, used in later phases, checked here for completeness) |
| scikit-learn | PyPI | OK | Approved (pinned, used in later phases) |
| ruff | PyPI | OK | Approved |
| pre-commit | PyPI | OK | Approved |
| pytest | PyPI | OK | Approved |
| pytest-cov | PyPI | OK (info: `NO_REPO` — no source repo link found) | Approved — info-level flag only, not a suspicious/slop signal; pytest-cov is a well-known, long-standing pytest-org package |

**Packages removed due to slopcheck [SLOP] verdict:** none.
**Packages flagged as suspicious [SUS]:** none. (`pytest-cov`'s `NO_REPO` info flag does not rise to SUS/SLOP severity and needs no checkpoint gate.)

Node.js-specific postinstall-script scanning does not apply — this is a pure-Python phase with no npm packages.

## Architecture Patterns

### System Architecture Diagram (Phase 1 slice of the full pipeline)

```
Kaggle Store Item Demand Forecasting Challenge (competition CSV)
        │  (one-time browser: accept competition rules)
        ▼
┌─────────────────────┐   documented command    ┌───────────────────┐
│  data/ingest.py      │ ───────────────────────▶│ data/raw/train.csv │  [gitignored]
│  kagglehub.competition│                          └───────────────────┘
│  _download() / kaggle │                                   │
│  CLI fallback          │                                   ▼
└─────────────────────┘                     ┌────────────────────────────┐
                                              │ data/clean.py               │
                                              │ pandera DataFrameModel      │
                                              │ validate + coerce dtypes    │
                                              └────────────────────────────┘
                                                            │
                                                            ▼
                                          data/interim/sales_clean.parquet  [gitignored]
                                                            │
                                                            ▼
                                ┌───────────────────────────────────────────┐
                                │ features/build_features.py                 │
                                │ groupby(store,item).sort(date)             │
                                │  → calendar features                       │
                                │  → shift(k).rolling(w) lag/rolling features │
                                │  → dropna (D-07)                           │
                                └───────────────────────────────────────────┘
                                                            │
                                                            ▼
                                          features/split.py: train_val_holdout_split(df, cfg)
                                          (owns 2017-06-30 / 07-01 / 09-30 / 10-01 / 12-31 cutoffs)
                                                            │
                                    ┌───────────────────────┼───────────────────────┐
                                    ▼                       ▼                       ▼
                            train (≤ 2017-06-30)   validation (Jul–Sep)      holdout (Oct–Dec)
                            [Phase 2: TimeSeriesSplit]  [Phase 2: early stopping] [never touched until final metric]
```

Data enters at `ingest.py` (Kaggle CSV), flows through two pure transformation stages (`clean.py`, `build_features.py`), and exits this phase as three chronologically-partitioned, feature-complete DataFrames ready for Phase 2's models. `config.yaml` is read once at each stage's I/O wrapper and threaded through as a typed `Config` object — no stage re-derives paths or cutoffs independently.

### Recommended Project Structure

This matches ARCHITECTURE.md's canonical layout; only the Phase-1-relevant subset is shown here (models/, evaluation/, app.py are later phases but the scaffold should reserve the directories now per REPO-04's "hygiene from day one" framing):

```
retail-demand-forecasting/
├── data/
│   ├── raw/                        # gitignored — kaggle CSV lands here
│   ├── interim/                    # gitignored — cleaned/typed parquet
│   └── processed/                  # tracked — train/val/holdout feature parquets
├── src/
│   └── forecasting/
│       ├── __init__.py
│       ├── config.py               # Config dataclass + load_config(path) -> Config
│       ├── data/
│       │   ├── __init__.py
│       │   ├── ingest.py           # kagglehub/kaggle fetch + raw file existence check
│       │   ├── clean.py            # pandera schema + raw->interim pure function + I/O wrapper
│       │   └── schema.py           # pandera DataFrameModel definitions (raw + interim)
│       └── features/
│           ├── __init__.py
│           ├── build_features.py   # calendar/lag/rolling pure function + I/O wrapper
│           └── split.py            # train_val_holdout_split(df, cfg) — the single cutoff owner
├── config.yaml                     # paths, lags, windows, cutoff dates (D-04)
├── tests/
│   ├── conftest.py                 # synthetic multi-(store,item) fixture DataFrame
│   ├── test_clean.py
│   ├── test_build_features.py      # FEAT-03 leakage tests live here
│   └── test_split.py
├── pyproject.toml                  # package metadata, [tool.ruff], [tool.pytest.ini_options]
├── requirements.txt                # pinned versions
├── .pre-commit-config.yaml
├── .gitignore                      # data/raw/, data/interim/, kaggle.json, .kaggle/, .venv
└── README.md
```

### Pattern 1: Stage-as-pure-function, thin I/O wrapper (from ARCHITECTURE.md, directly applicable here)

**What:** Every stage exposes `stage_fn(df, cfg) -> df` with zero disk I/O; a separate `run(cfg)` reads/writes files around it.
**When to use:** `clean.py`, `build_features.py`, `split.py` — every function FEAT-03 needs to unit test.
**Example:**
```python
# src/forecasting/features/build_features.py
import pandas as pd

def build_features(df: pd.DataFrame, cfg: "Config") -> pd.DataFrame:
    """Pure: interim sales df -> feature df. No I/O."""
    df = df.sort_values(["store", "item", "date"])
    df = add_calendar_features(df)
    df = add_lag_features(df, group_cols=["store", "item"], lags=cfg.lag_days)
    df = add_rolling_features(df, group_cols=["store", "item"], windows=cfg.rolling_windows)
    return df.dropna(subset=cfg.feature_columns)  # D-07: drop incomplete rows

def run(cfg: "Config") -> None:
    df = pd.read_parquet(cfg.interim_path)
    out = build_features(df, cfg)
    out.to_parquet(cfg.processed_features_path)
```

### Pattern 2: Chronological split owned by one function (FEAT-02, ARCHITECTURE.md Pattern 3)

**What:** A single function decides train/validation/holdout membership from explicit calendar-date cutoffs; every consumer imports it rather than re-deriving cutoffs.
**When to use:** Called once per pipeline run in this phase; imported unchanged by Phase 2 (model training/CV) and Phase 3 (evaluation).
**Example:**
```python
# src/forecasting/features/split.py
import pandas as pd

def train_val_holdout_split(
    df: pd.DataFrame, cfg: "Config"
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """The only place train/validation/holdout cutoffs are defined (FEAT-02)."""
    train = df[df["date"] <= cfg.train_end]
    validation = df[(df["date"] >= cfg.validation_start) & (df["date"] <= cfg.validation_end)]
    holdout = df[(df["date"] >= cfg.holdout_start) & (df["date"] <= cfg.holdout_end)]
    return train, validation, holdout
```
Cutoffs (`cfg.train_end = 2017-06-30`, etc.) come from `config.yaml`, never hardcoded a second time anywhere else — this is what CONTEXT.md D-01–D-04 require.

### Pattern 3: Group-wise shift-before-rolling (PITFALLS.md #1 — the highest-risk pattern in this phase)

**What:** Sort by `(store, item, date)`, `groupby(['store','item'])`, then `shift(k)` before any `rolling()` call. Never compute `rolling()` on the raw, unshifted target.
**Example:**
```python
# src/forecasting/features/build_features.py
def add_lag_features(df: pd.DataFrame, group_cols: list[str], lags: list[int]) -> pd.DataFrame:
    g = df.groupby(group_cols, sort=False)["sales"]
    for k in lags:
        df[f"lag_{k}"] = g.shift(k)  # k >= 1 always — never shift(0)
    return df

def add_rolling_features(df: pd.DataFrame, group_cols: list[str], windows: list[int]) -> pd.DataFrame:
    shifted = df.groupby(group_cols, sort=False)["sales"].shift(1)  # shift ONCE before any rolling
    for w in windows:
        df[f"rolling_mean_{w}"] = shifted.groupby([df[c] for c in group_cols]).rolling(w).mean().reset_index(level=group_cols, drop=True)
        df[f"rolling_std_{w}"] = shifted.groupby([df[c] for c in group_cols]).rolling(w).std().reset_index(level=group_cols, drop=True)
    return df
```
Note the `groupby(...).rolling(w)` pattern on an already-`.groupby(...).shift(1)`'d series — this is the idiomatic pandas way to satisfy D-05 ("computed on the already-shifted series"). A simpler equivalent using `.transform` per group is also valid; either is acceptable as long as the shift happens before the rolling window and both operate strictly within each `(store, item)` group.

### Pattern 4: Config.yaml + typed dataclass loader (D-04)

**What:** One `config.yaml` holds paths, lag/window lists, and the exact cutoff dates; `config.py` parses it into an immutable dataclass so every stage gets IDE-typed, validated config instead of raw dict access.
**Example:**
```yaml
# config.yaml
data:
  raw_path: data/raw/train.csv
  interim_path: data/interim/sales_clean.parquet
  processed_dir: data/processed
features:
  lag_days: [1, 7, 14, 28, 365]
  rolling_windows: [7, 28]
split:
  train_end: "2017-06-30"
  validation_start: "2017-07-01"
  validation_end: "2017-09-30"
  holdout_start: "2017-10-01"
  holdout_end: "2017-12-31"
```
```python
# src/forecasting/config.py
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
import yaml

@dataclass(frozen=True)
class Config:
    raw_path: Path
    interim_path: Path
    processed_dir: Path
    lag_days: list[int]
    rolling_windows: list[int]
    train_end: date
    validation_start: date
    validation_end: date
    holdout_start: date
    holdout_end: date

def load_config(path: str = "config.yaml") -> Config:
    raw = yaml.safe_load(Path(path).read_text())
    return Config(
        raw_path=Path(raw["data"]["raw_path"]),
        interim_path=Path(raw["data"]["interim_path"]),
        processed_dir=Path(raw["data"]["processed_dir"]),
        lag_days=raw["features"]["lag_days"],
        rolling_windows=raw["features"]["rolling_windows"],
        train_end=date.fromisoformat(raw["split"]["train_end"]),
        validation_start=date.fromisoformat(raw["split"]["validation_start"]),
        validation_end=date.fromisoformat(raw["split"]["validation_end"]),
        holdout_start=date.fromisoformat(raw["split"]["holdout_start"]),
        holdout_end=date.fromisoformat(raw["split"]["holdout_end"]),
    )
```

### Pattern 5: pandera schema for the clean stage (DATA-02)

**What:** Define the raw and interim schemas as `pandera.DataFrameModel` classes; `clean.py` calls `.validate()` (with `coerce=True`) instead of hand-rolled assertions.
**Example:**
```python
# src/forecasting/data/schema.py
# Source: https://pandera.readthedocs.io/en/stable/dataframe_models.html (verified 0.32.1 via PyPI this session)
import pandera.pandas as pa
from pandera.typing import Series
import pandas as pd

class RawSalesSchema(pa.DataFrameModel):
    date: Series[str]                       # raw CSV column is a string before parsing
    store: Series[int] = pa.Field(ge=1, le=10)
    item: Series[int] = pa.Field(ge=1, le=50)
    sales: Series[int] = pa.Field(ge=0)

    class Config:
        strict = True

class InterimSalesSchema(pa.DataFrameModel):
    date: Series[pd.Timestamp]
    store: Series[int] = pa.Field(ge=1, le=10)
    item: Series[int] = pa.Field(ge=1, le=50)
    sales: Series[int] = pa.Field(ge=0)

    class Config:
        strict = True
```
```python
# src/forecasting/data/clean.py
import pandas as pd
from forecasting.data.schema import RawSalesSchema, InterimSalesSchema

def clean(df: pd.DataFrame) -> pd.DataFrame:
    RawSalesSchema.validate(df)               # fail fast on unexpected raw shape
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.drop_duplicates(subset=["date", "store", "item"])
    return InterimSalesSchema.validate(df)     # guarantees typed output contract
```
The `store ge=1, le=10` / `item ge=1, le=50` bounds should be treated as an assumption to confirm on first real load (see Assumptions Log) — they are the commonly cited dimensions for this dataset but the plan should verify them against the actual downloaded CSV rather than hardcoding blind.

### Anti-Patterns to Avoid

- **Rolling/lag features computed on the whole DataFrame sorted only by date, without `groupby(['store','item'])` first:** silently blends unrelated series (PITFALLS.md #1) — the single most likely bug in this phase.
- **`rolling()` called directly on the raw (unshifted) target column:** leaks the current/target day into its own feature.
- **Config values (cutoff dates, lag lists) hardcoded in more than one file:** violates FEAT-02's explicit "single source of truth" requirement and is exactly the failure mode Pattern 3 in ARCHITECTURE.md warns against.
- **Committing `data/raw/` or `kaggle.json`:** PITFALLS.md #7 — gitignore both from the first commit, not retroactively.
- **Reaching for `great_expectations` or a hand-rolled validation framework:** overkill for a 4-column schema; pandera's `DataFrameModel` is the right-sized tool (see Don't Hand-Roll below).

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|--------------|-----|
| Schema/dtype validation of the cleaned DataFrame | Custom `assert df.dtypes[...] == ...` chains scattered through `clean.py` | `pandera.DataFrameModel` (Pattern 5 above) | Centralizes the contract in one readable class, coerces types consistently, produces structured validation errors, and is the ecosystem-standard tool for exactly this job — DATA-02 literally asks for "schema validates," which is pandera's purpose |
| Group-wise shifted rolling statistics | A manual per-(store,item) Python loop building rolling windows row by row | `groupby(...).shift(1)` then `groupby(...).rolling(w)` (Pattern 3 above) | Pandas' native groupby+rolling is vectorized, well-tested, and is the idiomatic approach documented across every source in PITFALLS.md #1 and FEATURES.md — a manual loop is slower and more bug-prone, not more correct |
| YAML config parsing/validation | Hand-rolled recursive dict-key existence checks | `yaml.safe_load()` + `@dataclass` (Pattern 4) | Stdlib `dataclasses` + PyYAML is sufficient for ~10 config keys; don't add Hydra/OmegaConf/pydantic-settings for this scope (matches STACK.md's explicit "unnecessary for this scope" guidance) |
| US holiday flags (if pursued) | Hand-maintained list of US holiday dates | `holidays` package (only if pursued — CONTEXT.md leaves this to discretion, leaning toward skipping) | If added later, holiday-date logic (observed vs. actual, moving holidays like Thanksgiving) is genuinely fiddly to hand-roll correctly; a dedicated package solves it in one line — but per CONTEXT.md, skip this dependency unless it proves nearly free |

**Key insight:** Every hand-roll temptation in this phase (schema checks, rolling windows, config parsing) has a small, well-tested library that does it in fewer lines and with fewer edge-case bugs than a custom version — this is a scaffold phase, and the "engineer signal" comes from picking the right small tool, not building infrastructure from scratch.

## Common Pitfalls

### Pitfall 1: Lag/rolling features computed across (store, item) group boundaries
**What goes wrong:** A `shift()`/`rolling()` applied to the whole DataFrame sorted only by date pulls values from a different store/item series into the current row.
**Why it happens:** Easy to forget `groupby(['store','item'])` before `shift`/`rolling` on long-format panel data; centered or unshifted rolling windows are a common copy-paste error from generic (non-forecasting) time-series tutorials.
**How to avoid:** Always sort by `(store, item, date)`, always `groupby(['store','item'])` before any `shift`/`rolling`, enforce lag ≥ 1, compute rolling stats on the already-shifted series (Pattern 3 above).
**Warning signs:** Suspiciously high validation accuracy on the very first pass; NaN counts after feature generation that don't align with each group's start (too few or too many NaNs per group).
`[CITED: .planning/research/PITFALLS.md#pitfall-1]`

### Pitfall 2: Global feature statistics computed before the split exists
**What goes wrong:** Even though FEAT-01/D-08 scope this phase to calendar+lag+rolling only (no global aggregates), a future contributor could add a "mean sales for this store" feature computed over the full dataset — silently leaking test-period information.
**Why it happens:** Feels natural to compute once, in a single pass, before any train/test split is applied.
**How to avoid:** D-08 already locks the feature matrix to calendar/lag/rolling only for this phase — treat any proposal to add a store/item aggregate feature as out of scope, not just something to "compute carefully." If it resurfaces in a later phase, any such statistic must be fit only on the training portion and applied (not recomputed) to validation/holdout.
`[CITED: .planning/research/PITFALLS.md#pitfall-3]`

### Pitfall 3: Kaggle credentials or raw data committed to the repo
**What goes wrong:** Committing `kaggle.json` (immediate public credential leak) or the raw CSV (Kaggle redistribution terms, repo bloat).
**Why it happens:** Fastest path under time pressure for a solo 2-week project.
**How to avoid:** `.gitignore` `kaggle.json`, `.kaggle/`, `data/raw/`, and `data/interim/` from the very first commit (before the first `git add`). Document the one-time Kaggle auth setup (`~/.kaggle/kaggle.json` or `KAGGLE_USERNAME`/`KAGGLE_KEY` env vars) and the one-time browser-based competition-rules acceptance in the README.
**Warning signs:** `git log` history containing `kaggle.json` even if later deleted (still present in history).
`[CITED: .planning/research/PITFALLS.md#pitfall-7]`

### Pitfall 4: Config/cutoff values drift between files
**What goes wrong:** A second, slightly different date cutoff gets hardcoded somewhere (e.g., a notebook or a test), and results become silently inconsistent between the pipeline and the reported metrics.
**Why it happens:** Copy-pasting a date literal is easier than importing the config object, especially under time pressure.
**How to avoid:** Every module that needs a cutoff imports `load_config()` / receives a `Config` object — never a literal date string. Code review check: grep for ISO date literals (`2017-`) outside `config.yaml` and `config.py`.
`[CITED: .planning/research/ARCHITECTURE.md#pattern-3]`

### Pitfall 5: pandera schema too loose or too strict on first real data load
**What goes wrong:** The `store ge=1, le=10` / `item ge=1, le=50` bounds in Pattern 5's example are asserted from commonly-cited dataset dimensions, not from directly inspecting the actual downloaded CSV. If the real file has a different range (or the dataset changes), `strict=True` validation could reject valid rows, or a too-loose schema could silently admit bad rows.
**Why it happens:** Kaggle competition download requires authenticated access; the exact CSV wasn't directly inspected during this research session (see Assumptions Log A1).
**How to avoid:** The first task in this phase's plan should run the ingest step, load the raw CSV, and print `df.describe()` / `df['store'].unique()` / `df['item'].unique()` / `df['date'].min()`, `df['date'].max()` before finalizing the pandera schema bounds — treat the schema as provisional until verified against real data, exactly as D-03 already instructs for the date range ("Verify exact dataset date range on first load").
**Warning signs:** `pandera.errors.SchemaError` on the very first `clean()` call against real data.

## Code Examples

See Architecture Patterns section above (Patterns 1–5) for verified, phase-relevant code: pure-function stage wrapper, chronological split function, group-wise shift-before-rolling, config.yaml + dataclass loader, and pandera schema definitions. All patterns are sourced from `.planning/research/ARCHITECTURE.md`, `.planning/research/PITFALLS.md` (already-verified prior research), and pandera's official docs (verified via wheel metadata + `pandera.readthedocs.io` this session).

### Synthetic fixture design for FEAT-03 (leakage tests)

```python
# tests/conftest.py
import pandas as pd
import pytest

@pytest.fixture
def synthetic_sales_df() -> pd.DataFrame:
    """Two (store, item) series, deterministic values, enough rows to
    exercise lag_28 and a partial year for lag_365 boundary behavior."""
    dates = pd.date_range("2013-01-01", periods=40, freq="D")
    rows = []
    for store, item, base in [(1, 1, 100), (2, 5, 500)]:
        for i, d in enumerate(dates):
            rows.append({"date": d, "store": store, "item": item, "sales": base + i})
    return pd.DataFrame(rows)
```
```python
# tests/test_build_features.py
def test_lag_features_do_not_cross_series(synthetic_sales_df):
    out = build_features(synthetic_sales_df, cfg=test_config)
    # store 1/item 1 and store 2/item 5 have disjoint value ranges (100s vs 500s)
    s1 = out[(out.store == 1) & (out.item == 1)]
    s2 = out[(out.store == 2) & (out.item == 5)]
    assert s1["lag_1"].dropna().between(100, 200).all()
    assert s2["lag_1"].dropna().between(500, 600).all()

def test_lag_k_equals_same_group_value_at_t_minus_k(synthetic_sales_df):
    out = build_features(synthetic_sales_df, cfg=test_config)
    g = out[(out.store == 1) & (out.item == 1)].sort_values("date").reset_index(drop=True)
    assert (g["lag_7"].iloc[10] == g["sales"].iloc[10 - 7])

def test_nan_count_aligns_with_group_start(synthetic_sales_df):
    out = build_features_no_dropna(synthetic_sales_df, cfg=test_config)  # pre-D-07-dropna variant
    g = out[(out.store == 1) & (out.item == 1)]
    assert g["lag_28"].isna().sum() == 28  # first 28 rows of the group

def test_rolling_never_includes_current_or_future_day(synthetic_sales_df):
    out = build_features(synthetic_sales_df, cfg=test_config)
    g = out[(out.store == 1) & (out.item == 1)].sort_values("date").reset_index(drop=True)
    # rolling_mean_7 at row 10 must equal mean of shifted values [3..9], never including row 10's own sales
    expected = g["sales"].iloc[3:10].mean()
    assert abs(g["rolling_mean_7"].iloc[10] - expected) < 1e-9
```
This satisfies CONTEXT.md's four explicit fixture requirements: no cross-series contamination, `lag_k` correctness, NaN-count alignment with group starts, and rolling features never including the current/future day.

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|-------------------|---------------|--------|
| `pandas.DataFrame.rolling()` applied directly to a flat, date-sorted panel dataset | `groupby(...).shift(1).rolling(w)` per-group pattern | Long-standing pandas idiom, not a recent change — but still the #1 tutorial mistake found in Kaggle-kernel-style repos per PITFALLS.md/FEATURES.md competitor analysis | Directly determines whether the headline "% improvement" claim is trustworthy |
| Hand-rolled schema assertions | `pandera.DataFrameModel` class-based schemas (pydantic-like API) | pandera has offered `DataFrameModel` since ~0.6; 0.32.1 (June 2026) adds a Narwhals-powered backend for cross-library validation (pandas/polars/dask) — not needed here since this project is pandas-only, but confirms the library is actively maintained | Lower-maintenance, more readable validation code than ad hoc asserts |

**Deprecated/outdated:** None specific to this phase's scope — the pandas rolling/groupby API used here is stable across pandas 2.x/3.x.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|----------------|
| A1 | Dataset column bounds are `store` 1–10, `item` 1–50, date range 2013-01-01 to 2017-12-31, ~913K rows | Pattern 5 (pandera schema), Summary | `[ASSUMED]` — corroborated by multiple WebSearch sources (Kaggle competition page title/description, multiple GitHub reference repos) and matches CONTEXT.md D-03's stated expectation ("holdout ...2017-12-31... adjust dates only if data ends on a different date"), but was not verified by directly downloading and inspecting the CSV in this research session (requires authenticated Kaggle access). If store/item ranges or the date range differ, the pandera `Field(ge=..., le=...)` bounds and the `config.yaml` cutoff dates need adjustment on first real load — low implementation risk (one config edit), but the plan should include an explicit "verify against real data" task rather than trusting the schema blind, exactly as D-03 already anticipates for dates. |
| A2 | `groupby(...).rolling(w)` on a pre-shifted Series (Pattern 3's exact code) is the cleanest idiomatic implementation vs. `.transform()`-based alternatives | Architecture Patterns, Pattern 3 | `[ASSUMED]` based on general pandas API knowledge, not directly verified via Context7/official pandas docs this session (no Context7 MCP tool was available in this environment). Low risk — the pandas `groupby`+`rolling`+`shift` API surface is stable and well-documented; multiple equivalent implementations exist and any would satisfy D-05's requirement, this is a style choice not a correctness risk. |
| A3 | `store`/`item` should be `int` dtype (not `category`) in the interim/processed parquet | Pattern 5 (pandera schema) | `[ASSUMED]` — reasonable default for a 10×50 dimension dataset (small cardinality either way), but `category` dtype would be marginally more memory-efficient and is what ARCHITECTURE.md's scaling considerations table suggests for the larger Walmart fallback dataset. Low risk — trivial to change the pandera `Field` type and one `.astype()` call if Phase 2/3 profiling shows it matters. |

**If this table is empty:** N/A — see entries above. All three assumptions are low-risk, config-level details that surface naturally on first real pipeline run and are cheap to correct.

## Open Questions

1. **Exact store/item cardinality and date range of the real downloaded CSV**
   - What we know: Multiple independent sources (Kaggle competition page, several public GitHub solution repos) consistently describe 10 stores × 50 items × 2013-01-01–2017-12-31 (~913,000 rows).
   - What's unclear: This wasn't confirmed by directly inspecting the CSV bytes in this session (Kaggle requires authenticated download).
   - Recommendation: Make "download, load, and print `.describe()`/date range/unique store-item counts" the very first executable task in the plan, before finalizing the pandera schema's `Field` bounds or `config.yaml`'s cutoff dates — this is cheap and directly resolves A1.

2. **Whether `holidays` package should be added for calendar features**
   - What we know: CONTEXT.md explicitly leaves this to Claude's discretion, "lean toward skipping the extra dependency on this clean/synthetic dataset unless it's nearly free."
   - What's unclear: Whether US holiday flags meaningfully help XGBoost later, vs. just being scope creep now.
   - Recommendation: Skip in this phase per CONTEXT.md's stated lean; FEAT-01's three families (calendar, lag, rolling) don't require it, and D-08 already scopes the feature matrix tightly. Revisit only if Phase 2 feature-importance analysis shows a clear gap around holiday periods.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|-------------|-----------|---------|----------|
| Python 3.12 | Entire pipeline (hard pin per CLAUDE.md) | ✓ | 3.12.10 | — |
| pip | Package installation | ✓ | 25.0.1 | — |
| git | Version control, repo scaffold | ✓ | 2.53.0 | — |
| kaggle CLI | DATA-01 fallback download path | ✗ | — | Install via `pip install kaggle==2.2.3` as part of this phase's setup — not a blocker, just not pre-installed |
| Kaggle credentials (`~/.kaggle/kaggle.json` or env vars) | DATA-01 | ✗ | — | User must complete one-time Kaggle account setup + competition rule acceptance (documented step per DATA-01/PITFALLS.md #7) — this is expected user setup, not a missing tool; the plan should include this as an explicit, clearly-flagged manual prerequisite step, not assume it's already done |
| uv | Optional faster package manager | ✗ | — | Plain `pip`/`venv` (already the STACK.md-recommended default) — no functional gap |

**Missing dependencies with no fallback:** None — everything missing has a documented, low-effort resolution path.

**Missing dependencies with fallback:** kaggle CLI (installable via pip, one command); Kaggle credentials (one-time user setup, must be documented in README per DATA-01's own wording — this is the task's job, not a pre-existing blocker).

## Project Constraints (from CLAUDE.md)

- **Python 3.12 hard pin** — verified locally installed and matches every dependency's minimum version requirement (pandas 3.0.3, NumPy 2.5.x, XGBoost 3.3.0, scikit-learn 1.9.0 all require or support 3.12).
- **pandas pinned to exact `3.0.3`**, never an unpinned `>=3.0` range — `3.0.4` was yanked from PyPI for datetime segfaults; `requirements.txt`/`pyproject.toml` in this phase's scaffold must pin the exact patch.
- **Never use `pickle`/`joblib` for model artifacts** — not directly relevant to Phase 1 (no models trained yet), but the scaffold's `models/` directory convention should already anticipate XGBoost's native `save_model()` JSON format for Phase 2.
- **No Docker** — scaffold must not introduce a Dockerfile or docker-compose; plain `pyproject.toml`/`requirements.txt` only.
- **`ruff` alone for lint/format** (not flake8+black+isort) — REPO-04 directly requires this; `ruff-check` before `ruff-format` in the pre-commit hook order per CLAUDE.md.
- **kagglehub preferred over raw `kaggle` CLI**, with `kaggle` CLI/API as the documented fallback (env-var auth for CI-friendliness later) — matches DATA-01's discretion note in CONTEXT.md.
- **Do not commit `data/raw/`, `data/interim/`, or Kaggle credentials** — `.gitignore` must cover these from the first commit.
- **`pyproject.toml` as single source of truth** for dependency pins, ruff config, and pytest config — avoid scattering `setup.cfg`/`requirements.txt`/`pytest.ini` (CLAUDE.md explicitly frames this as a portfolio-quality signal).

## Sources

### Primary (HIGH confidence)
- `.planning/research/ARCHITECTURE.md` — repo structure, pure-function-stage pattern, chronological split pattern (already-verified prior research session, HIGH confidence per its own metadata)
- `.planning/research/PITFALLS.md` — Pitfalls 1, 3, 7 (leakage, global stats, Kaggle credentials) — HIGH confidence per its own metadata
- `.planning/research/STACK.md` / CLAUDE.md — pinned core stack versions — HIGH confidence, PyPI-verified in the originating research session and re-verified this session
- PyPI registry (`pip index versions <pkg>`, verified this session): pandera 0.32.1, pyarrow 25.0.0, ruff 0.15.21, pre-commit 4.6.0, pytest 9.1.1, kagglehub 1.0.2, kaggle 2.2.3, typer 0.27.0
- pandera wheel METADATA (downloaded and inspected this session): confirms `Requires-Python >=3.10`, `pandas` extra requires `pandas>=2.1.1, numpy>=1.24.4`
- pandas 3.0.3 wheel METADATA (downloaded and inspected this session): confirms `parquet`/`pyarrow` extra requires `pyarrow>=13.0.0`
- slopcheck 0.6.1 (installed and run this session): all 13 phase-relevant packages scanned, all OK (one info-level NO_REPO flag on pytest-cov, not blocking)
- Local environment probe (this session): Python 3.12.10, pip 25.0.1, git 2.53.0.windows.2 confirmed installed; kaggle CLI and `~/.kaggle/` credentials confirmed absent

### Secondary (MEDIUM confidence)
- WebSearch: pandera latest-version/feature summary (readthedocs.io links, TDS/Medium articles) — cross-verified against PyPI registry + wheel metadata, upgraded to HIGH where the registry/metadata confirmed the claim
- WebSearch: Kaggle Store Item Demand Forecasting Challenge dataset schema (`date, store, item, sales`; 10 stores × 50 items × 2013–2017; ~913K rows) — multiple independent sources agree (Kaggle competition page metadata, several public GitHub solution repos), but not directly confirmed by downloading the authenticated CSV this session — see Assumptions Log A1

### Tertiary (LOW confidence)
- None flagged — all findings in this document were either directly tool-verified this session or carried forward from the already-verified prior research documents (ARCHITECTURE.md/PITFALLS.md/STACK.md/FEATURES.md).

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — every new package version was checked against the live PyPI registry and, for the two most load-bearing new additions (pandera, pyarrow), cross-verified via wheel METADATA for actual dependency constraints, not just registry existence.
- Architecture: HIGH — directly inherited from the already-HIGH-confidence ARCHITECTURE.md, applied to this phase's specific scope (patterns already source-cited there).
- Pitfalls: HIGH — directly inherited from the already-HIGH-confidence PITFALLS.md for leakage/credentials; the one genuinely new pitfall introduced by this research (pandera schema bounds needing real-data verification) is flagged transparently as MEDIUM/ASSUMED in the Assumptions Log rather than overstated.

**Research date:** 2026-07-15
**Valid until:** 2026-08-14 (30 days — this phase's dependencies are stable, non-fast-moving libraries; re-verify package versions only if planning is delayed past that window)
