"""Calendar, lag, and rolling feature construction (FEAT-01).

`build_features` is the single feature-engineering entry point. Lag and
rolling features are computed per `(store, item)` group with shift-before-
rolling (no feature at row t uses `sales` at row t or later), and the
feature matrix stays strictly within the calendar/lag/rolling families —
no cross-series or global aggregate features.
"""

from __future__ import annotations

import pandas as pd

from forecasting.config import Config

GROUP_COLS = ["store", "item"]


def add_calendar_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add calendar columns derived from `date`: dayofweek, month, day,
    weekofyear, dayofyear. Calendar-only, no external holiday dependency.
    """
    df = df.copy()
    df["dayofweek"] = df["date"].dt.dayofweek
    df["month"] = df["date"].dt.month
    df["day"] = df["date"].dt.day
    df["weekofyear"] = df["date"].dt.isocalendar().week.astype(int)
    df["dayofyear"] = df["date"].dt.dayofyear
    return df


def add_lag_features(df: pd.DataFrame, group_cols: list[str], lags: list[int]) -> pd.DataFrame:
    """Add `lag_{k}` columns for each `k` in `lags`, computed as
    `groupby(group_cols)["sales"].shift(k)`. All lags must be >= 1.
    """
    df = df.copy()
    for k in lags:
        df[f"lag_{k}"] = df.groupby(group_cols, sort=False)["sales"].shift(k)
    return df


def add_rolling_features(
    df: pd.DataFrame, group_cols: list[str], windows: list[int]
) -> pd.DataFrame:
    """Add `rolling_mean_{w}` and `rolling_std_{w}` columns for each `w` in
    `windows`, computed from a series already shifted by 1 within each group
    (shift-before-rolling) so no window includes the current row's sales.
    """
    df = df.copy()
    df["_shifted"] = df.groupby(group_cols, sort=False)["sales"].shift(1)
    grouped = df.groupby(group_cols, sort=False)["_shifted"]
    for w in windows:
        df[f"rolling_mean_{w}"] = grouped.transform(lambda s, w=w: s.rolling(w).mean())
        df[f"rolling_std_{w}"] = grouped.transform(lambda s, w=w: s.rolling(w).std())
    df = df.drop(columns=["_shifted"])
    return df


def build_features(df: pd.DataFrame, cfg: Config) -> pd.DataFrame:
    """Compute the leakage-safe feature matrix.

    Sorts by (store, item, date), applies calendar then lag then rolling
    features per (store, item) group, and drops rows with any NaN in the
    generated lag/rolling columns.
    """
    df = df.sort_values(["store", "item", "date"]).reset_index(drop=True)
    df = add_calendar_features(df)
    df = add_lag_features(df, GROUP_COLS, cfg.lag_days)
    df = add_rolling_features(df, GROUP_COLS, cfg.rolling_windows)

    lag_cols = [f"lag_{k}" for k in cfg.lag_days]
    rolling_cols = [f"rolling_mean_{w}" for w in cfg.rolling_windows] + [
        f"rolling_std_{w}" for w in cfg.rolling_windows
    ]
    generated_cols = lag_cols + rolling_cols
    df = df.dropna(subset=generated_cols).reset_index(drop=True)
    return df


def run(cfg: Config) -> None:
    """Read `cfg.interim_path`, build features, write to `cfg.processed_dir`."""
    df = pd.read_parquet(cfg.interim_path)
    features = build_features(df, cfg)
    cfg.processed_dir.mkdir(parents=True, exist_ok=True)
    features.to_parquet(cfg.processed_dir / "features.parquet", index=False)
