"""Tests for forecasting.data.clean: schema strictness, coercion, dedup."""

import pandas as pd
import pytest
from pandera.errors import SchemaError, SchemaErrors

from forecasting.data.clean import clean


@pytest.fixture
def valid_raw_df() -> pd.DataFrame:
    """Small, deterministic raw-shaped DataFrame within schema bounds."""
    return pd.DataFrame(
        {
            "date": ["2013-01-01", "2013-01-02", "2013-01-03"],
            "store": [1, 1, 2],
            "item": [1, 1, 5],
            "sales": [10, 12, 7],
        }
    )


def test_clean_returns_datetime_date(valid_raw_df):
    out = clean(valid_raw_df)
    assert pd.api.types.is_datetime64_any_dtype(out["date"])


def test_clean_rejects_unexpected_columns(valid_raw_df):
    bad_df = valid_raw_df.copy()
    bad_df["extra_column"] = "unexpected"
    # pandera 0.32.1 raises the batched `SchemaErrors` (plural) for strict
    # column-set violations, and the singular `SchemaError` for field-level
    # checks (e.g. bounds) — both are pandera's schema-validation-failed
    # signal, so accept either.
    with pytest.raises((SchemaError, SchemaErrors)):
        clean(bad_df)


def test_clean_drops_duplicate_keys(valid_raw_df):
    dup_row = valid_raw_df.iloc[[0]]
    df_with_dup = pd.concat([valid_raw_df, dup_row], ignore_index=True)
    assert len(df_with_dup) == len(valid_raw_df) + 1

    out = clean(df_with_dup)
    assert len(out) == len(valid_raw_df)


def test_clean_rejects_negative_sales(valid_raw_df):
    bad_df = valid_raw_df.copy()
    bad_df.loc[0, "sales"] = -5
    with pytest.raises(SchemaError):
        clean(bad_df)
