"""Tests for the standalone dashboard's pure helpers (DASH-01, DASH-02,
DEPL-02).

Offline, synthetic-fixture only (no real committed artifacts, no network).
Mirrors test_render.py's plain-function, deterministic-fixture style.
"""

from __future__ import annotations

import json

import pandas as pd

from app import build_chart, compute_fingerprint, filter_series


def _synthetic_metrics() -> dict:
    model_metrics = {"rmse": 5.1234, "mae": 3.4567, "wape": 0.2345, "mape_floor_guarded": 0.5678}
    return {
        "holdout": {"start": "2017-10-01", "end": "2017-12-31"},
        "mape_floor": 1.0,
        "headline_improvement_pct": 34.7,
        "models": {
            "baseline_lag7": dict(model_metrics),
            "baseline_lag364": dict(model_metrics),
            "xgboost": dict(model_metrics),
        },
    }


def _synthetic_predictions_df() -> pd.DataFrame:
    dates = pd.date_range("2017-10-01", periods=3, freq="D")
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
                    "pred_baseline_lag364": base + i + 2,
                    "pred_xgboost": base + i + 0.5,
                }
            )
    return pd.DataFrame(rows)


def test_filter_series_returns_only_requested_store_item_sorted_by_date():
    df = _synthetic_predictions_df()
    # Shuffle rows so we can confirm filter_series re-sorts by date.
    shuffled = df.sample(frac=1, random_state=0).reset_index(drop=True)

    result = filter_series(shuffled, store=1, item=1)

    assert (result["store"] == 1).all()
    assert (result["item"] == 1).all()
    assert list(result["date"]) == sorted(result["date"])
    assert len(result) == 3


def test_filter_series_absent_store_item_returns_empty_dataframe():
    df = _synthetic_predictions_df()

    result = filter_series(df, store=99, item=99)

    assert result.empty


def test_build_chart_has_two_traces_named_actual_and_predicted():
    df = filter_series(_synthetic_predictions_df(), store=1, item=1)

    fig = build_chart(df)

    assert len(fig.data) == 2
    trace_names = {trace.name for trace in fig.data}
    assert trace_names == {"Actual", "Predicted"}

    predicted_trace = next(trace for trace in fig.data if trace.name == "Predicted")
    assert predicted_trace.line.color == "#4682B4"


def test_compute_fingerprint_uses_metrics_holdout_verbatim_and_correct_row_count(tmp_path):
    df = _synthetic_predictions_df()
    predictions_path = tmp_path / "predictions.parquet"
    df.to_parquet(predictions_path)
    metrics = _synthetic_metrics()

    fingerprint = compute_fingerprint(predictions_path, metrics)

    assert fingerprint["holdout_start"] == metrics["holdout"]["start"]
    assert fingerprint["holdout_end"] == metrics["holdout"]["end"]
    assert fingerprint["row_count"] == len(df)
    assert isinstance(fingerprint["hash"], str)
    assert len(fingerprint["hash"]) == 10
    int(fingerprint["hash"], 16)  # hex string
    json.dumps(fingerprint)  # must be JSON-serializable for downstream display
