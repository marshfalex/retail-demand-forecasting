"""WAPE and RMSE metric helpers (D-06).

Small, pure functions shared by the baseline and XGBoost evaluation paths.
Phase 3 extends this file with additional reporting metrics; it never
replaces these two functions.
"""

from __future__ import annotations

import numpy as np
from sklearn.metrics import root_mean_squared_error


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
