"""Validate the optional `details.panels` list a plugin may return.

A malformed panel is dropped and logged to stderr. It never fails the analysis:
evidence is optional, the verdict is not."""
from __future__ import annotations

import math
import sys


def _num(x) -> bool:
    return (isinstance(x, (int, float)) and not isinstance(x, bool)
            and math.isfinite(x))


def _opt_num(x) -> bool:
    return x is None or _num(x)


def _ok_frames(p: dict) -> bool:
    fr = p.get("frames")
    return isinstance(fr, list) and len(fr) > 0 and all(
        isinstance(f, dict)
        and isinstance(f.get("image"), str)
        and isinstance(f.get("overlay"), str)
        and _num(f.get("intensity"))
        and _opt_num(f.get("t"))
        for f in fr)


def _ok_heatmap(p: dict) -> bool:
    z = p.get("z")
    if not (isinstance(z, list) and z and all(isinstance(r, list) and r for r in z)):
        return False
    if len({len(r) for r in z}) != 1:
        return False
    return (all(_num(v) for r in z for v in r)
            and isinstance(p.get("x_label"), str)
            and isinstance(p.get("y_label"), str))


def _ok_measurements(p: dict) -> bool:
    items = p.get("items")
    return isinstance(items, list) and all(
        isinstance(i, dict)
        and isinstance(i.get("name"), str)
        and _num(i.get("value"))
        and all(_opt_num(i.get(k)) for k in ("p5", "p95", "percentile"))
        and all(isinstance(i.get(k, ""), str) for k in ("meaning", "why"))
        for i in items)


def _ok_text(p: dict) -> bool:
    paras = p.get("paragraphs")
    return isinstance(paras, list) and all(isinstance(s, str) for s in paras)


CHECKS = {"frames": _ok_frames, "heatmap": _ok_heatmap,
          "measurements": _ok_measurements, "text": _ok_text}


def clean_panels(details: dict) -> None:
    if "panels" not in details:
        return
    panels = details["panels"]
    if not isinstance(panels, list):
        print("[panels] details.panels is not a list; dropped", file=sys.stderr)
        del details["panels"]
        return
    kept = []
    for i, p in enumerate(panels):
        check = CHECKS.get(p.get("type")) if isinstance(p, dict) else None
        if (check is not None and isinstance(p.get("title"), str)
                and isinstance(p.get("caption", ""), str) and check(p)):
            kept.append(p)
        else:
            kind = p.get("type") if isinstance(p, dict) else type(p).__name__
            print(f"[panels] dropped malformed panel #{i} (type={kind!r})", file=sys.stderr)
    details["panels"] = kept
