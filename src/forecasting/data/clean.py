"""Raw-to-interim cleaning stage.

`clean()` is a pure function (no disk I/O): it validates the raw shape,
coerces dtypes, dedups, and returns a schema-validated interim DataFrame.
`run()` is the thin I/O wrapper that reads the raw CSV and writes the
interim parquet, using paths from `Config` only.
"""

import pandas as pd

from forecasting.config import Config
from forecasting.data.schema import InterimSalesSchema, RawSalesSchema


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Validate, coerce, and dedup the raw sales DataFrame.

    No disk I/O. Fails fast on unexpected raw shape via RawSalesSchema,
    then guarantees the typed interim contract via InterimSalesSchema.
    """
    RawSalesSchema.validate(df)
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.drop_duplicates(subset=["date", "store", "item"])
    return InterimSalesSchema.validate(df)


def run(cfg: Config) -> None:
    """Read the raw CSV, clean it, and write the interim parquet."""
    df = pd.read_csv(cfg.raw_path)
    out = clean(df)
    cfg.interim_path.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(cfg.interim_path, engine="pyarrow", index=False)
