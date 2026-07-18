"""Seasonal-naive baseline (MODL-01).

`baseline.py` is the only owner of the seasonal-naive forecast: a
same-weekday-last-week lookup (`lag_7`, the headline baseline per
CONTEXT.md D-04) and a same-weekday-last-year lookup (`lag_364`, the
secondary baseline). Both lags are computed on interim (pre-dropna) data
via Phase 1's already leakage-tested `add_lag_features`, and this module
never mutates `config.yaml`'s locked `lag_days` family and never reuses
`lag_365` for the yearly lookback — `lag_365` crosses leap days and
silently breaks weekday alignment, which is the entire point of a
same-weekday-last-year baseline.
"""

from __future__ import annotations

import json

import pandas as pd

from forecasting.config import Config
from forecasting.features.build_features import GROUP_COLS, add_lag_features

BASELINE_LAGS = [7, 364]
HEADLINE_BASELINE = "lag_7"
SECONDARY_BASELINE = "lag_364"


def compute_baseline_lags(interim_df: pd.DataFrame) -> pd.DataFrame:
    """Compute lag_7 and lag_364 on interim (pre-dropna) data.

    Sorts by (store, item, date) and reuses `add_lag_features` — the same
    leakage-tested helper Phase 1's feature matrix uses — so the yearly
    lookback preserves weekday alignment (364 = 52 * 7 days) instead of
    reusing `lag_365`.
    """
    df = interim_df.sort_values(["store", "item", "date"]).reset_index(drop=True)
    return add_lag_features(df, GROUP_COLS, lags=BASELINE_LAGS)


def predict_baseline(interim_df: pd.DataFrame) -> pd.DataFrame:
    """Return a tidy frame of seasonal-naive forecasts.

    The lag columns ARE the forecasts: `lag_7` is the headline
    (same-weekday-last-week) prediction, `lag_364` is the secondary
    (same-weekday-last-year) prediction.
    """
    out = compute_baseline_lags(interim_df)
    return out[["date", "store", "item", "sales", "lag_7", "lag_364"]]


def run(cfg: Config) -> None:
    """Read `cfg.interim_path`, compute the baseline, and record its
    definition to `cfg.models_dir / baseline_params.json`.
    """
    df = pd.read_parquet(cfg.interim_path)
    compute_baseline_lags(df)  # validates the baseline computes cleanly

    cfg.models_dir.mkdir(parents=True, exist_ok=True)
    params = {
        "headline_baseline": HEADLINE_BASELINE,
        "secondary_baseline": SECONDARY_BASELINE,
        "lags": BASELINE_LAGS,
    }
    with (cfg.models_dir / "baseline_params.json").open("w") as f:
        json.dump(params, f, indent=2)
