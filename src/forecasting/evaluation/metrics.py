"""WAPE and RMSE metric helpers (D-06).

Small, pure functions shared by the baseline and XGBoost evaluation paths.
Phase 3 extends this file with additional reporting metrics; it never
replaces these two functions.
"""

from __future__ import annotations

import numpy as np
from sklearn.metrics import mean_absolute_error, root_mean_squared_error


def wape(y_true, y_pred) -> float:
    """Weighted Absolute Percentage Error: sum(|error|) / sum(|actual|).

    Returns NaN when sum(|actual|) == 0 rather than dividing by zero or
    silently masking the case (see PITFALLS.md #4 on zero-demand handling
    for MAPE-style metrics).
    """
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    denom = np.sum(np.abs(y_true))
    if denom == 0:
        return float("nan")
    return float(np.sum(np.abs(y_true - y_pred)) / denom)


def rmse(y_true, y_pred) -> float:
    """Root Mean Squared Error, delegating to scikit-learn's implementation."""
    return float(root_mean_squared_error(y_true, y_pred))


def mae(y_true, y_pred) -> float:
    """Mean Absolute Error, delegating to scikit-learn's implementation."""
    return float(mean_absolute_error(y_true, y_pred))


def mape_floor_guarded(y_true, y_pred, floor: float = 1.0) -> float:
    """Mean Absolute Percentage Error with a floor on the denominator.

    Standard MAPE divides by |actual|, which blows up (or divides by zero)
    near-zero-demand rows. This variant floors the denominator at `floor`
    to keep the metric finite. The `floor` value must be disclosed in the
    evaluation report's caption whenever this metric is shown — it is never
    a silently-applied threshold. WAPE remains the primary percentage metric
    for this project (MAPE is reported only as a supplementary figure, per
    the CLAUDE.md ban on MAPE-as-primary).
    """
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    denom = np.maximum(np.abs(y_true), floor)
    return float(np.mean(np.abs(y_true - y_pred) / denom) * 100)
