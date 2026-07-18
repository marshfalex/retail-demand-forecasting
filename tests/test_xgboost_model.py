"""Tests for XGBoost training and native serialization helpers (MODL-02, MODL-04)."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd
import pytest
from forecasting.models.xgboost_model import (
    ITEM_DTYPE,
    STORE_DTYPE,
    load_xgboost,
    make_cv,
    prepare_categorical,
    save_xgboost,
    train_xgboost,
)
from sklearn.model_selection import TimeSeriesSplit

from forecasting.config import load_config


def _dense_panel(n_dates: int, n_series: int) -> pd.DataFrame:
    """A dense (store, item, date) panel: `n_series` series x `n_dates` dates,
    each with deterministic sales plus a couple of numeric feature columns.
    """
    dates = pd.date_range("2013-01-01", periods=n_dates, freq="D")
    rows = []
    for s in range(1, n_series + 1):
        for i, d in enumerate(dates):
            rows.append(
                {
                    "date": d,
                    "store": s,
                    "item": s,
                    "sales": 100 + i,
                    "lag_1": 100 + i - 1,
                    "dayofweek": d.dayofweek,
                }
            )
    return pd.DataFrame(rows)


@pytest.fixture
def small_cfg():
    """Real config with small-CV/tuning overrides for a fast, deterministic suite."""
    cfg = load_config()
    return replace(
        cfg,
        cv_n_splits=2,
        cv_test_window_days=2,
        model_n_iter=2,
        model_param_distributions={
            "max_depth": [2],
            "learning_rate": [0.3],
            "subsample": [1.0],
            "colsample_bytree": [1.0],
            "n_estimators": [10],
        },
    )


def test_prepare_categorical_restores_dtype_after_parquet_roundtrip(tmp_path):
    df = _dense_panel(n_dates=5, n_series=2)
    df["store"] = df["store"].astype(STORE_DTYPE)
    df["item"] = df["item"].astype(ITEM_DTYPE)

    path = tmp_path / "sample.parquet"
    df.to_parquet(path, index=False)
    reloaded = pd.read_parquet(path)

    # parquet round-trip silently downcasts category -> int64 (RESEARCH Pitfall 2)
    assert reloaded["store"].dtype != "category"

    prepared = prepare_categorical(reloaded)
    assert isinstance(prepared["store"].dtype, pd.CategoricalDtype)
    assert isinstance(prepared["item"].dtype, pd.CategoricalDtype)
    assert prepared["store"].dtype == STORE_DTYPE
    assert prepared["item"].dtype == ITEM_DTYPE


def test_make_cv_yields_expected_fold_count_and_equal_test_windows(small_cfg):
    df = _dense_panel(n_dates=20, n_series=2).sort_values("date").reset_index(drop=True)
    cv = make_cv(df, small_cfg)
    assert isinstance(cv, TimeSeriesSplit)

    folds = list(cv.split(df))
    assert len(folds) == small_cfg.cv_n_splits
    rows_per_date = int(df.groupby("date").size().iloc[0])
    expected_test_size = small_cfg.cv_test_window_days * rows_per_date
    for _train_idx, test_idx in folds:
        assert len(test_idx) == expected_test_size


def test_make_cv_rejects_sparse_panel(small_cfg):
    df = _dense_panel(n_dates=20, n_series=2).sort_values("date").reset_index(drop=True)
    sparse = df.drop(df.index[3])  # break density on one date
    with pytest.raises(AssertionError):
        make_cv(sparse, small_cfg)


def test_train_xgboost_with_fixed_eval_set_completes_without_valueerror(small_cfg):
    pool = _dense_panel(n_dates=30, n_series=2)
    val = _dense_panel(n_dates=5, n_series=2)
    X_val = val.drop(columns=["sales"])
    y_val = val["sales"]

    model = train_xgboost(pool, X_val, y_val, small_cfg)
    assert hasattr(model, "predict")


def test_save_xgboost_load_xgboost_roundtrip_predictions_match(tmp_path, small_cfg):
    cfg = replace(small_cfg, models_dir=tmp_path)
    pool = _dense_panel(n_dates=30, n_series=2)
    val = _dense_panel(n_dates=5, n_series=2)
    X_val = val.drop(columns=["sales"])
    y_val = val["sales"]

    model = train_xgboost(pool, X_val, y_val, cfg)
    X_cols = [c for c in pool.columns if c not in {"date", "sales"}]
    X_pred = prepare_categorical(pool[X_cols])
    before = model.predict(X_pred)

    save_xgboost(model, cfg)
    reloaded = load_xgboost(cfg)
    after = reloaded.predict(X_pred)

    assert np.allclose(before, after)
