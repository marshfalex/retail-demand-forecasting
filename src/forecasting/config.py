"""Typed configuration loader.

`load_config` is the only place `config.yaml` values are parsed into typed
objects (paths, dates). Every pipeline stage receives a `Config` instance
rather than reading `config.yaml` or a date literal directly.
"""

from dataclasses import dataclass
from datetime import date
from pathlib import Path

import yaml


@dataclass(frozen=True)
class Config:
    raw_path: Path
    interim_path: Path
    processed_dir: Path
    lag_days: list[int]
    rolling_windows: list[int]
    train_end: date
    validation_start: date
    validation_end: date
    holdout_start: date
    holdout_end: date
    models_dir: Path
    reports_dir: Path
    figures_dir: Path
    mape_floor: float
    cv_n_splits: int
    cv_test_window_days: int
    cv_gap: int
    model_early_stopping_rounds: int
    model_eval_metric: str
    model_n_iter: int
    model_random_state: int
    model_param_distributions: dict


def load_config(path: str = "config.yaml") -> Config:
    """Load and parse `config.yaml` into a frozen `Config`."""
    raw = yaml.safe_load(Path(path).read_text())
    return Config(
        raw_path=Path(raw["data"]["raw_path"]),
        interim_path=Path(raw["data"]["interim_path"]),
        processed_dir=Path(raw["data"]["processed_dir"]),
        lag_days=raw["features"]["lag_days"],
        rolling_windows=raw["features"]["rolling_windows"],
        train_end=date.fromisoformat(raw["split"]["train_end"]),
        validation_start=date.fromisoformat(raw["split"]["validation_start"]),
        validation_end=date.fromisoformat(raw["split"]["validation_end"]),
        holdout_start=date.fromisoformat(raw["split"]["holdout_start"]),
        holdout_end=date.fromisoformat(raw["split"]["holdout_end"]),
        models_dir=Path(raw["artifacts"]["models_dir"]),
        reports_dir=Path(raw["reports"]["reports_dir"]),
        figures_dir=Path(raw["reports"]["figures_dir"]),
        mape_floor=raw["reports"]["mape_floor"],
        cv_n_splits=raw["cv"]["n_splits"],
        cv_test_window_days=raw["cv"]["test_window_days"],
        cv_gap=raw["cv"]["gap"],
        model_early_stopping_rounds=raw["model"]["early_stopping_rounds"],
        model_eval_metric=raw["model"]["eval_metric"],
        model_n_iter=raw["model"]["n_iter"],
        model_random_state=raw["model"]["random_state"],
        model_param_distributions=raw["model"]["param_distributions"],
    )
