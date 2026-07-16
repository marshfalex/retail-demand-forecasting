"""Tests for calendar/lag/rolling feature construction (FEAT-01)."""

import pandas as pd

from forecasting.config import load_config
from forecasting.features.build_features import build_features


def _sample_df() -> pd.DataFrame:
    dates = pd.date_range("2013-01-01", periods=400, freq="D")
    df1 = pd.DataFrame({"date": dates, "store": 1, "item": 1, "sales": range(400)})
    df2 = pd.DataFrame({"date": dates, "store": 2, "item": 5, "sales": range(500, 900)})
    return pd.concat([df1, df2], ignore_index=True)


def test_build_features_generates_expected_columns():
    cfg = load_config()
    out = build_features(_sample_df(), cfg)
    expected = {
        "lag_1",
        "lag_7",
        "lag_14",
        "lag_28",
        "lag_365",
        "rolling_mean_7",
        "rolling_std_7",
        "rolling_mean_28",
        "rolling_std_28",
    }
    assert expected.issubset(set(out.columns))


def test_build_features_drops_rows_with_incomplete_lag_or_rolling():
    cfg = load_config()
    out = build_features(_sample_df(), cfg)
    generated_cols = [
        "lag_1",
        "lag_7",
        "lag_14",
        "lag_28",
        "lag_365",
        "rolling_mean_7",
        "rolling_std_7",
        "rolling_mean_28",
        "rolling_std_28",
    ]
    assert out[generated_cols].isna().sum().sum() == 0


def test_build_features_lag_1_matches_prior_row_within_group():
    cfg = load_config()
    out = build_features(_sample_df(), cfg)
    group = out[(out["store"] == 1) & (out["item"] == 1)].sort_values("date")
    # sales for store=1,item=1 is a simple range, so lag_1 == sales - 1 always
    assert (group["lag_1"] == group["sales"] - 1).all()


def test_build_features_no_cross_group_leakage():
    cfg = load_config()
    out = build_features(_sample_df(), cfg)
    # store=2,item=5 sales start at 500; lag_1 must never come from store=1 group (which is < 400)
    group2 = out[(out["store"] == 2) & (out["item"] == 5)]
    assert (group2["lag_1"] >= 500).all()
