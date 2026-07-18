"""Tests for the Phase 2 orchestrator: the D-05 validation gate, the D-04
headline denominator lock, and the MODL-03 identical-row holdout guarantee.

`src/forecasting/models/train.py` was implemented ahead of this test file
(Tasks 1-2 of this plan); these tests lock the gate/headline/identical-row
decision logic the implementation must never regress.
"""

from __future__ import annotations

from dataclasses import replace

import pandas as pd
import pytest

from forecasting.models.train import (
    compute_headline_improvement,
    run_validation_gate,
    score_holdout,
)


class _StubModel:
    """A minimal `.predict()` stub -- score_holdout's row-key logic is under
    test here, not XGBoost's actual prediction accuracy."""

    def predict(self, X):
        return [0.0] * len(X)


def _small_holdout_frames() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Two (store, item) series x 3 dates, with matching (store, item, date)
    keys between the feature-matrix side and the baseline side."""
    dates = pd.date_range("2017-10-01", periods=3, freq="D")
    feature_rows = []
    baseline_rows = []
    for store, item in [(1, 1), (2, 5)]:
        for i, d in enumerate(dates):
            sales = 100 + i
            feature_rows.append(
                {
                    "date": d,
                    "store": store,
                    "item": item,
                    "sales": sales,
                    "lag_1": sales - 1,
                    "dayofweek": d.dayofweek,
                }
            )
            baseline_rows.append(
                {
                    "date": d,
                    "store": store,
                    "item": item,
                    "sales": sales,
                    "lag_7": sales - 7,
                    "lag_364": sales - 364,
                }
            )
    return pd.DataFrame(feature_rows), pd.DataFrame(baseline_rows)


def test_run_validation_gate_true_when_xgboost_beats_both_naives():
    val_actuals = [10, 10, 10, 10]
    lag7_preds = [8, 8, 8, 8]  # wape = 8/40 = 0.2
    lag364_preds = [9, 9, 9, 9]  # wape = 4/40 = 0.1
    xgb_preds = [9.5, 9.5, 9.5, 9.5]  # wape = 2/40 = 0.05

    result = run_validation_gate(val_actuals, lag7_preds, lag364_preds, xgb_preds)

    best_naive = min(result["lag_7_wape"], result["lag_364_wape"])
    assert best_naive == pytest.approx(0.1)  # min of the two naive WAPEs
    assert result["lag_7_wape"] == pytest.approx(0.2)
    assert result["lag_364_wape"] == pytest.approx(0.1)
    assert result["xgboost_wape"] == pytest.approx(0.05)
    assert result["xgboost_beats_best_naive"] is True


def test_run_validation_gate_false_when_xgboost_does_not_beat_best_naive():
    val_actuals = [10, 10, 10, 10]
    lag7_preds = [8, 8, 8, 8]  # wape = 0.2
    lag364_preds = [9, 9, 9, 9]  # wape = 0.1 (best naive)
    xgb_preds = [8.5, 8.5, 8.5, 8.5]  # wape = 6/40 = 0.15 -- worse than best naive

    result = run_validation_gate(val_actuals, lag7_preds, lag364_preds, xgb_preds)

    best_naive = min(result["lag_7_wape"], result["lag_364_wape"])
    assert best_naive == pytest.approx(0.1)
    assert result["xgboost_wape"] == pytest.approx(0.15)
    assert result["xgboost_beats_best_naive"] is False


def test_headline_improvement_uses_lag7_even_when_lag364_is_stronger():
    # lag_364 is strictly stronger (lower WAPE) than lag_7 on this holdout,
    # but D-04 pins the headline denominator to lag_7 specifically.
    baseline_lag7_wape = 0.20
    baseline_lag364_wape = 0.10  # stronger than lag_7 -- must NOT be used
    xgboost_wape = 0.10

    headline = compute_headline_improvement(baseline_lag7_wape, xgboost_wape)

    expected = (baseline_lag7_wape - xgboost_wape) / baseline_lag7_wape * 100
    assert headline == pytest.approx(expected)
    assert headline == pytest.approx(50.0)
    # Sanity: had the (wrong) stronger lag_364 been used as denominator, the
    # headline would be 0% (lag_364 == xgboost here) -- confirming the test
    # actually distinguishes the two denominators.
    wrong_denominator = baseline_lag364_wape
    wrong_headline_if_lag364_used = (wrong_denominator - xgboost_wape) / wrong_denominator * 100
    assert headline != pytest.approx(wrong_headline_if_lag364_used)


def test_score_holdout_identical_rows_produces_tidy_predictions(tmp_path, test_config):
    cfg = replace(test_config, processed_dir=tmp_path)
    holdout_features, holdout_baseline = _small_holdout_frames()

    predictions = score_holdout(cfg, _StubModel(), holdout_features, holdout_baseline)

    assert set(predictions.columns) == {
        "store",
        "item",
        "date",
        "actual",
        "pred_baseline_lag7",
        "pred_baseline_lag364",
        "pred_xgboost",
    }
    assert list(predictions.columns) == [
        "store",
        "item",
        "date",
        "actual",
        "pred_baseline_lag7",
        "pred_baseline_lag364",
        "pred_xgboost",
    ]
    feature_keys = set(
        zip(
            holdout_features["date"],
            holdout_features["store"],
            holdout_features["item"],
            strict=True,
        )
    )
    baseline_keys = set(
        zip(
            holdout_baseline["date"],
            holdout_baseline["store"],
            holdout_baseline["item"],
            strict=True,
        )
    )
    prediction_keys = set(
        zip(predictions["date"], predictions["store"], predictions["item"], strict=True)
    )
    assert feature_keys == baseline_keys == prediction_keys
    assert len(predictions) == len(holdout_features)
    assert (tmp_path / "predictions.parquet").exists()


def test_score_holdout_raises_on_mismatched_keys(tmp_path, test_config):
    cfg = replace(test_config, processed_dir=tmp_path)
    holdout_features, holdout_baseline = _small_holdout_frames()
    # Drop one row from the baseline side only -- row keys now diverge.
    mismatched_baseline = holdout_baseline.iloc[:-1].reset_index(drop=True)

    with pytest.raises(RuntimeError, match="MODL-03"):
        score_holdout(cfg, _StubModel(), holdout_features, mismatched_baseline)
