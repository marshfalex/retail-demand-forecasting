"""Tests for the evaluation report's metrics + plots (EVAL-01..EVAL-04, REPO-02).

Offline, synthetic-fixture only (no Kaggle data, no network). Mirrors
test_baseline.py's plain-function, deterministic-fixture style.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from xgboost import XGBRegressor

from forecasting.evaluation.metrics import wape
from forecasting.evaluation.report import (
    compute_holdout_metrics,
    plot_error_by_segment,
    plot_feature_importance,
    plot_residuals,
    plot_worst_series,
)


def _synthetic_predictions() -> pd.DataFrame:
    """Two stores, two items, a handful of dates, deterministic values so
    every metric is hand-computable. Multiple stores/items so the segment
    and worst-series plots have more than one group to compare.
    """
    dates = pd.date_range("2017-10-01", periods=4, freq="D")
    rows = []
    for store, item, base in [(1, 1, 10), (2, 5, 50)]:
        for i, d in enumerate(dates):
            rows.append(
                {
                    "store": store,
                    "item": item,
                    "date": d,
                    "actual": base + i,
                    "pred_baseline_lag7": base + i + 1,
                    "pred_baseline_lag364": base + i - 1,
                    "pred_xgboost": base + i + 0.5,
                }
            )
    return pd.DataFrame(rows)


def test_compute_holdout_metrics_structure_and_xgboost_wape():
    predictions = _synthetic_predictions()
    metrics = compute_holdout_metrics(predictions, mape_floor=1.0)

    assert set(metrics.keys()) == {"holdout", "mape_floor", "headline_improvement_pct", "models"}
    assert set(metrics["models"].keys()) == {"baseline_lag7", "baseline_lag364", "xgboost"}
    for model_metrics in metrics["models"].values():
        assert set(model_metrics.keys()) == {"rmse", "mae", "wape", "mape_floor_guarded"}

    expected_xgboost_wape = wape(predictions["actual"], predictions["pred_xgboost"])
    assert metrics["models"]["xgboost"]["wape"] == expected_xgboost_wape


def test_plot_residuals_writes_nonempty_png(tmp_path):
    predictions = _synthetic_predictions()
    path = tmp_path / "residuals.png"
    plot_residuals(predictions, path)
    assert path.exists()
    assert path.stat().st_size > 0


def test_plot_error_by_segment_writes_nonempty_png(tmp_path):
    predictions = _synthetic_predictions()
    path = tmp_path / "error_by_segment.png"
    plot_error_by_segment(predictions, path)
    assert path.exists()
    assert path.stat().st_size > 0


def test_plot_worst_series_writes_nonempty_png(tmp_path):
    predictions = _synthetic_predictions()
    path = tmp_path / "worst_series.png"
    plot_worst_series(predictions, path)
    assert path.exists()
    assert path.stat().st_size > 0


def test_plot_feature_importance_writes_png_and_sorts_descending(tmp_path):
    rng = np.random.RandomState(0)
    X = pd.DataFrame(
        {
            "a": np.arange(20, dtype=float),
            "b": np.arange(20, dtype=float)[::-1],
            "c": rng.rand(20),
        }
    )
    y = X["a"] * 3 + 1
    model = XGBRegressor(n_estimators=5, max_depth=2, random_state=0)
    model.fit(X, y)

    path = tmp_path / "feature_importance.png"
    importance_df = plot_feature_importance(model, path)

    assert path.exists()
    assert path.stat().st_size > 0
    importances = importance_df["importance"].to_numpy()
    assert list(importances) == sorted(importances, reverse=True)
