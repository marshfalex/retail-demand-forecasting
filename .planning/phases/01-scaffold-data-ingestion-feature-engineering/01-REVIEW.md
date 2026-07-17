---
phase: 01-scaffold-data-ingestion-feature-engineering
reviewed: 2026-07-17T03:21:39Z
depth: standard
files_reviewed: 19
files_reviewed_list:
  - .gitignore
  - .pre-commit-config.yaml
  - README.md
  - config.yaml
  - pyproject.toml
  - requirements.txt
  - src/forecasting/__init__.py
  - src/forecasting/config.py
  - src/forecasting/data/__init__.py
  - src/forecasting/data/clean.py
  - src/forecasting/data/ingest.py
  - src/forecasting/data/schema.py
  - src/forecasting/features/__init__.py
  - src/forecasting/features/build_features.py
  - src/forecasting/features/split.py
  - tests/conftest.py
  - tests/test_build_features.py
  - tests/test_clean.py
  - tests/test_split.py
findings:
  critical: 0
  warning: 4
  info: 7
  total: 11
status: issues_found
---

# Phase 01: Code Review Report

**Reviewed:** 2026-07-17T03:21:39Z
**Depth:** standard
**Files Reviewed:** 19
**Status:** issues_found

## Narrative Findings (AI reviewer)

## Summary

Reviewed the full Phase 01 scaffold: config loader, Kaggle ingestion, pandera schemas, cleaning, feature engineering, chronological split, and the 19-test suite. The core invariants hold as implemented:

- **FEAT-03 (no same-row/future-row target use):** Verified by tracing `add_lag_features` (`shift(k)` per group) and `add_rolling_features` (`shift(1)` before `rolling(w)` per group). With the current `config.yaml` (all lags >= 1), no feature at row t reads `sales` at row t or later. Cross-group leakage is prevented by per-`(store, item)` groupby, and the test suite genuinely proves this with disjoint value bands.
- **FEAT-02 (cutoffs from Config only):** Verified by grep — the only date literal under `src/` is a docstring comment in `schema.py`. `split.py` reads every cutoff from `Config`.
- **Credential/raw-data hygiene:** `.gitignore` covers `kaggle.json`, `access_token`, `.kaggle/`, `data/raw/`, `data/interim/`. `ingest.py` never logs credential values, uses fixed-list `subprocess.run` args (no injection surface), and the curated error path works.

However, the invariants are enforced by convention and current config values, not by code: nothing validates that lags are >= 1 or that split windows are ordered/disjoint, so a one-line `config.yaml` edit silently reintroduces the exact leakage classes this phase was built to prevent. Those two guardrail gaps are the most important findings. Additionally, the tracked `data/processed/` directory will commit the full ~900k-row feature matrix to git, and the test suite is coupled to the production `config.yaml` (values hardcoded in assertions that only hold for today's config), which is a test-reliability defect. Convention rule packs (JS/TS) ran and skipped gracefully — no findings (Python codebase, no applicable pack).

No Critical issues found: no security vulnerabilities, no incorrect behavior under the current configuration, no data-loss paths.

## Warnings

### WR-01: Lag values from config are not validated — `lag: 0` or negative lag silently violates FEAT-03

**File:** `src/forecasting/features/build_features.py:32-39` (also `src/forecasting/config.py:36`)
**Issue:** The docstring of `add_lag_features` states "All lags must be >= 1" but nothing enforces it. `lag_days` flows unvalidated from `config.yaml` through `load_config` into `groupby(...)["sales"].shift(k)`. `shift(0)` copies the same-row target into a feature column, and a negative lag (`shift(-k)`) copies **future** target values — both are exactly the FEAT-03 leakage this phase exists to prevent, and both would pass every current test silently because tests only exercise the current config values. The project's core anti-leakage invariant is protected only by the current contents of a user-editable YAML file.
**Fix:** Enforce the documented contract where the values enter the system (and/or at point of use):
```python
# in load_config(), after parsing:
lag_days = raw["features"]["lag_days"]
if any(k < 1 for k in lag_days):
    raise ValueError(f"features.lag_days must all be >= 1, got {lag_days}")
rolling_windows = raw["features"]["rolling_windows"]
if any(w < 1 for w in rolling_windows):
    raise ValueError(f"features.rolling_windows must all be >= 1, got {rolling_windows}")
```
and defensively in `add_lag_features`:
```python
if any(k < 1 for k in lags):
    raise ValueError(f"lags must be >= 1 to prevent target leakage, got {lags}")
```
Add a test asserting `load_config`/`add_lag_features` rejects `lag=0`.

### WR-02: Split window ordering/disjointness is never validated — a config edit can silently overlap train and validation

**File:** `src/forecasting/config.py:38-42` (also `src/forecasting/features/split.py:16-36`)
**Issue:** `train_val_holdout_split` guarantees disjoint partitions only if `train_end < validation_start <= validation_end < holdout_start <= holdout_end` — but neither `load_config` nor `split.py` checks this ordering. Setting `validation_start: "2017-06-01"` in `config.yaml` (before `train_end: "2017-06-30"`) would make June 2017 rows appear in **both** train and validation, silently inflating validation metrics (temporal leakage at evaluation time). The disjointness tests in `tests/test_split.py` pass only because the shipped config happens to be ordered correctly; they would not catch a bad edit until someone re-runs the suite, and even then only via indirect failure. Also unvalidated: a gap between windows silently drops rows (acceptable, but currently undocumented behavior).
**Fix:** Validate ordering once, in `load_config` (the declared "only place config values are parsed"):
```python
if not (cfg.train_end < cfg.validation_start <= cfg.validation_end
        < cfg.holdout_start <= cfg.holdout_end):
    raise ValueError(
        "split cutoffs must satisfy train_end < validation_start <= "
        "validation_end < holdout_start <= holdout_end"
    )
```
(Construct the `Config` first, then validate, then return.)

### WR-03: `data/processed/` is git-tracked and will receive the full ~900k-row feature matrix

**File:** `.gitignore:6-8` (also `src/forecasting/features/build_features.py:84-85`)
**Issue:** `.gitignore` deliberately tracks `data/processed/` (a `.gitkeep` is already committed), and `build_features.run()` writes `features.parquet` there — the **full** feature matrix (913,000 raw rows minus lag-365 dropna ≈ 730k rows x ~18 columns). That parquet will plausibly be tens of MB and will be committed on the next `git add .`, bloating a portfolio repo that recruiters clone and risking GitHub's file-size warnings. The project's stated deployment pattern (CLAUDE.md) is to commit only a *small pre-aggregated/pre-filtered* parquet for the dashboard, not the full training matrix.
**Fix:** Either gitignore the heavy artifact specifically while keeping the directory tracked:
```gitignore
data/processed/features.parquet
```
or ignore `data/processed/` entirely and carve out only the future small dashboard artifact (e.g., `!data/processed/predictions.parquet`). Decide now, before the first pipeline run commits the file.

### WR-04: Test suite is coupled to the production `config.yaml` via `load_config()` with hardcoded expectations

**File:** `tests/conftest.py:45-48`, `tests/test_build_features.py:17-31,85-90`, `tests/test_split.py` (all tests)
**Issue:** Every test loads the real `config.yaml` (`load_config()` with its relative default path) but then asserts against **hardcoded** values derived from today's config: expected columns `lag_1/7/14/28/365`, NaN counts of exactly `28` and `365`, `rolling_mean_7/28`. This creates two reliability defects: (1) any legitimate hyperparameter change to `config.yaml` (e.g., dropping `lag_365` in Phase 2 tuning) breaks the entire feature test suite even though the code under test is still correct — and worse, tests could silently weaken (e.g., `expected.issubset(...)` at `test_build_features.py:31` still passes if config *adds* lags that are broken); (2) `load_config()`'s relative `"config.yaml"` path makes all 19 tests dependent on pytest being invoked from the repo root — `pytest` run from any other cwd fails with `FileNotFoundError` unrelated to the code under test.
**Fix:** Construct a fixed, test-owned `Config` in `conftest.py` and use it everywhere instead of `load_config()`:
```python
@pytest.fixture
def test_config() -> Config:
    return Config(
        raw_path=Path("data/raw/train.csv"),
        interim_path=Path("data/interim/sales_clean.parquet"),
        processed_dir=Path("data/processed"),
        lag_days=[1, 7, 14, 28, 365],
        rolling_windows=[7, 28],
        train_end=date(2017, 6, 30),
        validation_start=date(2017, 7, 1),
        validation_end=date(2017, 9, 30),
        holdout_start=date(2017, 10, 1),
        holdout_end=date(2017, 12, 31),
    )
```
Keep at most one dedicated test that `load_config()` parses the real `config.yaml` (using an absolute path anchored to the test file, e.g., `Path(__file__).parent.parent / "config.yaml"`).

## Info

### IN-01: CLI logging is never configured — `logger.info` messages are invisible to users

**File:** `src/forecasting/data/ingest.py:21,91,97-101,109-120`
**Issue:** `ingest.py` uses `logging.getLogger(__name__)` at INFO level for the "skipping download", "kagglehub not installed", and "falling back" messages, but the `ingest` Typer command never calls `logging.basicConfig`. With Python's default root-logger level (WARNING) and no handler, all of these messages are silently swallowed — the README's promise that the command "skips the download ... and prints a clear ... message" is only half true (the final `typer.echo` works; the skip/fallback narration does not).
**Fix:** Add `logging.basicConfig(level=logging.INFO, format="%(message)s")` at the top of the `ingest()` command, or use `typer.echo` for user-facing progress messages and reserve `logger` for library use.

### IN-02: kagglehub-internal `ImportError` is misreported as "kagglehub not installed"

**File:** `src/forecasting/data/ingest.py:94-97`
**Issue:** `except ImportError` around the whole kagglehub call path catches not just a missing `kagglehub` package but any `ImportError` raised *inside* kagglehub (e.g., a broken transitive dependency), logging the misleading "kagglehub not installed". The fallback still runs, so behavior is correct — only the diagnostic is wrong.
**Fix:** Move `import kagglehub` to the top of `fetch` (or wrap only the import statement) so `ImportError` from the import is distinguishable from failures during download.

### IN-03: `zf.extractall(dest.parent)` extracts every competition file into `data/raw/`

**File:** `src/forecasting/data/ingest.py:66-70`
**Issue:** The kaggle-CLI path extracts the entire competition zip (`train.csv`, `test.csv`, `sample_submission.csv`) into `data/raw/`, leaving unused files behind. Harmless (directory is gitignored; Python 3.12's `zipfile` sanitizes `..` members so no zip-slip risk), but untidy and slightly misleading about what the pipeline depends on.
**Fix:** Extract only the needed member: `zf.extract("train.csv", dest.parent)` (with a fallback to `rglob` if the archive nests it).

### IN-04: `drop_duplicates` keeps an arbitrary row when duplicate keys disagree on `sales`

**File:** `src/forecasting/data/clean.py:24`
**Issue:** `drop_duplicates(subset=["date", "store", "item"])` silently keeps the first occurrence. If the raw data ever contained two rows with the same key but *different* `sales` values, one would be silently discarded with no signal — a data-quality decision that should at least be visible. (The verified real dataset has no such conflicts, so this is latent.)
**Fix:** Either assert no conflicting duplicates exist (`df.groupby(["date","store","item"])["sales"].nunique().le(1).all()`) before deduping, or log the number of rows dropped.

### IN-05: Duplicated test fixtures and duplicated assertions across the suite

**File:** `tests/test_build_features.py:10-14,34-48,106-113`, `tests/test_split.py:37-46,59-69`
**Issue:** `_sample_df()` in `test_build_features.py` is a near-exact duplicate of the `synthetic_sales_df` fixture in `conftest.py` (same dates, same stores/items, same value bands). `test_build_features_drops_rows_with_incomplete_lag_or_rolling` and `test_build_features_generated_columns_have_no_nan_after_dropna` assert the same property; `test_train_val_holdout_split_partitions_are_disjoint` and `test_partitions_are_disjoint` likewise overlap. Duplication means future changes must be applied in two places or the suite drifts.
**Fix:** Delete `_sample_df()` and use the `synthetic_sales_df` fixture throughout; keep one disjointness test (the index-based `test_partitions_are_disjoint` is the stronger of the two) and one post-dropna NaN test (the config-derived column list version is stronger than the hardcoded list).

### IN-06: Fixture named `test_config` collides with pytest's test-name convention

**File:** `tests/conftest.py:45-48`
**Issue:** Naming a fixture `test_config` is confusing — the `test_` prefix signals "collected test" to readers and tooling, and requesting it as a parameter reads ambiguously. pytest handles it correctly (fixtures are excluded from collection), but it is a naming trap.
**Fix:** Rename to `config` or `cfg` (and update the six tests that request it).

### IN-07: `requirements.txt` duplicates `pyproject.toml` dependencies with no sync mechanism; README has empty stub sections

**File:** `requirements.txt:1-7`, `pyproject.toml:10-18`, `README.md:25-27`
**Issue:** The seven runtime pins are maintained in two files by hand; a future version bump applied to only one (e.g., for Streamlit Cloud, which reads `requirements.txt`) would make local/CI and deployed environments diverge — exactly the class of bug the exact-pin strategy exists to prevent. Separately, `## Reproduce` and `## Methodology` in README are empty headings, which looks unfinished in a recruiter-facing repo (acceptable as a Phase 01 placeholder, flagging so it is not forgotten).
**Fix:** Make one file authoritative — e.g., `requirements.txt` containing only `-e .` (or generate it from `pyproject.toml` in CI) — and fill or remove the empty README headings before the repo goes public.

---

_Reviewed: 2026-07-17T03:21:39Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
