"""Tests for forecasting.evaluation.metrics: wape() and rmse() (D-06)."""

import math

import pytest
from sklearn.metrics import root_mean_squared_error

from forecasting.evaluation.metrics import rmse, wape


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
