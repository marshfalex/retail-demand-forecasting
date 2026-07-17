"""Shared pytest fixtures for the feature-engineering test suite (FEAT-03).

Provides a deterministic, multi-`(store, item)` synthetic dataset with
disjoint sales value ranges so cross-series leakage is detectable by value
band alone, plus a `Config` fixture and a dropna-free variant of the feature
pipeline for inspecting NaN counts at each group's start.
"""

from __future__ import annotations

import pandas as pd
import pytest

from forecasting.config import Config, load_config
from forecasting.features.build_features import (
    GROUP_COLS,
    add_calendar_features,
    add_lag_features,
    add_rolling_features,
)

N_ROWS_PER_SERIES = 400
N_ROWS_PER_LONG_SERIES = 800


@pytest.fixture
def synthetic_sales_df() -> pd.DataFrame:
    """Two `(store, item)` series with deterministic, disjoint sales bands.

    - (store=1, item=1): sales in the 100s band (100..499)
    - (store=2, item=5): sales in the 500s band (500..899)

    400 consecutive daily rows per series fully exercises `lag_28` and gives
    `lag_365` some defined values near the end of each series. Values are
    linear ramps (`base + i`), no randomness, so exact expected values are
    trivially reproducible in assertions.
    """
    dates = pd.date_range("2013-01-01", periods=N_ROWS_PER_SERIES, freq="D")
    rows = []
    for store, item, base in [(1, 1, 100), (2, 5, 500)]:
        for i, d in enumerate(dates):
            rows.append({"date": d, "store": store, "item": item, "sales": base + i})
    return pd.DataFrame(rows)


@pytest.fixture
def synthetic_sales_long_df() -> pd.DataFrame:
    """Two `(store, item)` series with >= 730 consecutive daily rows each.

    Long enough (800 rows/series) that `lag_364` is non-NaN mid-series and a
    small `TimeSeriesSplit` yields multiple folds — needed by Phase 2's
    baseline/XGBoost/CV tests (Wave 2). Same deterministic-ramp, disjoint-
    value-band construction as `synthetic_sales_df`, just longer.

    - (store=1, item=1): sales in the 100s band (100..899)
    - (store=2, item=5): sales in the 500s band (500..1299)
    """
    dates = pd.date_range("2013-01-01", periods=N_ROWS_PER_LONG_SERIES, freq="D")
    rows = []
    for store, item, base in [(1, 1, 100), (2, 5, 500)]:
        for i, d in enumerate(dates):
            rows.append({"date": d, "store": store, "item": item, "sales": base + i})
    return pd.DataFrame(rows)


@pytest.fixture
def test_config() -> Config:
    """The project's real `Config`, loaded from `config.yaml`."""
    return load_config()


def build_features_no_dropna(df: pd.DataFrame, cfg: Config) -> pd.DataFrame:
    """Run the same calendar/lag/rolling stages as `build_features` but
    without the final dropna, so NaN counts at each group's start remain
    inspectable (D-07's dropna is deliberately skipped here for testing).
    """
    df = df.sort_values(["store", "item", "date"]).reset_index(drop=True)
    df = add_calendar_features(df)
    df = add_lag_features(df, GROUP_COLS, cfg.lag_days)
    df = add_rolling_features(df, GROUP_COLS, cfg.rolling_windows)
    return df
