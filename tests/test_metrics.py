"""Tests for forecasting.evaluation.metrics: wape(), rmse(), mae(), mape_floor_guarded() (D-06)."""

import math

import pytest
from sklearn.metrics import root_mean_squared_error

from forecasting.evaluation.metrics import mae, mape_floor_guarded, rmse, wape


def test_wape_correctness():
    assert wape([10, 10], [8, 12]) == pytest.approx(0.2)


def test_wape_nan_on_all_zero_actuals():
    assert math.isnan(wape([0, 0], [1, 2]))


def test_rmse_zero_on_identical_inputs():
    assert rmse([1, 2, 3], [1, 2, 3]) == 0.0


def test_rmse_matches_sklearn_on_small_case():
    y_true = [3, -0.5, 2, 7]
    y_pred = [2.5, 0.0, 2, 8]
    assert rmse(y_true, y_pred) == pytest.approx(root_mean_squared_error(y_true, y_pred))


def test_mae_matches_sklearn():
    assert mae([10, 10], [8, 12]) == pytest.approx(2.0)


def test_mape_floor_guarded_basic():
    assert mape_floor_guarded([10, 10], [8, 12], floor=1.0) == pytest.approx(20.0)


def test_mape_floor_guarded_applies_floor():
    result = mape_floor_guarded([0.0, 10.0], [1.0, 12.0], floor=1.0)
    assert math.isfinite(result)
    # Row 0: |0 - 1| / max(|0|, 1.0) = 1.0 / 1.0 = 1.0
    # Row 1: |10 - 12| / max(|10|, 1.0) = 2.0 / 10.0 = 0.2
    # mean(1.0, 0.2) * 100 = 60.0
    assert result == pytest.approx(60.0)
