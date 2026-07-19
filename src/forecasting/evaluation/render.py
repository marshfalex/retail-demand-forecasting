"""Markdown evaluation report assembly (REPO-01, D-01, D-03).

`render.py` turns `reports/metrics.json` (Plan 03's `report.run` output) into
`reports/evaluation.md` -- a GitHub-rendered Markdown report embedding the
four PNGs written alongside it. The report skeleton is fixed prose with
auto-filled numbers: plain f-string/`str.format` templating only, no Jinja2,
so the report stays trivially reproducible on every pipeline run with no
hand-edited sections.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path

from forecasting.config import Config

logger = logging.getLogger(__name__)

HEADLINE_TEMPLATE = (
    "XGBoost improves next-day demand forecast WAPE by {pct:.1f}% over a "
    "seasonal-naive (lag_7) baseline on a 3-month holdout."
)

MODEL_LABELS = {
    "baseline_lag7": "Seasonal-naive (lag_7)",
    "baseline_lag364": "Seasonal-naive (lag_364)",
    "xgboost": "XGBoost",
}

MODEL_ORDER = ["baseline_lag7", "baseline_lag364", "xgboost"]

FIGURE_SECTIONS = [
    (
        "residuals.png",
        "Residuals",
        "Distribution of XGBoost residuals (actual - predicted) on the holdout.",
    ),
    (
        "error_by_segment.png",
        "Error by Segment",
        "XGBoost WAPE broken out by store, sorted worst to best.",
    ),
    (
        "worst_series.png",
        "Worst-Performing Series",
        "The (store, item) series with the highest XGBoost WAPE on the holdout.",
    ),
    (
        "feature_importance.png",
        "Feature Importance",
        "Gain-based XGBoost feature importance.",
    ),
]


def build_markdown(metrics: dict, figures_dir: Path, reports_dir: Path) -> str:
    """Assemble the full `evaluation.md` body from `metrics` (Plan 03 schema).

    Image embeds use paths relative to `reports_dir` (computed from
    `figures_dir`) so the images render on GitHub regardless of where the
    repo is cloned. Returns the Markdown string; callers own writing it to
    disk.
    """
    headline = HEADLINE_TEMPLATE.format(pct=metrics["headline_improvement_pct"])
    holdout = metrics["holdout"]
    mape_floor = metrics["mape_floor"]

    figures_rel = Path(os.path.relpath(figures_dir, reports_dir)).as_posix()

    lines = [
        "# Evaluation Report",
        "",
        headline,
        "",
        f"Holdout period: {holdout['start']} to {holdout['end']}.",
        "",
        "## Model Comparison",
        "",
        "| Model | RMSE | MAE | WAPE | MAPE (floor-guarded) |",
        "| --- | --- | --- | --- | --- |",
    ]
    for model_name in MODEL_ORDER:
        model_metrics = metrics["models"][model_name]
        lines.append(
            f"| {MODEL_LABELS[model_name]} | {model_metrics['rmse']:.4f} | "
            f"{model_metrics['mae']:.4f} | {model_metrics['wape']:.4f} | "
            f"{model_metrics['mape_floor_guarded']:.4f} |"
        )
    lines += [
        "",
        f"MAPE is floor-guarded at {mape_floor} to avoid divide-by-near-zero "
        "distortion on low-volume series; treat it as directional, not exact.",
        "",
        "## Error Analysis",
        "",
    ]
    for filename, title, caption in FIGURE_SECTIONS:
        lines += [
            f"### {title}",
            "",
            caption,
            "",
            f"![{title}]({figures_rel}/{filename})",
            "",
        ]

    return "\n".join(lines).rstrip() + "\n"


def run(cfg: Config) -> None:
    """Read `cfg.reports_dir / 'metrics.json'`, assemble the report, and
    write it to `cfg.reports_dir / 'evaluation.md'`.

    Fully reproducible: rerunning overwrites the file, no hand-edited
    sections survive a rerun.
    """
    metrics_path = cfg.reports_dir / "metrics.json"
    with metrics_path.open() as f:
        metrics = json.load(f)

    markdown = build_markdown(metrics, cfg.figures_dir, cfg.reports_dir)

    cfg.reports_dir.mkdir(parents=True, exist_ok=True)
    out_path = cfg.reports_dir / "evaluation.md"
    out_path.write_text(markdown)
    logger.info("wrote %s", out_path)
