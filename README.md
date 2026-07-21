# Retail Demand Forecasting

An end-to-end retail demand forecasting pipeline, from Kaggle data to a deployed XGBoost vs. seasonal-naive Streamlit dashboard.

![CI](https://github.com/marshfalex/retail-demand-forecasting/actions/workflows/ci.yml/badge.svg)

## The Problem

Retailers need to predict next-day unit demand per store/item to avoid stockouts and overstock. This project builds and honestly benchmarks a demand forecasting model against a standard seasonal-naive baseline, end to end: data ingestion, feature engineering, walk-forward validation, and a live dashboard.

**XGBoost improves next-day demand forecast WAPE by 34.7% over a seasonal-naive (lag_7) baseline on a 3-month holdout.**

## Live Demo

[**View Live Demo →**](https://retail-demand-forecasting-marshfalex.streamlit.app/) &nbsp;|&nbsp; [Watch a 60-second walkthrough](https://www.dropbox.com/scl/fi/19phh1laew0lb8wl7fe3s/2026-07-20-17-08-14.mp4?rlkey=3snk8m0jvr4yeub5qs7a2pghk&st=r33h0yba&dl=0)

![Dashboard](reports/dashboard_screenshot.png)

## Results

| Model | RMSE | MAE | WAPE |
| --- | --- | --- | --- |
| Seasonal-naive (lag_7) | 12.05 | 9.08 | 16.6% |
| Seasonal-naive (lag_364) | 10.90 | 8.35 | 15.3% |
| XGBoost | 7.69 | 5.93 | 10.8% |

Full error-analysis plots (residuals, error by segment, worst-performing series, feature importance) and the complete write-up are in [`reports/evaluation.md`](reports/evaluation.md).

## Reproduce

The full pipeline, from raw data to trained model to report, runs in one command:

```
forecast run
```

## Methodology

The chronological split is fixed and quoted verbatim from `config.yaml`: train through **2017-06-30**, validation **2017-07-01** to **2017-09-30**, holdout **2017-10-01** to **2017-12-31**. All features (calendar, lag 1/7/14/28/365, rolling windows) are computed per-(store, item) group with shift-before-rolling, preventing both cross-series and future leakage. The XGBoost model is tuned with `TimeSeriesSplit` walk-forward CV, reusing the same shared chronological split function as the final holdout evaluation. Leakage-safety is proven by unit tests (see `tests/test_build_features.py` and `tests/test_split.py`).

For the full methodology, plots, and metric definitions, see [`reports/evaluation.md`](reports/evaluation.md).

## Setup

1. Create and activate a Python 3.12 virtual environment, then install the project (editable) with dev dependencies:
   ```
   pip install -e ".[dev]"
   ```
2. One-time Kaggle account setup (required before fetching data):
   - Create a Kaggle API token: kaggle.com -> Settings -> API -> Create New Token, and copy the token value.
   - Save it to `~/.kaggle/access_token` (a plain-text file containing only the token), or export it as the `KAGGLE_API_TOKEN` environment variable.
   - Legacy credentials (`~/.kaggle/kaggle.json` or `KAGGLE_USERNAME`/`KAGGLE_KEY`) also still work.
3. One-time competition rules acceptance (required before programmatic download works, even with credentials configured):
   - Visit kaggle.com -> Competitions -> Store Item Demand Forecasting Challenge -> Rules -> Join/Accept.
4. Fetch the raw dataset:
   ```
   python -m forecasting.data.ingest
   ```
   This tries `kagglehub` first, falls back to the `kaggle` CLI, skips the download if `data/raw/train.csv` already exists, and prints a clear setup message (not a stack trace) if credentials or rule acceptance are missing.

`kaggle.json`, `access_token`, `.kaggle/`, and `data/raw/` are all gitignored, so credentials and raw data never touch git.

5. Run the dashboard locally (uses the committed predictions/report artifacts, no pipeline run required):
   ```
   streamlit run app.py
   ```
