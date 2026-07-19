"""`python -m forecasting` entrypoint (D-08).

Invokes the same unified Typer app as the `forecast` console script.
"""

from __future__ import annotations

from forecasting.cli import app

if __name__ == "__main__":
    app()
