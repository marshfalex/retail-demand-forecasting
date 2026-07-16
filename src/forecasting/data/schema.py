"""Pandera schema contracts for the raw CSV and interim parquet.

These are the single place raw/interim dtype and value-range expectations
are encoded. `clean.py` validates against them so every downstream stage
can trust the interim parquet's shape without re-checking it.

Bounds are taken from the verified real dataset (store 1-10, item 1-50,
913,000 rows, date range 2013-01-01..2017-12-31) recorded in
.planning/phases/01-scaffold-data-ingestion-feature-engineering/01-02-SUMMARY.md.
"""

import pandas as pd
import pandera.pandas as pa
from pandera.typing import Series


class RawSalesSchema(pa.DataFrameModel):
    """Contract for the raw CSV as read from disk (date not yet parsed)."""

    date: Series[str]
    store: Series[int] = pa.Field(ge=1, le=10)
    item: Series[int] = pa.Field(ge=1, le=50)
    sales: Series[int] = pa.Field(ge=0)

    class Config:
        strict = True


class InterimSalesSchema(pa.DataFrameModel):
    """Contract for the cleaned interim parquet (date parsed, deduped)."""

    date: Series[pd.Timestamp]
    store: Series[int] = pa.Field(ge=1, le=10)
    item: Series[int] = pa.Field(ge=1, le=50)
    sales: Series[int] = pa.Field(ge=0)

    class Config:
        strict = True
        coerce = True
