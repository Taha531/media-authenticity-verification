"""Read-only access to Surya's result tables and figures for the models page."""
from __future__ import annotations

import csv
import math
from pathlib import Path

FILES = {
    "comparison": "comparison.csv",
    "ablations": "ablations.csv",
    "calibration": "calibration.csv",
    "leakage": "comparison/leakage_cost.csv",
    "integrity": "comparison/evaluation_integrity.csv",
}


def _cell(v):
    if v is None or v.strip() == "":
        return None
    try:
        f = float(v)
    except ValueError:
        return v
    return f if math.isfinite(f) else None


def _figures_dir(results_dir: Path) -> Path:
    return Path(results_dir) / "visualizations"


def load_research(results_dir: Path) -> dict:
    out = {}
    for key, rel in FILES.items():
        p = Path(results_dir) / rel
        if not p.is_file():
            out[key] = []
            continue
        with p.open(encoding="utf-8", newline="") as f:
            out[key] = [{k: _cell(v) for k, v in row.items()} for row in csv.DictReader(f)]
    fig = _figures_dir(results_dir)
    out["figures"] = sorted(p.name for p in fig.glob("*.png")) if fig.is_dir() else []
    return out


def figure_path(results_dir: Path, name: str) -> Path | None:
    """Only a bare *.png name that is actually listed in the folder is served."""
    fig = _figures_dir(results_dir)
    if Path(name).name != name or not name.endswith(".png") or not fig.is_dir():
        return None
    allowed = {p.name for p in fig.glob("*.png")}
    return fig / name if name in allowed else None
