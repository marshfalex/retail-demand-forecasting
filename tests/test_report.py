"""Tests for the evaluation report's metrics + plots (EVAL-01..EVAL-04, REPO-02).

Offline, synthetic-fixture only (no Kaggle data, no network). Mirrors
test_baseline.py's plain-function, deterministic-fixture style.
"""

from __future__ import annotations

import pandas as pd
from forecasting.evaluation.report import compute_holdout_metrics

from forecasting.evaluation.metrics import wape


def _synthetic_predictions() -> pd.DataFrame:
    """Two stores, two items, a handful of dates, deterministic values so
    every metric is hand-computable.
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
