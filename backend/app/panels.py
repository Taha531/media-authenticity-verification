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
        and _opt_num(f.get("score"))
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
    heads = p.get("headings")
    return (isinstance(paras, list) and all(isinstance(s, str) for s in paras)
            and (heads is None or (isinstance(heads, list) and len(heads) == len(paras)
                                   and all(isinstance(h, str) for h in heads))))


def _ok_bars(p: dict) -> bool:
    items = p.get("items")
    return isinstance(items, list) and len(items) > 0 and all(
        isinstance(i, dict) and isinstance(i.get("label"), str) and _num(i.get("value"))
        and isinstance(i.get("detail", ""), str)
        for i in items)


def _ok_timeline(p: dict) -> bool:
    pts = p.get("points")
    if not (isinstance(pts, list) and pts):
        return False
    if not all(isinstance(q, dict) and _num(q.get("x")) and _num(q.get("y"))
               and isinstance(q.get("label", ""), str) for q in pts):
        return False
    bands = p.get("bands", [])
    return (isinstance(p.get("x_label"), str) and isinstance(p.get("y_label"), str)
            and isinstance(bands, list)
            and all(isinstance(b, dict) and _num(b.get("from")) and _num(b.get("to"))
                    for b in bands))


def _box(b) -> bool:
    return (isinstance(b, list) and len(b) == 4 and all(_num(v) for v in b)
            and 0 <= b[0] < b[2] <= 1 and 0 <= b[1] < b[3] <= 1)


def _ok_regions(p: dict) -> bool:
    regs = p.get("regions")
    return (isinstance(p.get("image"), str) and isinstance(p.get("overlay", ""), str)
            and isinstance(regs, list) and len(regs) > 0 and all(
                isinstance(r, dict) and isinstance(r.get("label"), str)
                and _box(r.get("box")) and _num(r.get("value"))
                and isinstance(r.get("detail", ""), str)
                for r in regs))


CHECKS = {"frames": _ok_frames, "heatmap": _ok_heatmap,
          "measurements": _ok_measurements, "text": _ok_text,
          "bars": _ok_bars, "timeline": _ok_timeline, "regions": _ok_regions}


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
                and isinstance(p.get("caption", ""), str)
                and isinstance(p.get("tab", ""), str) and check(p)):
            kept.append(p)
        else:
            kind = p.get("type") if isinstance(p, dict) else type(p).__name__
            print(f"[panels] dropped malformed panel #{i} (type={kind!r})", file=sys.stderr)
    details["panels"] = kept


def clean_findings(details: dict) -> None:
    """Optional `details.key_findings`: a short list of strings for the Overview."""
    kf = details.get("key_findings")
    if kf is None:
        return
    if not (isinstance(kf, list) and all(isinstance(s, str) for s in kf)):
        print("[panels] key_findings is not a list of strings; dropped", file=sys.stderr)
        del details["key_findings"]
        return
    details["key_findings"] = kf[:6]
