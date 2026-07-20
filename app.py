"""Standalone Streamlit dashboard (DASH-01..06, DEPL-01, DEPL-02).

Reads only precomputed artifacts committed to the repo -- never imports the
forecasting pipeline package or its model dependencies, and never touches
the raw (gitignored) feature matrix. This keeps local and deployed
(Streamlit Community Cloud, slim `requirements.txt`) behavior identical by
construction, since the package is never on the import path in either
environment.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# NOTE: an older, differently-named Phase 2 predictions artifact with
# different column names (e.g. `xgboost_pred` instead of `pred_xgboost`)
# also lives under data/processed/ -- it must NOT be used here. This app
# reads only the D-04 wide-contract file below.
PREDICTIONS_PATH = Path("data/processed/predictions.parquet")
METRICS_PATH = Path("reports/metrics.json")
ERROR_BY_SEGMENT_PATH = Path("reports/figures/error_by_segment.png")
FEATURE_IMPORTANCE_PATH = Path("reports/figures/feature_importance.png")

GITHUB_REPO_URL = "https://github.com/marshfalex/retail-demand-forecasting"

# Must stay byte-identical to src/forecasting/evaluation/render.py's
# HEADLINE_TEMPLATE -- the "next-day" horizon word must survive.
HEADLINE_TEMPLATE = (
    "XGBoost improves next-day demand forecast WAPE by {pct:.1f}% over a "
    "seasonal-naive (lag_7) baseline on a 3-month holdout."
)


@st.cache_data
def load_predictions() -> pd.DataFrame:
    return pd.read_parquet(PREDICTIONS_PATH)


@st.cache_data
def load_metrics() -> dict:
    return json.loads(METRICS_PATH.read_text())


def filter_series(df: pd.DataFrame, store: int, item: int) -> pd.DataFrame:
    return df[(df["store"] == store) & (df["item"] == item)].sort_values("date")


def build_chart(df: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df["date"],
            y=df["actual"],
            name="Actual",
            line=dict(color="#31333F"),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=df["date"],
            y=df["pred_xgboost"],
            name="Predicted",
            line=dict(color="#4682B4"),
        )
    )
    return fig


def render_metric_cards(metrics: dict) -> None:
    xgb = metrics["models"]["xgboost"]
    cols = st.columns(4, gap="small")
    cols[0].metric("RMSE", f"{xgb['rmse']:.2f} units/day")
    cols[1].metric("MAE", f"{xgb['mae']:.2f} units/day")
    cols[2].metric("WAPE", f"{xgb['wape'] * 100:.1f}%")
    cols[3].metric("% Improvement", f"{metrics['headline_improvement_pct']:.1f}%")


def _best_effort_git_sha() -> str | None:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True,
            text=True,
            timeout=2,
            check=True,
        )
        return result.stdout.strip()
    except Exception:
        return None


def compute_fingerprint(predictions_path: Path, metrics: dict) -> dict:
    file_bytes = predictions_path.read_bytes()
    df_hash = hashlib.sha256(file_bytes).hexdigest()[:10]
    row_count = len(pd.read_parquet(predictions_path))
    return {
        "row_count": row_count,
        "holdout_start": metrics["holdout"]["start"],
        "holdout_end": metrics["holdout"]["end"],
        "hash": df_hash,
        "git_sha": _best_effort_git_sha(),
    }


def main() -> None:
    st.set_page_config(
        page_title="Retail Demand Forecasting",
        page_icon=":material/bar_chart:",
        layout="wide",
    )

    if not PREDICTIONS_PATH.exists() or not METRICS_PATH.exists():
        st.error(
            "Dashboard data not found. This demo loads precomputed forecasts from "
            "`data/processed/predictions.parquet` and `reports/metrics.json`. "
            "Run `forecast run` locally to generate them, then restart the app."
        )
        st.stop()

    predictions = load_predictions()
    metrics = load_metrics()

    st.title("Retail Demand Forecasting")
    st.write(HEADLINE_TEMPLATE.format(pct=metrics["headline_improvement_pct"]))

    stores = sorted(predictions["store"].unique())
    items = sorted(predictions["item"].unique())
    store = st.sidebar.selectbox("Store", stores)
    item = st.sidebar.selectbox("Item", items)

    render_metric_cards(metrics)

    series = filter_series(predictions, store, item)
    st.subheader("Actual vs. Predicted")
    if series.empty:
        st.write("No forecast data for this selection")
        st.write(
            "Pick a different store or item — all 10 stores and 50 items have "
            "holdout forecasts included in this demo."
        )
    else:
        st.plotly_chart(build_chart(series), use_container_width=True)

    col1, col2 = st.columns(2)
    with col1:
        st.image(str(ERROR_BY_SEGMENT_PATH), caption="XGBoost WAPE by store")
    with col2:
        st.image(str(FEATURE_IMPORTANCE_PATH), caption="Gain-based feature importance")

    st.sidebar.link_button("View source on GitHub", GITHUB_REPO_URL)
    fingerprint = compute_fingerprint(PREDICTIONS_PATH, metrics)
    sha_part = f", git {fingerprint['git_sha']}" if fingerprint["git_sha"] else ""
    st.sidebar.caption(
        f"{fingerprint['row_count']} rows | holdout "
        f"{fingerprint['holdout_start']} to {fingerprint['holdout_end']} | "
        f"hash {fingerprint['hash']}{sha_part}"
    )


if __name__ == "__main__":
    main()
