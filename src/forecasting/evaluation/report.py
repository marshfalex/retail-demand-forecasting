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
import logging
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # headless backend: set before importing pyplot (Pattern 3)

import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import seaborn as sns  # noqa: E402

from forecasting.config import Config  # noqa: E402
from forecasting.evaluation.metrics import mae, mape_floor_guarded, rmse, wape  # noqa: E402
from forecasting.models.train import compute_headline_improvement  # noqa: E402
from forecasting.models.xgboost_model import load_xgboost  # noqa: E402

logger = logging.getLogger(__name__)

FIGSIZE = (8, 5)
DPI = 100
PNG_SIZE_WARN_KB = 150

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


def plot_residuals(predictions: pd.DataFrame, path: Path) -> None:
    """Aggregate histogram/KDE of XGBoost residuals (`actual - pred_xgboost`).

    Deliberately an aggregate distribution, not a per-row scatter, to keep
    the PNG in the tens-of-KB range (RESEARCH Pitfall 4).
    """
    residuals = predictions["actual"] - predictions["pred_xgboost"]
    fig, ax = plt.subplots(figsize=FIGSIZE, dpi=DPI)
    sns.histplot(residuals, kde=True, ax=ax, color="steelblue")
    ax.set_title("XGBoost Residuals (actual - predicted)")
    ax.set_xlabel("Residual")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def plot_error_by_segment(predictions: pd.DataFrame, path: Path) -> None:
    """Bar chart of per-store WAPE, sorted descending (EVAL-02 "error by
    segment"; store is the chosen segment).
    """
    rows = [
        {"store": str(store), "wape": wape(group["actual"], group["pred_xgboost"])}
        for store, group in predictions.groupby("store")
    ]
    segment_df = pd.DataFrame(rows).sort_values("wape", ascending=False)

    fig, ax = plt.subplots(figsize=FIGSIZE, dpi=DPI)
    sns.barplot(data=segment_df, x="wape", y="store", ax=ax, color="steelblue")
    ax.set_title("XGBoost WAPE by Store")
    ax.set_xlabel("WAPE")
    ax.set_ylabel("Store")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def plot_worst_series(predictions: pd.DataFrame, path: Path, top_n: int = 10) -> None:
    """Horizontal bar chart of the `top_n` worst-performing `(store, item)`
    series by WAPE, labeled `s{store}-i{item}`.
    """
    rows = [
        {"label": f"s{store}-i{item}", "wape": wape(group["actual"], group["pred_xgboost"])}
        for (store, item), group in predictions.groupby(["store", "item"])
    ]
    worst_df = pd.DataFrame(rows).sort_values("wape", ascending=False).head(top_n)

    fig, ax = plt.subplots(figsize=FIGSIZE, dpi=DPI)
    sns.barplot(data=worst_df, x="wape", y="label", ax=ax, color="steelblue")
    ax.set_title(f"Worst-Performing Series by WAPE (top {top_n}, XGBoost)")
    ax.set_xlabel("WAPE")
    ax.set_ylabel("")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def plot_feature_importance(model, path: Path) -> pd.DataFrame:
    """Gain-based feature-importance bar chart (Pattern 4). `model` must be
    loaded via `load_xgboost` (native JSON) -- never pickle, never refit.

    Returns the sorted-descending importance DataFrame so callers/tests can
    verify ordering.
    """
    feature_names = model.get_booster().feature_names
    importance_df = (
        pd.DataFrame({"feature": feature_names, "importance": model.feature_importances_})
        .sort_values("importance", ascending=False)
        .reset_index(drop=True)
    )

    fig, ax = plt.subplots(figsize=FIGSIZE, dpi=DPI)
    sns.barplot(data=importance_df, x="importance", y="feature", ax=ax, color="steelblue")
    ax.set_title("XGBoost Feature Importance (gain)")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return importance_df


def run(cfg: Config) -> None:
    """Read `predictions.parquet`, write `metrics.json`, and render the four
    report PNGs into `cfg.figures_dir`.

    The residual/segment/worst-series plots read `predictions.parquet`
    directly -- the model is loaded once (native JSON, never refit) only
    for the feature-importance plot (RESEARCH anti-pattern: don't reload/
    refit the model for the other three plots).
    """
    predictions = pd.read_parquet(cfg.processed_dir / "predictions.parquet")

    metrics = compute_holdout_metrics(predictions, cfg.mape_floor)
    write_metrics(cfg, metrics)

    cfg.figures_dir.mkdir(parents=True, exist_ok=True)
    residuals_path = cfg.figures_dir / "residuals.png"
    segment_path = cfg.figures_dir / "error_by_segment.png"
    worst_path = cfg.figures_dir / "worst_series.png"
    importance_path = cfg.figures_dir / "feature_importance.png"

    plot_residuals(predictions, residuals_path)
    plot_error_by_segment(predictions, segment_path)
    plot_worst_series(predictions, worst_path)

    model = load_xgboost(cfg)
    plot_feature_importance(model, importance_path)

    for png_path in (residuals_path, segment_path, worst_path, importance_path):
        size_kb = png_path.stat().st_size / 1024
        logger.info("wrote %s (%.1f KB)", png_path, size_kb)
        if size_kb > PNG_SIZE_WARN_KB:
            logger.warning(
                "%s is %.1f KB, exceeding the ~%d KB target -- consider a more aggregated plot",
                png_path,
                size_kb,
                PNG_SIZE_WARN_KB,
            )
