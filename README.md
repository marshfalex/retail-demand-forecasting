# Retail Demand Forecasting

An end-to-end retail demand forecasting pipeline — Kaggle data to a deployed XGBoost vs. seasonal-naive Streamlit dashboard.

## Setup

1. Create and activate a Python 3.12 virtual environment, then install the project (editable) with dev dependencies:
   ```
   pip install -e ".[dev]"
   ```
2. One-time Kaggle account setup (required before fetching data):
   - Create a Kaggle API token: Kaggle -> Account -> Settings -> API -> Create New Token. This downloads `kaggle.json`.
   - Place it at `~/.kaggle/kaggle.json`, or export `KAGGLE_USERNAME` and `KAGGLE_KEY` as environment variables instead.
3. One-time competition rules acceptance (required before programmatic download works, even with credentials configured):
   - Visit kaggle.com -> Competitions -> Store Item Demand Forecasting Challenge -> Rules -> Join/Accept.
4. Fetch the raw dataset:
   ```
   python -m forecasting.data.ingest
   ```
   This tries `kagglehub` first, falls back to the `kaggle` CLI, skips the download if `data/raw/train.csv` already exists, and prints a clear setup message (not a stack trace) if credentials or rule acceptance are missing.

`kaggle.json`, `.kaggle/`, and `data/raw/` are all gitignored — credentials and raw data never touch git.

## Reproduce

## Methodology
