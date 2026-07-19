"""Tests for the Markdown evaluation report assembler (REPO-01, REPO-02).

Offline, synthetic-fixture only (no Kaggle data, no network). Mirrors
test_report.py's plain-function, deterministic-fixture style.
"""

from __future__ import annotations

import json
from dataclasses import replace

from forecasting.evaluation.render import build_markdown, run


def _synthetic_metrics() -> dict:
    """A metrics dict matching the Plan 03 `compute_holdout_metrics` schema,
    with a fixed 34.7% headline improvement so the rendered sentence is
    hand-checkable.
    """
    model_metrics = {"rmse": 5.1234, "mae": 3.4567, "wape": 0.2345, "mape_floor_guarded": 0.5678}
    return {
        "holdout": {"start": "2017-10-01", "end": "2017-12-31"},
        "mape_floor": 1.0,
        "headline_improvement_pct": 34.7,
        "models": {
            "baseline_lag7": dict(model_metrics),
            "baseline_lag364": dict(model_metrics),
            "xgboost": dict(model_metrics),
        },
    }


def test_build_markdown_contains_headline_sentence_with_filled_pct():
    from pathlib import Path

    metrics = _synthetic_metrics()
    markdown = build_markdown(
        metrics, figures_dir=Path("reports/figures"), reports_dir=Path("reports")
    )

    assert (
        "XGBoost improves next-day demand forecast WAPE by 34.7% over a "
        "seasonal-naive (lag_7) baseline on a 3-month holdout." in markdown
    )


def test_build_markdown_has_a_table_row_per_model():
    from pathlib import Path

    metrics = _synthetic_metrics()
    markdown = build_markdown(
        metrics, figures_dir=Path("reports/figures"), reports_dir=Path("reports")
    )

    for label in ("Seasonal-naive (lag_7)", "Seasonal-naive (lag_364)", "XGBoost"):
        assert label in markdown


def test_build_markdown_discloses_mape_floor_caption():
    from pathlib import Path

    metrics = _synthetic_metrics()
    markdown = build_markdown(
        metrics, figures_dir=Path("reports/figures"), reports_dir=Path("reports")
    )

    assert "1.0" in markdown
    assert "floor" in markdown.lower()


def test_build_markdown_embeds_all_four_figures():
    from pathlib import Path

    metrics = _synthetic_metrics()
    markdown = build_markdown(
        metrics, figures_dir=Path("reports/figures"), reports_dir=Path("reports")
    )

    for filename in (
        "figures/residuals.png",
        "figures/error_by_segment.png",
        "figures/worst_series.png",
        "figures/feature_importance.png",
    ):
        assert f"({filename})" in markdown


def test_render_run_writes_evaluation_md(tmp_path, test_config):
    reports_dir = tmp_path / "reports"
    figures_dir = reports_dir / "figures"
    reports_dir.mkdir(parents=True)
    metrics = _synthetic_metrics()
    (reports_dir / "metrics.json").write_text(json.dumps(metrics))

    cfg = replace(test_config, reports_dir=reports_dir, figures_dir=figures_dir)
    run(cfg)

    out_path = reports_dir / "evaluation.md"
    assert out_path.exists()
    content = out_path.read_text()
    assert "XGBoost improves next-day demand forecast WAPE by 34.7%" in content
