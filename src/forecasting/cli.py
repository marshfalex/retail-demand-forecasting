"""Unified top-level pipeline CLI (REPO-01).

`cli.py` exposes one flat Typer app with `ingest`/`features`/`train`/
`report`/`run` subcommands (no nested command groups). `run` chains every
stage end-to-end -- ingest, clean, features, train, report, render -- always
recomputing every stage after ingest with no output-file caching (D-07).
This is the single command a recruiter copies from the README, invocable
either as the `forecast` console script or via `python -m forecasting`
(D-08).
"""

from __future__ import annotations

import logging

import typer

from forecasting.config import load_config
from forecasting.data import clean, ingest
from forecasting.evaluation import render, report
from forecasting.features import build_features
from forecasting.models import train

logger = logging.getLogger(__name__)

app = typer.Typer(no_args_is_help=True)


@app.command(name="ingest")
def ingest_cmd(
    force: bool = typer.Option(False, help="Re-download even if the raw file already exists"),
) -> None:
    """Fetch the raw Kaggle dataset."""
    cfg = load_config()
    try:
        path = ingest.fetch(cfg, force=force)
    except RuntimeError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=1) from None
    typer.echo(f"Raw data available at {path}")


@app.command(name="features")
def features_cmd() -> None:
    """Clean the raw data and build the leakage-safe feature matrix."""
    cfg = load_config()
    try:
        clean.run(cfg)
        build_features.run(cfg)
    except RuntimeError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=1) from None
    typer.echo("Feature matrix written.")


@app.command(name="train")
def train_cmd() -> None:
    """Train the baseline + XGBoost models and score the holdout."""
    cfg = load_config()
    try:
        train.train_and_evaluate(cfg)
    except RuntimeError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=1) from None
    typer.echo("Training complete.")


@app.command(name="report")
def report_cmd() -> None:
    """Compute holdout metrics/figures and assemble the Markdown report."""
    cfg = load_config()
    try:
        report.run(cfg)
        render.run(cfg)
    except RuntimeError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=1) from None
    typer.echo("Report written.")


@app.command(name="run")
def run() -> None:
    """Run the full pipeline end-to-end: ingest -> clean -> features ->
    train -> report -> render.

    Always recomputes every stage after ingest -- no output-file caching
    (D-07) -- so a rerun always reflects the current code and config.
    """
    cfg = load_config()
    try:
        ingest.fetch(cfg)
        clean.run(cfg)
        build_features.run(cfg)
        train.train_and_evaluate(cfg)
        report.run(cfg)
        render.run(cfg)
    except RuntimeError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=1) from None
    typer.echo("Pipeline complete. See reports/evaluation.md")


if __name__ == "__main__":
    app()
