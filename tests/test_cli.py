"""Tests for the unified top-level pipeline CLI (REPO-01, REPO-02).

Structural, offline checks only -- no Kaggle, no network, no full-pipeline
execution. Imports the Typer app directly (no `CliRunner`), mirroring
test_train.py's direct-call style.
"""

from __future__ import annotations

import inspect

from forecasting.cli import app, run


def test_app_registers_the_five_flat_commands():
    registered_names = {command.name for command in app.registered_commands}

    assert registered_names == {"ingest", "features", "train", "report", "run"}


def test_run_is_callable_and_chains_every_stage():
    assert callable(run)

    source = inspect.getsource(run)
    for expected_call in (
        "ingest.fetch",
        "clean.run",
        "build_features.run",
        "train.train_and_evaluate",
        "report.run",
        "render.run",
    ):
        assert expected_call in source
