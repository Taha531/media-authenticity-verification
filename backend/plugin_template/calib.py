"""Optional calibration file next to a plugin's weights (calibration.json).

Written by the fine-tuning scripts. Maps the model's raw logit (fake minus real)
to a calibrated P(fake) under a 50/50 deployment prior, plus the abstention band
fitted on validation data and shifted into the same space, so every decision is
exactly the one that was fitted. No file -> the handler keeps its fixed
thresholds and says the score is uncalibrated."""
from __future__ import annotations

import json
import math
import os
from typing import Optional

FILE = "calibration.json"


def _sig(x: float) -> float:
    return 1 / (1 + math.exp(-x)) if x >= 0 else math.exp(x) / (1 + math.exp(x))


def _logit(p: float, eps: float = 1e-7) -> float:
    p = min(max(p, eps), 1 - eps)
    return math.log(p / (1 - p))


def load(plugin_dir: str) -> Optional[dict]:
    path = os.path.join(plugin_dir, FILE)
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        cal = json.load(f)
    for k in ("a", "b", "fit_prior", "band"):
        if k not in cal:
            raise ValueError(f"{FILE} is missing '{k}'")
    return cal


def apply(margin: float, cal: dict) -> dict:
    shift = _logit(float(cal["fit_prior"])) - _logit(float(cal.get("deploy_prior", 0.5)))
    lo, hi = (float(x) for x in cal["band"])
    return {"p": _sig(float(cal["a"]) * margin + float(cal["b"]) - shift),
            "band": [_sig(_logit(lo) - shift), _sig(_logit(hi) - shift)]}
