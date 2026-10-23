import time
from collections import Counter
from pathlib import Path
from statistics import median

from .media import detect_media_type
from .registry import Registry
from .runner import run_plugin, PluginRunError


def _route(filename: str):
    """(media_type, error dict | None)."""
    media_type = detect_media_type(filename)
    if media_type is None:
        return None, {"error": "unsupported_type", "filename": filename,
                      "message": "This file type is not supported (image, video or audio only)."}
    return media_type, None


def _run_one(plugin: dict, path: Path, plugin_env, on_progress) -> dict:
    try:
        return run_plugin(plugin["path"], path, extra_env=plugin_env, on_progress=on_progress)
    except PluginRunError as e:
        return {"error": "model_failed", "model": plugin["name"],
                "message": str(e) + (f": {e.stderr_tail}" if e.stderr_tail else ""),
                "stderr_tail": e.stderr_tail}


def analyze_file(path: Path, filename: str, registry: Registry,
                 plugin_env: dict | None = None, on_progress=None) -> dict:
    media_type, err = _route(filename)
    if err:
        return err

    plugin = registry.default_for(media_type)
    if plugin is None:
        return {"error": "no_model", "media_type": media_type,
                "message": f"No {media_type} model is installed."}

    if on_progress:
        on_progress(None, f"Running {plugin['name']}")
    result = _run_one(plugin, path, plugin_env, on_progress)
    if "error" in result:
        return result
    return {"media_type": media_type, "model": plugin["name"], **result}


def _p_fake(result: dict):
    """The model's P(fake), or one recovered from its verdict when it reports none."""
    p = (result.get("details") or {}).get("p_fake")
    if isinstance(p, (int, float)):
        return float(p)
    if result.get("decision") == "FAKE":
        return float(result["score"])
    if result.get("decision") == "REAL":
        return 1.0 - float(result["score"])
    return None


def fuse(rows: list[dict]) -> dict:
    """Majority vote over the models' own verdicts.

    A vote, not an average of probabilities: the models use different thresholds and
    only some are calibrated, so their probabilities are not on one scale, while each
    verdict already applies that model's own cut-offs. FAKE or REAL needs more than half
    of the models that answered; anything else is UNCERTAIN. The median P(fake) is
    reported beside it, never used to decide."""
    ok = [r for r in rows if "decision" in r]
    if not ok:
        return {"decision": "UNCERTAIN", "score": 0.0, "p_fake": None, "votes": {},
                "answered": 0, "total": len(rows),
                "explanation": "No model returned a verdict, so there is nothing to fuse."}
    votes = Counter(r["decision"] for r in ok)
    n = len(ok)
    top, k = votes.most_common(1)[0]
    decision = top if top in ("FAKE", "REAL") and k * 2 > n else "UNCERTAIN"
    ps = [r["p_fake"] for r in ok if r.get("p_fake") is not None]
    p_med = round(median(ps), 4) if ps else None
    tally = ", ".join(f"{votes[d]} {d}" for d in ("FAKE", "REAL", "UNCERTAIN") if votes[d])
    failed = len(rows) - n
    why = (f"{votes[decision]} of {n} models agree" if decision != "UNCERTAIN" else
           "no verdict has a majority, so no side is claimed")
    explanation = (
        f"Fusion of {n} models by majority vote ({tally}): {why}. "
        + (f"Median probability of manipulation across models: {p_med:.2f}. " if p_med is not None else "")
        + (f"{failed} model(s) failed and are left out. " if failed else "")
        + "Each model counts once and the vote is not trained or calibrated; models built on "
          "the same features tend to agree with each other, so agreement is not independent evidence."
    )
    return {"decision": decision, "score": round(votes[decision] / n, 4), "p_fake": p_med,
            "votes": dict(votes), "answered": n, "total": len(rows), "explanation": explanation}


def analyze_all(path: Path, filename: str, registry: Registry,
                plugin_env: dict | None = None, on_progress=None) -> dict:
    """Run every enabled model for the file's media type in turn, then fuse their verdicts."""
    media_type, err = _route(filename)
    if err:
        return err
    plugins = registry.enabled_for(media_type)
    if not plugins:
        return {"error": "no_model", "media_type": media_type,
                "message": f"No {media_type} model is installed."}

    n = len(plugins)
    rows, primary = [], None
    for i, plugin in enumerate(plugins):
        tag = f"[{i + 1}/{n}]"
        if on_progress:
            on_progress(i / n, f"{tag} Running {plugin['name']}")

        def step(f, msg, i=i, tag=tag):
            if on_progress:
                on_progress(None if f is None else (i + f) / n, f"{tag} {msg}")

        t0 = time.time()
        res = _run_one(plugin, path, plugin_env, step)
        row = {"id": plugin["id"], "name": plugin["name"], "is_default": plugin["is_default"],
               "seconds": round(time.time() - t0, 1)}
        if "error" in res:
            row["error"] = res["message"]
        else:
            row.update(decision=res["decision"], score=res["score"], p_fake=_p_fake(res),
                       explanation=res.get("explanation", ""))
            if plugin["is_default"]:
                primary = {"media_type": media_type, "model": plugin["name"], **res}
        rows.append(row)

    if not any("decision" in r for r in rows):
        return {"error": "model_failed", "media_type": media_type,
                "message": "Every model failed: " + "; ".join(f"{r['name']}: {r['error']}" for r in rows)}
    return {"mode": "all", "media_type": media_type, "models": rows,
            "fusion": fuse(rows), "primary": primary}
