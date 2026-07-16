"""Tests for calendar/lag/rolling feature construction (FEAT-01, FEAT-03)."""

import pandas as pd
from conftest import build_features_no_dropna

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


# --- FEAT-03 leakage proofs on the shared synthetic fixture -----------------


def test_lag_features_do_not_cross_series(synthetic_sales_df, test_config):
    out = build_features(synthetic_sales_df, test_config)
    s1 = out[(out["store"] == 1) & (out["item"] == 1)]
    s2 = out[(out["store"] == 2) & (out["item"] == 5)]
    assert s1["lag_1"].dropna().between(100, 499).all()
    assert s2["lag_1"].dropna().between(500, 899).all()


def test_lag_k_equals_same_group_value_at_t_minus_k(synthetic_sales_df, test_config):
    out = build_features(synthetic_sales_df, test_config)
    g = out[(out["store"] == 1) & (out["item"] == 1)].sort_values("date").reset_index(drop=True)
    assert (g["lag_7"].iloc[10:] == g["sales"].shift(7).iloc[10:]).all()
    assert g["lag_7"].iloc[10] == g["sales"].iloc[3]


def test_nan_count_aligns_with_group_start(synthetic_sales_df, test_config):
    out = build_features_no_dropna(synthetic_sales_df, test_config)
    for store, item in [(1, 1), (2, 5)]:
        g = out[(out["store"] == store) & (out["item"] == item)]
        assert g["lag_28"].isna().sum() == 28
        assert g["lag_365"].isna().sum() == 365


def test_rolling_never_includes_current_or_future_day(synthetic_sales_df, test_config):
    out = build_features(synthetic_sales_df, test_config)
    g = out[(out["store"] == 1) & (out["item"] == 1)].sort_values("date").reset_index(drop=True)
    # rolling_mean_7 at row 10 must equal the mean of the 7 strictly-prior
    # sales values (rows 3..9), never including row 10's own sales.
    row = g.iloc[10]
    expected_mean = g["sales"].iloc[3:10].mean()
    expected_std = g["sales"].iloc[3:10].std()
    assert abs(row["rolling_mean_7"] - expected_mean) < 1e-9
    assert abs(row["rolling_std_7"] - expected_std) < 1e-9
    assert row["sales"] not in g["sales"].iloc[3:10].to_numpy()


def test_build_features_generated_columns_have_no_nan_after_dropna(synthetic_sales_df, test_config):
    out = build_features(synthetic_sales_df, test_config)
    generated_cols = (
        [f"lag_{k}" for k in test_config.lag_days]
        + [f"rolling_mean_{w}" for w in test_config.rolling_windows]
        + [f"rolling_std_{w}" for w in test_config.rolling_windows]
    )
    assert out[generated_cols].isna().sum().sum() == 0
