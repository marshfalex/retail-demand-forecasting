# Retail Demand Forecasting

An end-to-end retail demand forecasting pipeline — Kaggle data to a deployed XGBoost vs. seasonal-naive Streamlit dashboard.

![CI](https://github.com/marshfalex/retail-demand-forecasting/actions/workflows/ci.yml/badge.svg)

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

`kaggle.json`, `access_token`, `.kaggle/`, and `data/raw/` are all gitignored — credentials and raw data never touch git.

## Reproduce

## Methodology
