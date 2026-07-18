"""Tests for the seasonal-naive baseline (MODL-01).

Proves lag_364 preserves weekday alignment (unlike a naive lag_365 shift,
which crosses leap days) and that every (store, item) series has full
lag_7/lag_364 coverage across the validation/holdout date range.
"""

from __future__ import annotations

import pandas as pd

from forecasting.models.baseline import compute_baseline_lags, predict_baseline

# 2013-01-01 through 2017-12-31 inclusive (1826 days) mirrors the real
# dataset's date range, so lag_364 has real history by mid-2017 and the
# coverage test can assert zero NaN across the actual validation/holdout
# window without depending on config.yaml's split dates.
N_DAYS = 1826


def _dense_multi_year_df() -> pd.DataFrame:
    """Two (store, item) series, dense daily rows, deterministic ramp
    values so lag lookups have exact, trivially-checkable expected values.
    """
    dates = pd.date_range("2013-01-01", periods=N_DAYS, freq="D")
    rows = []
    for store, item, base in [(1, 1, 100), (2, 5, 500)]:
        for i, d in enumerate(dates):
            rows.append({"date": d, "store": store, "item": item, "sales": base + i})
    return pd.DataFrame(rows)


def test_lag_364_preserves_weekday_alignment_unlike_lag_365():
    df = _dense_multi_year_df()
    out = compute_baseline_lags(df)
    group = out[(out["store"] == 1) & (out["item"] == 1)].sort_values("date").reset_index(drop=True)

    target_date = pd.Timestamp("2017-03-01")  # Wednesday
    row = group[group["date"] == target_date].iloc[0]

    row_364_ago = group[group["date"] == target_date - pd.Timedelta(days=364)].iloc[0]
    row_365_ago = group[group["date"] == target_date - pd.Timedelta(days=365)].iloc[0]

    # 364 = 52 * 7: always the same weekday one year prior.
    assert target_date.dayofweek == row_364_ago["date"].dayofweek
    # A naive 365-day shift crosses the 2016 leap day and lands one weekday off.
    assert target_date.dayofweek != row_365_ago["date"].dayofweek

    assert row["lag_364"] == row_364_ago["sales"]
    assert row["lag_364"] != row_365_ago["sales"]


def test_full_series_coverage_zero_nan_in_validation_holdout_range():
    df = _dense_multi_year_df()
    out = compute_baseline_lags(df)
    coverage_window = out[out["date"] >= pd.Timestamp("2017-07-01")]

    assert not coverage_window.empty
    for _keys, group in coverage_window.groupby(["store", "item"]):
        assert group["lag_7"].isna().sum() == 0
        assert group["lag_364"].isna().sum() == 0


def test_predict_baseline_output_schema():
    df = _dense_multi_year_df()
    out = predict_baseline(df)
    expected_cols = {"date", "store", "item", "sales", "lag_7", "lag_364"}
    assert expected_cols.issubset(set(out.columns))
