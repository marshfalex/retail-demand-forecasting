"""Evaluation report: holdout metrics + error-analysis plots (EVAL-01,
EVAL-02, EVAL-03, EVAL-04).

`report.py` reads the pipeline's own `predictions.parquet` (D-04 wide
contract) and the serialized XGBoost model, computes RMSE/MAE/WAPE/
floor-guarded MAPE for all three models into `metrics.json`, and renders
four small static PNGs (residuals, error-by-segment, worst-performing
series, feature-importance) for the Markdown report a recruiter sees on
GitHub.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from forecasting.config import Config
from forecasting.evaluation.metrics import mae, mape_floor_guarded, rmse, wape
from forecasting.models.train import compute_headline_improvement

MODEL_PRED_COLUMNS = {
    "baseline_lag7": "pred_baseline_lag7",
    "baseline_lag364": "pred_baseline_lag364",
    "xgboost": "pred_xgboost",
}


def compute_holdout_metrics(predictions: pd.DataFrame, mape_floor: float) -> dict:
    """Compute RMSE/MAE/WAPE/floor-guarded MAPE for all three models on the
    holdout `predictions` frame (D-04 columns).

    `mape_floor` is config-owned (`cfg.mape_floor`) and authoritative --
    never hardcode a default here. The floor value returned in this dict
    must be disclosed in the report caption (Plan 04) whenever the
    floor-guarded MAPE metric is shown (RESEARCH Pitfall 1).
    """
    models: dict[str, dict[str, float]] = {}
    for model_name, pred_col in MODEL_PRED_COLUMNS.items():
        y_true = predictions["actual"]
        y_pred = predictions[pred_col]
        models[model_name] = {
            "rmse": rmse(y_true, y_pred),
            "mae": mae(y_true, y_pred),
            "wape": wape(y_true, y_pred),
            "mape_floor_guarded": mape_floor_guarded(y_true, y_pred, floor=mape_floor),
        }

    headline_improvement_pct = compute_headline_improvement(
        models["baseline_lag7"]["wape"], models["xgboost"]["wape"]
    )

    holdout_dates = pd.to_datetime(predictions["date"])
    return {
        "holdout": {
            "start": holdout_dates.min().strftime("%Y-%m-%d"),
            "end": holdout_dates.max().strftime("%Y-%m-%d"),
        },
        "mape_floor": mape_floor,
        "headline_improvement_pct": headline_improvement_pct,
        "models": models,
    }


def write_metrics(cfg: Config, metrics: dict) -> Path:
    """Write `metrics` to `cfg.reports_dir / "metrics.json"` and return its path."""
    cfg.reports_dir.mkdir(parents=True, exist_ok=True)
    path = cfg.reports_dir / "metrics.json"
    with path.open("w") as f:
        json.dump(metrics, f, indent=2)
    return path
