"""Kaggle raw data fetch.

`fetch` is the only place that talks to the Kaggle API/CLI. It downloads the
Store Item Demand Forecasting Challenge training CSV to `cfg.raw_path`,
skipping the download if the file already exists, and never logs credential
values.
"""

from __future__ import annotations

import logging
import shutil
import subprocess
import zipfile
from pathlib import Path

import typer

from forecasting.config import Config, load_config

logger = logging.getLogger(__name__)

COMPETITION = "demand-forecasting-kernels-only"

CREDENTIAL_HELP = (
    "Could not download the Kaggle dataset. Before retrying, complete both "
    "one-time setup steps:\n"
    "  1. Kaggle API token: create one at kaggle.com -> Settings -> API -> "
    "Create New Token, then save the token value to ~/.kaggle/access_token "
    "or set the KAGGLE_API_TOKEN environment variable. (Legacy "
    "~/.kaggle/kaggle.json or KAGGLE_USERNAME/KAGGLE_KEY also still work.)\n"
    "  2. Accept the competition rules in a browser: kaggle.com -> "
    "Competitions -> Store Item Demand Forecasting Challenge -> Rules -> "
    "Join/Accept.\n"
    "Then re-run the fetch command."
)

app = typer.Typer()


def _fetch_via_kagglehub(dest: Path) -> Path:
    """Download via kagglehub's competition API and copy train.csv to dest."""
    import kagglehub

    download_dir = Path(kagglehub.competition_download(COMPETITION))
    matches = list(download_dir.rglob("train.csv"))
    if not matches:
        raise FileNotFoundError(f"train.csv not found in kagglehub download at {download_dir}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(matches[0], dest)
    return dest


def _fetch_via_kaggle_cli(dest: Path) -> Path:
    """Download via the kaggle CLI/API and unzip train.csv to dest."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        ["kaggle", "competitions", "download", "-c", COMPETITION, "-p", str(dest.parent)],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "kaggle CLI download failed")

    zip_path = dest.parent / f"{COMPETITION}.zip"
    if zip_path.exists():
        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(dest.parent)
        zip_path.unlink()

    downloaded_csv = dest.parent / "train.csv"
    if not downloaded_csv.exists():
        raise FileNotFoundError(f"train.csv not found after kaggle CLI download in {dest.parent}")
    if downloaded_csv != dest:
        shutil.move(str(downloaded_csv), dest)
    return dest


def fetch(cfg: Config, force: bool = False) -> Path:
    """Fetch the raw Kaggle dataset to `cfg.raw_path`.

    Skips the download and returns the existing path if the file is already
    present, unless `force=True`. Tries kagglehub first, falls back to the
    kaggle CLI, and raises a single curated error (never a raw stack trace,
    never a credential value) naming the required one-time setup steps if
    both paths fail.
    """
    dest = cfg.raw_path
    if dest.exists() and not force:
        logger.info("raw data already present, skipping download: %s", dest)
        return dest

    try:
        return _fetch_via_kagglehub(dest)
    except ImportError:
        logger.info("kagglehub not installed, falling back to kaggle CLI")
    except Exception as exc:
        logger.info(
            "kagglehub download failed (%s), falling back to kaggle CLI", type(exc).__name__
        )

    try:
        return _fetch_via_kaggle_cli(dest)
    except Exception as exc:
        raise RuntimeError(CREDENTIAL_HELP) from exc


@app.command()
def ingest(
    force: bool = typer.Option(False, help="Re-download even if the raw file already exists"),
) -> None:
    """Fetch the raw Kaggle dataset (documented one-command entry point)."""
    cfg = load_config()
    try:
        path = fetch(cfg, force=force)
    except RuntimeError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=1) from None
    typer.echo(f"Raw data available at {path}")


if __name__ == "__main__":
    app()
