"""Tests for the single chronological split owner (FEAT-02)."""

import pandas as pd
from forecasting.features.split import train_val_holdout_split

from forecasting.config import load_config


def _sample_df() -> pd.DataFrame:
    dates = pd.date_range("2017-06-25", "2017-10-05", freq="D")
    return pd.DataFrame({"date": dates, "store": 1, "item": 1, "sales": range(len(dates))})


def test_train_val_holdout_split_partitions_by_cutoff():
    cfg = load_config()
    df = _sample_df()
    train, validation, holdout = train_val_holdout_split(df, cfg)
    assert train["date"].max() <= pd.Timestamp(cfg.train_end)
    assert validation["date"].min() >= pd.Timestamp(cfg.validation_start)
    assert validation["date"].max() <= pd.Timestamp(cfg.validation_end)
    assert holdout["date"].min() >= pd.Timestamp(cfg.holdout_start)


def test_train_val_holdout_split_partitions_are_disjoint():
    cfg = load_config()
    df = _sample_df()
    train, validation, holdout = train_val_holdout_split(df, cfg)
    train_dates = set(train["date"])
    val_dates = set(validation["date"])
    holdout_dates = set(holdout["date"])
    assert train_dates.isdisjoint(val_dates)
    assert train_dates.isdisjoint(holdout_dates)
    assert val_dates.isdisjoint(holdout_dates)


def test_train_val_holdout_split_covers_all_rows_in_sample_range():
    cfg = load_config()
    df = _sample_df()
    train, validation, holdout = train_val_holdout_split(df, cfg)
    assert len(train) + len(validation) + len(holdout) == len(df)
