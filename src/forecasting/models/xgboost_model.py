"""XGBoost training and native serialization (MODL-02, MODL-04).

This module is the only owner of XGBoost model training and (de)serialization
in the project. It never uses `pickle` or `joblib` for the trained model —
persistence goes through XGBoost's native JSON format via `save_model()` /
`load_model()`, which is version-portable across XGBoost releases (unlike
pickle, which breaks silently across version bumps).
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from sklearn.model_selection import RandomizedSearchCV, TimeSeriesSplit
from xgboost import XGBRegressor

from forecasting.config import Config

# Fixed category bounds, sourced from data/schema.py's validated ranges
# (store 1-10, item 1-50). Never `.astype("category")`, which infers
# categories from whatever subset happens to be present in a given frame.
STORE_DTYPE = pd.CategoricalDtype(categories=range(1, 11))
ITEM_DTYPE = pd.CategoricalDtype(categories=range(1, 51))

MODEL_FILENAME = "xgboost_model.json"


def prepare_categorical(df: pd.DataFrame) -> pd.DataFrame:
    """Cast `store`/`item` to a FIXED category set before every fit/predict.

    Parquet round-trips silently downcast `category` dtype to `int64`
    (RESEARCH Pitfall 2) — never rely on a loaded DataFrame's dtype.
    """
    df = df.copy()
    df["store"] = df["store"].astype(STORE_DTYPE)
    df["item"] = df["item"].astype(ITEM_DTYPE)
    return df


def make_cv(train_pool_sorted: pd.DataFrame, cfg: Config) -> TimeSeriesSplit:
    """Build the walk-forward `TimeSeriesSplit` for `RandomizedSearchCV`.

    `train_pool_sorted` MUST already be sorted by `date` (not
    `(store, item, date)`) — `TimeSeriesSplit` only slices row-index ranges
    and has no awareness of the `date` column's actual values, so a
    group-sorted frame would produce folds spanning arbitrary date ranges
    across different store/item groups (RESEARCH Pattern 3).

    Asserts the panel is dense (every date has the same row count) and
    derives `test_size` from that density, so `cfg.cv_test_window_days`
    (a day count) converts to an exact row count.
    """
    rows_per_date = train_pool_sorted.groupby("date").size()
    assert rows_per_date.nunique() == 1, (
        "panel density assumption violated: not every date has the same "
        "row count -- recompute test_size for a sparse panel"
    )
    test_size = cfg.cv_test_window_days * int(rows_per_date.iloc[0])
    return TimeSeriesSplit(n_splits=cfg.cv_n_splits, test_size=test_size, gap=cfg.cv_gap)


def train_xgboost(
    train_pool: pd.DataFrame,
    X_val: pd.DataFrame,
    y_val: pd.Series,
    cfg: Config,
) -> XGBRegressor:
    """Train one global XGBoost model via light `RandomizedSearchCV` over
    walk-forward `TimeSeriesSplit` folds, with early stopping judged against
    a FIXED validation block passed as an `eval_set` fit-param.

    `RandomizedSearchCV` + XGBoost `early_stopping_rounds` raises
    `ValueError: Must have at least 1 validation dataset for early stopping`
    if `eval_set` is not supplied as a fit-param (RESEARCH Pitfall 3) --
    every fold's early stopping is judged against the same fixed block.
    """
    train_pool_sorted = train_pool.sort_values("date").reset_index(drop=True)

    # Leakage guard: `sales` (target) and `date` (ordering key) must never
    # enter the feature matrix.
    X_cols = [c for c in train_pool_sorted.columns if c not in {"date", "sales"}]
    X_pool = prepare_categorical(train_pool_sorted[X_cols])
    y_pool = train_pool_sorted["sales"]
    X_val_prepared = prepare_categorical(X_val[X_cols])

    model = XGBRegressor(
        enable_categorical=True,
        early_stopping_rounds=cfg.model_early_stopping_rounds,
        eval_metric=cfg.model_eval_metric,
        random_state=cfg.model_random_state,
    )
    search = RandomizedSearchCV(
        model,
        param_distributions=cfg.model_param_distributions,
        n_iter=cfg.model_n_iter,
        cv=make_cv(train_pool_sorted, cfg),
        n_jobs=1,
        random_state=cfg.model_random_state,
    )
    try:
        search.fit(
            X_pool,
            y_pool,
            eval_set=[(X_val_prepared, y_val)],
            verbose=False,
        )
    except Exception as exc:
        raise RuntimeError(
            "XGBoost walk-forward training failed. Verify the training pool "
            "forms a dense (store, item, date) panel and that X_val shares "
            "the same feature columns as the training pool."
        ) from exc

    return search.best_estimator_


def save_xgboost(model: XGBRegressor, cfg: Config) -> Path:
    """Serialize `model` to native XGBoost JSON (never pickle/joblib)."""
    cfg.models_dir.mkdir(parents=True, exist_ok=True)
    path = cfg.models_dir / MODEL_FILENAME
    model.save_model(str(path))
    return path


def load_xgboost(cfg: Config) -> XGBRegressor:
    """Load a model previously serialized by `save_xgboost`."""
    model = XGBRegressor()
    model.load_model(str(cfg.models_dir / MODEL_FILENAME))
    return model
