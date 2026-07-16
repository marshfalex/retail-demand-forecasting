"""Single chronological train/validation/holdout split owner (FEAT-02).

`train_val_holdout_split` is the only place train/validation/holdout cutoffs
are applied. Every cutoff comes from `Config` (sourced from `config.yaml`),
never a literal date. Phase 2 (models) and Phase 3 (evaluation) import this
function unchanged rather than re-deriving their own splits.
"""

from __future__ import annotations

import pandas as pd

from forecasting.config import Config


def train_val_holdout_split(
    df: pd.DataFrame, cfg: Config
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Partition `df` by `date` into disjoint train/validation/holdout frames.

    - train: date <= cfg.train_end
    - validation: cfg.validation_start <= date <= cfg.validation_end
    - holdout: cfg.holdout_start <= date <= cfg.holdout_end
    """
    dates = df["date"]
    train_end = pd.Timestamp(cfg.train_end)
    validation_start = pd.Timestamp(cfg.validation_start)
    validation_end = pd.Timestamp(cfg.validation_end)
    holdout_start = pd.Timestamp(cfg.holdout_start)
    holdout_end = pd.Timestamp(cfg.holdout_end)

    train = df[dates <= train_end]
    validation = df[(dates >= validation_start) & (dates <= validation_end)]
    holdout = df[(dates >= holdout_start) & (dates <= holdout_end)]

    return train, validation, holdout
