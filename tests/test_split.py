"""Tests for the single chronological split owner (FEAT-02)."""

import pandas as pd

from forecasting.config import Config, load_config
from forecasting.features.split import train_val_holdout_split


def _sample_df(cfg: Config) -> pd.DataFrame:
    """Daily dates spanning a narrow window around train_end/holdout_start."""
    start = pd.Timestamp(cfg.train_end) - pd.Timedelta(days=5)
    end = pd.Timestamp(cfg.holdout_start) + pd.Timedelta(days=4)
    dates = pd.date_range(start, end, freq="D")
    return pd.DataFrame({"date": dates, "store": 1, "item": 1, "sales": range(len(dates))})


def _full_range_df(cfg: Config) -> pd.DataFrame:
    """Daily dates spanning train_end through holdout_end (full split coverage,
    with no gaps since validation/holdout start the day after the prior
    cutoff ends)."""
    start = pd.Timestamp(cfg.train_end) - pd.Timedelta(days=30)
    end = pd.Timestamp(cfg.holdout_end)
    dates = pd.date_range(start, end, freq="D")
    return pd.DataFrame({"date": dates, "store": 1, "item": 1, "sales": range(len(dates))})


def test_train_val_holdout_split_partitions_by_cutoff():
    cfg = load_config()
    df = _sample_df(cfg)
    train, validation, holdout = train_val_holdout_split(df, cfg)
    assert train["date"].max() <= pd.Timestamp(cfg.train_end)
    assert validation["date"].min() >= pd.Timestamp(cfg.validation_start)
    assert validation["date"].max() <= pd.Timestamp(cfg.validation_end)
    assert holdout["date"].min() >= pd.Timestamp(cfg.holdout_start)


def test_train_val_holdout_split_partitions_are_disjoint():
    cfg = load_config()
    df = _sample_df(cfg)
    train, validation, holdout = train_val_holdout_split(df, cfg)
    train_dates = set(train["date"])
    val_dates = set(validation["date"])
    holdout_dates = set(holdout["date"])
    assert train_dates.isdisjoint(val_dates)
    assert train_dates.isdisjoint(holdout_dates)
    assert val_dates.isdisjoint(holdout_dates)


def test_train_val_holdout_split_covers_all_rows_in_sample_range():
    cfg = load_config()
    df = _sample_df(cfg)
    train, validation, holdout = train_val_holdout_split(df, cfg)
    assert len(train) + len(validation) + len(holdout) == len(df)


# --- FEAT-02 verification: disjointness and cutoff correctness --------------


def test_partitions_are_disjoint():
    cfg = load_config()
    df = _full_range_df(cfg)
    train, validation, holdout = train_val_holdout_split(df, cfg)
    train_idx = set(train.index)
    val_idx = set(validation.index)
    holdout_idx = set(holdout.index)
    assert train_idx.isdisjoint(val_idx)
    assert train_idx.isdisjoint(holdout_idx)
    assert val_idx.isdisjoint(holdout_idx)
    assert train_idx | val_idx | holdout_idx == set(df.index)


def test_train_ends_at_cutoff():
    cfg = load_config()
    df = _full_range_df(cfg)
    train, _validation, _holdout = train_val_holdout_split(df, cfg)
    assert train["date"].max() == pd.Timestamp(cfg.train_end)
    assert (train["date"] <= pd.Timestamp(cfg.train_end)).all()


def test_holdout_matches_config_window():
    cfg = load_config()
    df = _full_range_df(cfg)
    _train, _validation, holdout = train_val_holdout_split(df, cfg)
    assert (holdout["date"] >= pd.Timestamp(cfg.holdout_start)).all()
    assert (holdout["date"] <= pd.Timestamp(cfg.holdout_end)).all()
