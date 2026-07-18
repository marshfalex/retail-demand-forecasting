"""Phase orchestration: baseline + XGBoost training, the D-05 validation
gate, and identical-row holdout scoring (MODL-03).

`train.py` is the single orchestration path: it materializes
`data/interim/` and `data/processed/features.parquet` if either is missing,
trains the seasonal-naive baseline and XGBoost, and is the ONLY place the
Oct-Dec 2017 holdout is scored. The holdout is touched only after the D-05
validation-block sanity gate passes -- XGBoost must beat the best naive
baseline on the Jul-Sep 2017 validation block before the holdout partition
is ever read for scoring.
"""

from __future__ import annotations

import logging

import pandas as pd
import typer
from xgboost import XGBRegressor

from forecasting.config import Config, load_config
from forecasting.data import clean
from forecasting.evaluation.metrics import rmse, wape
from forecasting.features import build_features
from forecasting.features.split import train_val_holdout_split
from forecasting.models import baseline
from forecasting.models.baseline import predict_baseline
from forecasting.models.xgboost_model import prepare_categorical, save_xgboost, train_xgboost

logger = logging.getLogger(__name__)

app = typer.Typer()


def ensure_artifacts(cfg: Config) -> None:
    """Materialize `cfg.interim_path` and the processed feature matrix if
    either is missing, so the orchestrator can run against a fresh clone
    without a separate manual pipeline invocation.
    """
    if not cfg.interim_path.exists():
        logger.info("interim data missing, materializing via clean.run: %s", cfg.interim_path)
        clean.run(cfg)
    features_path = cfg.processed_dir / "features.parquet"
    if not features_path.exists():
        logger.info(
            "feature matrix missing, materializing via build_features.run: %s", features_path
        )
        build_features.run(cfg)


def _feature_columns(df: pd.DataFrame) -> list[str]:
    """Model feature columns: every column except the ordering key (`date`)
    and the regression target (`sales`).
    """
    return [c for c in df.columns if c not in {"date", "sales"}]


def run_validation_gate(
    val_actuals,
    lag7_preds,
    lag364_preds,
    xgb_preds,
) -> dict:
    """D-05: score lag_7, lag_364, and XGBoost on the validation block and
    decide whether the holdout may be touched.

    `best_naive` is used ONLY as this gate's pass/fail sanity check -- it is
    NEVER the headline % improvement denominator (D-04 pins that to lag_7;
    Task 2 pins the headline computation to `baseline_lag7_wape` alone).
    """
    results = {
        "lag_7_wape": wape(val_actuals, lag7_preds),
        "lag_364_wape": wape(val_actuals, lag364_preds),
        "xgboost_wape": wape(val_actuals, xgb_preds),
    }
    best_naive = min(results["lag_7_wape"], results["lag_364_wape"])
    results["xgboost_beats_best_naive"] = results["xgboost_wape"] < best_naive
    return results


GATE_FAILURE_MESSAGE = (
    "D-05 validation gate failed: XGBoost validation WAPE ({xgboost_wape:.4f}) did "
    "not beat the best naive baseline WAPE ({best_naive:.4f}) on the Jul-Sep 2017 "
    "validation block. The holdout was NOT touched. Investigate feature leakage or "
    "a baseline implementation bug (see 02-RESEARCH.md Pitfall 4) before retrying."
)


def score_holdout(
    cfg: Config,
    model: XGBRegressor,
    holdout_features: pd.DataFrame,
    holdout_baseline: pd.DataFrame,
) -> pd.DataFrame:
    """Score both models on the identical Oct-Dec 2017 holdout row set
    (MODL-03, D-01) and write a tidy predictions artifact for Phase 3.

    Invoked only after the D-05 validation gate has passed.
    """
    baseline_renamed = holdout_baseline[["date", "store", "item", "lag_7", "lag_364"]].rename(
        columns={"lag_7": "baseline_lag7_pred", "lag_364": "baseline_lag364_pred"}
    )
    merged = holdout_features.merge(baseline_renamed, on=["date", "store", "item"], how="inner")

    if len(merged) != len(holdout_features) or len(merged) != len(holdout_baseline):
        raise RuntimeError(
            "MODL-03 violation: baseline and XGBoost holdout predictions do not "
            "cover identical (store, item, date) rows -- cannot produce a fair "
            "holdout comparison "
            f"({len(merged)} matched, {len(holdout_features)} feature rows, "
            f"{len(holdout_baseline)} baseline rows)."
        )

    X_cols = _feature_columns(holdout_features)
    xgboost_pred = model.predict(prepare_categorical(merged[X_cols]))

    predictions = pd.DataFrame(
        {
            "date": merged["date"].to_numpy(),
            "store": merged["store"].to_numpy(),
            "item": merged["item"].to_numpy(),
            "actual": merged["sales"].to_numpy(),
            "baseline_lag7_pred": merged["baseline_lag7_pred"].to_numpy(),
            "baseline_lag364_pred": merged["baseline_lag364_pred"].to_numpy(),
            "xgboost_pred": xgboost_pred,
        }
    )

    cfg.processed_dir.mkdir(parents=True, exist_ok=True)
    predictions.to_parquet(cfg.processed_dir / "holdout_predictions.parquet", index=False)
    return predictions


def compute_headline_improvement(baseline_lag7_wape: float, xgboost_wape: float) -> float:
    """D-04: the headline % improvement is computed against the lag_7
    baseline specifically -- never `best_naive` (D-05's sanity-check
    denominator) and never lag_364, even though lag_364 can be marginally
    stronger than lag_7 on this dataset (RESEARCH Open Question 1).
    """
    return (baseline_lag7_wape - xgboost_wape) / baseline_lag7_wape * 100


def train_and_evaluate(cfg: Config) -> dict:
    """Materialize data, train both models, run the D-05 gate, and (only if
    it passes) score both models on identical holdout rows (MODL-03).

    Returns a dict with the gate results, the fitted model, the holdout
    predictions DataFrame, and the D-04 headline % improvement. Raises
    `RuntimeError` (without ever reading the holdout partition for scoring)
    if XGBoost fails to beat the best naive baseline on the validation
    block.
    """
    ensure_artifacts(cfg)
    baseline.run(cfg)  # writes models/baseline_params.json (MODL-01)

    interim_df = pd.read_parquet(cfg.interim_path)
    features_df = pd.read_parquet(cfg.processed_dir / "features.parquet")
    baseline_df = predict_baseline(interim_df)

    train_pool, val_features, holdout_features = train_val_holdout_split(features_df, cfg)
    _, val_baseline, holdout_baseline = train_val_holdout_split(baseline_df, cfg)

    baseline_val_renamed = val_baseline[["date", "store", "item", "lag_7", "lag_364"]].rename(
        columns={"lag_7": "baseline_lag7_pred", "lag_364": "baseline_lag364_pred"}
    )
    val_merged = val_features.merge(baseline_val_renamed, on=["date", "store", "item"], how="inner")
    if len(val_merged) != len(val_features) or len(val_merged) != len(val_baseline):
        raise RuntimeError(
            "MODL-03 violation on validation: baseline and feature-matrix rows do "
            "not cover identical (store, item, date) keys "
            f"({len(val_merged)} matched, {len(val_features)} feature rows, "
            f"{len(val_baseline)} baseline rows)."
        )

    X_cols = _feature_columns(train_pool)
    X_val = val_merged[X_cols]
    y_val = val_merged["sales"]

    model = train_xgboost(train_pool, X_val, y_val, cfg)
    xgb_val_preds = model.predict(prepare_categorical(X_val))

    gate_results = run_validation_gate(
        y_val,
        val_merged["baseline_lag7_pred"],
        val_merged["baseline_lag364_pred"],
        xgb_val_preds,
    )
    logger.info(
        "D-05 validation gate WAPE -- lag_7: %.4f, lag_364: %.4f, xgboost: %.4f, "
        "beats_best_naive: %s",
        gate_results["lag_7_wape"],
        gate_results["lag_364_wape"],
        gate_results["xgboost_wape"],
        gate_results["xgboost_beats_best_naive"],
    )

    if not gate_results["xgboost_beats_best_naive"]:
        best_naive = min(gate_results["lag_7_wape"], gate_results["lag_364_wape"])
        raise RuntimeError(
            GATE_FAILURE_MESSAGE.format(
                xgboost_wape=gate_results["xgboost_wape"], best_naive=best_naive
            )
        )

    save_xgboost(model, cfg)

    predictions = score_holdout(cfg, model, holdout_features, holdout_baseline)

    baseline_lag7_wape = wape(predictions["actual"], predictions["baseline_lag7_pred"])
    baseline_lag364_wape = wape(predictions["actual"], predictions["baseline_lag364_pred"])
    xgboost_wape = wape(predictions["actual"], predictions["xgboost_pred"])
    baseline_lag7_rmse = rmse(predictions["actual"], predictions["baseline_lag7_pred"])
    xgboost_rmse = rmse(predictions["actual"], predictions["xgboost_pred"])
    headline_improvement_pct = compute_headline_improvement(baseline_lag7_wape, xgboost_wape)

    logger.info(
        "Holdout WAPE -- lag_7: %.4f, lag_364: %.4f, xgboost: %.4f "
        "(RMSE lag_7: %.4f, xgboost: %.4f), headline improvement: %.1f%%",
        baseline_lag7_wape,
        baseline_lag364_wape,
        xgboost_wape,
        baseline_lag7_rmse,
        xgboost_rmse,
        headline_improvement_pct,
    )

    return {
        "gate_results": gate_results,
        "model": model,
        "predictions": predictions,
        "baseline_lag7_wape": baseline_lag7_wape,
        "baseline_lag364_wape": baseline_lag364_wape,
        "xgboost_wape": xgboost_wape,
        "headline_improvement_pct": headline_improvement_pct,
    }


@app.command()
def train() -> None:
    """Materialize data, train baseline + XGBoost, run the D-05 gate, and
    score both models on the identical holdout row set.
    """
    cfg = load_config()
    try:
        results = train_and_evaluate(cfg)
    except RuntimeError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=1) from None

    gate = results["gate_results"]
    typer.echo("Validation-block WAPE (D-05 gate):")
    typer.echo(f"  lag_7:   {gate['lag_7_wape']:.4f}")
    typer.echo(f"  lag_364: {gate['lag_364_wape']:.4f}")
    typer.echo(f"  xgboost: {gate['xgboost_wape']:.4f}")
    typer.echo(
        "Holdout WAPE -- lag_7: "
        f"{results['baseline_lag7_wape']:.4f}, lag_364: {results['baseline_lag364_wape']:.4f}, "
        f"xgboost: {results['xgboost_wape']:.4f}"
    )
    typer.echo(
        "XGBoost improves next-day demand forecast WAPE by "
        f"{results['headline_improvement_pct']:.1f}% over a seasonal-naive (lag_7) "
        "baseline on a 3-month holdout."
    )


if __name__ == "__main__":
    app()
