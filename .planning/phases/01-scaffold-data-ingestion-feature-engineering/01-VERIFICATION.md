---
phase: 01-scaffold-data-ingestion-feature-engineering
verified: 2026-07-16T22:30:00Z
status: passed
score: 21/21 must-haves verified
has_blocking_gaps: false
overrides_applied: 0
---

# Phase 1: Scaffold, Data Ingestion, Feature Engineering Verification Report

**Phase Goal:** Users have a reproducible, leakage-safe data foundation — raw Kaggle data becomes cleaned, typed, feature-engineered data ready for modeling, inside a package with lint/format hygiene enforced from day one.
**Verified:** 2026-07-16T22:30:00Z
**Status:** passed
**Re-verification:** No — initial verification

## Goal Achievement

### Observable Truths (Roadmap Success Criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | One documented command fetches the raw Kaggle Store Item Demand dataset locally, credentials and raw/interim data gitignored, producing a schema-validated typed interim parquet | ✓ VERIFIED | `python -m forecasting.data.ingest` (README §Setup) invokes `fetch()` in `src/forecasting/data/ingest.py`; `.gitignore` excludes `kaggle.json`, `access_token`, `.kaggle/`, `data/raw/`, `data/interim/` (confirmed via `git check-ignore`, both print target paths). End-to-end run this session: `clean.run(load_config())` read the real 913,000-row `data/raw/train.csv` and wrote a 2.2MB `data/interim/sales_clean.parquet` that passed `InterimSalesSchema.validate` (strict, coerce=True, no exception raised) |
| 2 | Feature engineering produces calendar, lag (1/7/14/28/365), and rolling-window features per (store,item) group with shift-before-rolling, and unit tests on synthetic fixtures prove no cross-series/future leakage | ✓ VERIFIED | `src/forecasting/features/build_features.py`: `add_lag_features` uses `groupby(group_cols)["sales"].shift(k)`; `add_rolling_features` computes `shift(1)` once then derives all rolling windows from that shifted series. End-to-end run produced `features.parquet` (730,500 rows x 18 cols, zero NaN in generated lag/rolling columns). `tests/test_build_features.py` contains dedicated passing tests for all 4 FEAT-03 properties (cross-series value-band isolation, lag_k == same-group value at t-k, NaN count == lag offset at group start, rolling excludes current/future day via hand-computed tolerance check) |
| 3 | A single chronological split function owns train/validation/holdout cutoffs and is the only place those cutoffs are defined | ✓ VERIFIED | `src/forecasting/features/split.py::train_val_holdout_split(df, cfg)` reads all 5 cutoffs exclusively from `Config`; `grep "2017-" src/` returns only a docstring comment in `schema.py` (no executable literal). `tests/test_split.py` (6 tests) proves partitions are pairwise-disjoint, cover the full sample range, and `train.max()==cfg.train_end`, holdout bounded by `cfg.holdout_start/end` |
| 4 | Code in the repo passes ruff lint/format checks automatically via a configured pre-commit hook | ✓ VERIFIED | `ruff check .` and `ruff format --check .` both exit 0 (13 files formatted, all checks passed). `.pre-commit-config.yaml` pins `astral-sh/ruff-pre-commit` at `v0.15.21` with `ruff-check` before `ruff-format`. `.git/hooks/pre-commit` exists (hook actually installed, not just declared). `pre-commit run --all-files` this session: both hooks Passed |

**Score:** 4/4 roadmap success criteria verified

### Plan-Level Must-Haves (merged from PLAN frontmatter, deduplicated against roadmap SCs above)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 5 | `ruff check .` / `ruff format --check .` exit 0 on the scaffolded repo | ✓ VERIFIED | Confirmed directly this session |
| 6 | `pre-commit run --all-files` runs ruff-check then ruff-format and passes | ✓ VERIFIED | Confirmed directly this session |
| 7 | `load_config()` returns a Config with the D-03 cutoff dates | ✓ VERIFIED | `config.yaml`/`config.py` inspected; `train_end=2017-06-30`, `holdout_end=2017-12-31`, `lag_days=[1,7,14,28,365]`, `rolling_windows=[7,28]` all match |
| 8 | kaggle.json, .kaggle/, data/raw/, data/interim/ gitignored from first commit | ✓ VERIFIED | `.gitignore` contains all 4 (plus `access_token`); `git check-ignore` confirms |
| 9 | One documented command fetches raw dataset to data/raw/ (gitignored) | ✓ VERIFIED | README §Setup step 4; `ingest.py::fetch()` |
| 10 | Running ingest when raw file exists skips re-download | ✓ VERIFIED | Spot-checked this session: `fetch(cfg)` with existing `data/raw/train.csv` returned immediately without re-download |
| 11 | Running ingest with missing credentials prints a clear, actionable error (not a stack trace) | ✓ VERIFIED | `ingest.py` `CREDENTIAL_HELP` message names both setup steps; `ingest()` Typer command catches `RuntimeError` and echoes the message + `typer.Exit(1)`, no raw traceback surfaces to the CLI user |
| 12 | README Setup documents one-time Kaggle auth + competition-rules acceptance | ✓ VERIFIED | README §Setup steps 2-3 |
| 13 | clean() validates raw CSV shape, coerces dtypes, returns schema-valid interim DataFrame | ✓ VERIFIED | `clean.py`: `RawSalesSchema.validate` → `pd.to_datetime` → `drop_duplicates` → `InterimSalesSchema.validate` |
| 14 | Interim contract is date:Timestamp, store:int, item:int, sales:int with strict column set | ✓ VERIFIED | `schema.py::InterimSalesSchema` — `strict=True`, `coerce=True`, `date: Series[pd.Timestamp]` |
| 15 | run() writes a typed interim parquet to config.yaml interim_path | ✓ VERIFIED | `clean.py::run()` writes via `to_parquet(engine="pyarrow")`; confirmed by end-to-end run producing `data/interim/sales_clean.parquet` |
| 16 | test_clean.py passes: valid data validates, malformed data raises SchemaError, dtypes coerced | ✓ VERIFIED | `tests/test_clean.py` — 4 tests, part of the 19 passing in the full suite |
| 17 | train_val_holdout_split() is the single cutoff owner — holdout Oct-Dec 2017, validation Jul-Sep 2017 | ✓ VERIFIED | Confirmed in `split.py` and `config.yaml` |
| 18 | build_features() computes calendar, lag, rolling per (store,item) group | ✓ VERIFIED | Confirmed in `build_features.py` and end-to-end run |
| 19 | Lag/rolling features computed on already-shifted series (shift>=1) within each group | ✓ VERIFIED | `add_rolling_features` computes `shift(1)` before `.rolling(w)`; lag `shift(k)` with k from config (all >=1 in current config, though not enforced — see Anti-Patterns WR-01) |
| 20 | Rows with any NaN lag/rolling feature dropped at end of feature stage | ✓ VERIFIED | `build_features()` — `df.dropna(subset=generated_cols)`; end-to-end run confirmed zero NaN in output |
| 21 | Feature matrix stays within calendar/lag/rolling families — no cross-series or global aggregate features | ✓ VERIFIED | `build_features.py` contains no `groupby(['store'])... transform` global aggregate or target-encoding code; grep confirms absence |

**Combined score:** 21/21 must-haves verified

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `pyproject.toml` | Package metadata, pinned deps, `[tool.ruff]`, `[tool.pytest.ini_options]` | ✓ VERIFIED | Contains `requires-python=">=3.12,<3.13"`, `pandas==3.0.3`, `[tool.ruff]`, `[tool.pytest.ini_options]` with `pythonpath=["src"]` |
| `src/forecasting/config.py` | Config dataclass + load_config | ✓ VERIFIED | Frozen dataclass with all 10 required fields; `load_config(path="config.yaml")` |
| `config.yaml` | paths, lag_days, rolling_windows, split cutoffs | ✓ VERIFIED | All 3 top-level keys present with correct values |
| `.pre-commit-config.yaml` | ruff-check then ruff-format, v0.15.21 | ✓ VERIFIED | Confirmed order and pin |
| `.gitignore` | Credential + raw/interim exclusion | ✓ VERIFIED | kaggle.json, access_token, .kaggle/, data/raw/, data/interim/ |
| `src/forecasting/data/ingest.py` | Kaggle fetch, skip-if-exists, credential UX | ✓ VERIFIED | `def fetch(cfg, force=False)`, kagglehub primary + kaggle CLI fallback, curated error message |
| `src/forecasting/data/schema.py` | RawSalesSchema + InterimSalesSchema | ✓ VERIFIED | Both `pa.DataFrameModel`, strict=True, bounds match real data (store 1-10, item 1-50) |
| `src/forecasting/data/clean.py` | clean() pure + run() I/O | ✓ VERIFIED | No I/O inside `clean()`; `run()` is the only I/O wrapper |
| `tests/test_clean.py` | Schema/coercion/dedup tests | ✓ VERIFIED | 4 tests, passing |
| `src/forecasting/features/split.py` | train_val_holdout_split | ✓ VERIFIED | Single cutoff owner, sourced only from Config |
| `src/forecasting/features/build_features.py` | calendar/lag/rolling builder | ✓ VERIFIED | All 3 feature families + `run()` I/O wrapper |
| `tests/conftest.py` | Synthetic multi-group fixture | ✓ VERIFIED | Two disjoint-valued series (100s/500s bands), 400 rows each |
| `tests/test_build_features.py` | FEAT-03 leakage tests | ✓ VERIFIED | 9 tests total (5 original + 4 leakage proofs + dropna guard) |
| `tests/test_split.py` | Split-partition correctness tests | ✓ VERIFIED | 6 tests total |

### Key Link Verification

| From | To | Via | Status | Details |
|------|-----|-----|--------|---------|
| `config.py` | `config.yaml` | `yaml.safe_load` + `date.fromisoformat` | ✓ WIRED | Confirmed by reading `load_config()` body |
| `ingest.py` | `config.yaml raw_path` | `load_config().raw_path` | ✓ WIRED | `ingest()` command calls `load_config()`, `fetch()` takes `cfg.raw_path` as dest |
| `clean.py` | `schema.py` | `RawSalesSchema.validate` / `InterimSalesSchema.validate` | ✓ WIRED | Both calls present and exercised by end-to-end run + unit tests |
| `clean.py` | `config.yaml interim_path` | `load_config().interim_path` | ✓ WIRED | `run(cfg)` writes to `cfg.interim_path` — confirmed by producing the actual file this session |
| `split.py` | `config.yaml` cutoffs | `cfg.train_end` / `validation_*` / `holdout_*` | ✓ WIRED | All 5 cutoff fields read from `cfg`, zero literals |
| `build_features.py` | `groupby(store,item).shift` | shift-before-rolling | ✓ WIRED | Confirmed by source read and end-to-end run producing zero-NaN output |
| `test_build_features.py` | `build_features.py` | `build_features(synthetic_sales_df, cfg)` | ✓ WIRED | Tests import and call the real function, not a mock |
| `test_split.py` | `split.py` | `train_val_holdout_split(df, cfg)` | ✓ WIRED | Same |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Full pipeline runs against real Kaggle data (not just synthetic fixtures) | `clean.run(cfg)` then `build_features.run(cfg)` against real 913K-row `data/raw/train.csv` | interim parquet written (2.2MB), features parquet written (730,500 rows x 18 cols, 0 NaN in generated cols) | ✓ PASS |
| `fetch()` skip-if-exists | `fetch(load_config())` with `data/raw/train.csv` already present | Returned immediately without re-download | ✓ PASS |
| Full test suite | `python -m pytest -q` | 19 passed | ✓ PASS |
| Lint/format | `ruff check .`, `ruff format --check .` | Both exit 0 | ✓ PASS |
| Pre-commit hook | `pre-commit run --all-files` | ruff-check Passed, ruff-format Passed | ✓ PASS |
| Git-ignore enforcement | `git check-ignore data/raw/train.csv`, `git check-ignore kaggle.json`, `git check-ignore data/processed/.gitkeep` | First two print the path (ignored); third prints nothing / exit 1 (tracked) | ✓ PASS |

(Test-artifacts generated during spot-checks — `data/interim/`, `data/processed/features.parquet` — were removed after verification to restore a clean working tree; `git status --porcelain` confirmed clean before and after.)

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| DATA-01 | 01-02 | Fetch Kaggle dataset via one documented command; credentials/raw data gitignored | ✓ SATISFIED | `ingest.py`, README §Setup, `.gitignore`; human checkpoint completed per 01-02-SUMMARY.md (real bounds recorded: 913,000 rows, store 1-10, item 1-50, 2013-01-01..2017-12-31) |
| DATA-02 | 01-03 | Cleaning stage validates schema and converts raw CSV to typed interim parquet | ✓ SATISFIED | `schema.py` + `clean.py`, verified end-to-end this session |
| FEAT-01 | 01-04 | Calendar, lag, rolling features per (store,item) group, shift-before-rolling | ✓ SATISFIED | `build_features.py`, verified end-to-end |
| FEAT-02 | 01-04 | Single chronological split function owns cutoffs | ✓ SATISFIED | `split.py` |
| FEAT-03 | 01-05 | Unit tests on synthetic fixtures prove no leakage | ✓ SATISFIED | `tests/test_build_features.py` — 4 dedicated leakage-proof tests, all passing |
| REPO-04 | 01-01 | ruff + pre-commit configured for lint/format | ✓ SATISFIED | `.pre-commit-config.yaml`, `[tool.ruff]`, hook installed and passing |

No orphaned requirements — REQUIREMENTS.md Phase 1 traceability lists exactly these 6 IDs, all claimed and satisfied.

### Anti-Patterns Found

No blocker-level anti-patterns (no debt markers: zero `TBD`/`FIXME`/`XXX`/`TODO`/`HACK`/`PLACEHOLDER` matches across all phase-modified files). A prior code review (`01-REVIEW.md`, 2026-07-17) found 0 critical issues and 4 warnings, all still open (advisory, not yet fixed) as of this verification. None of the 4 invalidate the phase's stated success criteria, but they are real, reproducible risks worth tracking:

| File | Pattern | Severity | Impact |
|------|---------|----------|--------|
| `src/forecasting/config.py` / `build_features.py` | `lag_days`/`rolling_windows` from config are never validated to be >= 1 | ⚠️ Warning | A future `config.yaml` edit to `lag: 0` or a negative lag would silently reintroduce same-row/future-row target leakage; only today's config values keep the pipeline leakage-safe |
| `src/forecasting/config.py` / `features/split.py` | Split cutoff ordering (`train_end < validation_start <= ... `) never validated | ⚠️ Warning | A misordered `config.yaml` edit (e.g., `validation_start` before `train_end`) would silently produce overlapping train/validation rows |
| `.gitignore` / `build_features.py::run()` | `data/processed/` is tracked; `run()` writes the full ~19MB feature matrix there | ⚠️ Warning | Reproduced this session: running the documented pipeline (`build_features.run(cfg)`) produces `data/processed/features.parquet` (19MB, 730,500 rows) which `git add .` would commit in full, contradicting CLAUDE.md's stated pattern of committing only small pre-aggregated artifacts |
| `tests/conftest.py`, `tests/test_build_features.py`, `tests/test_split.py` | Tests call `load_config()` (relative `"config.yaml"` path, real production values) rather than a test-owned fixed `Config` | ⚠️ Warning | Tests are coupled to today's `config.yaml` contents and to being invoked from the repo root; a legitimate future hyperparameter change would break tests unrelated to a code regression |

These are the same 4 warnings the code-review agent already surfaced (WR-01 through WR-04 in `01-REVIEW.md`) — carried into this report for visibility since they remain unresolved, not as new findings.

## Gaps Summary

No blocking gaps. All 4 roadmap success criteria and all 21 merged plan-level must-haves are verified against the actual codebase (not just SUMMARY.md claims) — code was read directly, the full pipeline was executed end-to-end against the real 913,000-row Kaggle dataset (not just synthetic fixtures), the 19-test suite was run and passed, and ruff/pre-commit were run and passed. The 4 open code-review warnings (config-value validation gaps, git-tracked processed-data bloat risk, test/config coupling) do not block the phase goal as stated but are recommended for backlog follow-up before Phase 2+ builds further on this foundation, particularly WR-03 (processed-data bloat) since the risk becomes concrete the moment someone runs `git add .` after a pipeline run.

---

_Verified: 2026-07-16T22:30:00Z_
_Verifier: Claude (gsd-verifier)_
