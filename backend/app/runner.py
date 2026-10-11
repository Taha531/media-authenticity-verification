from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from .panels import clean_panels

VALID_DECISIONS = {"FAKE", "REAL", "UNCERTAIN"}


class PluginRunError(Exception):
    def __init__(self, message: str, stderr_tail: str = ""):
        super().__init__(message)
        self.stderr_tail = stderr_tail


def _validate(result) -> dict:
    if not isinstance(result, dict):
        raise PluginRunError("handler did not return a dict")
    if result.get("decision") not in VALID_DECISIONS:
        raise PluginRunError(f"invalid decision: {result.get('decision')!r}")
    score = result.get("score")
    if not isinstance(score, (int, float)) or not (0.0 <= float(score) <= 1.0):
        raise PluginRunError(f"invalid score: {score!r}")
    if not isinstance(result.get("explanation"), str):
        raise PluginRunError("explanation must be a string")
    result.setdefault("details", {})
    if isinstance(result["details"], dict):
        clean_panels(result["details"])
    return result


def run_plugin(plugin_dir: Path, input_path: Path,
               extra_env: dict | None = None, timeout: int = 600) -> dict:
    backend_root = Path(__file__).resolve().parents[1]   # ROOT/backend
    env = os.environ.copy()
    env["PYTHONPATH"] = str(backend_root) + os.pathsep + env.get("PYTHONPATH", "")
    env["PYTHONIOENCODING"] = "utf-8"   # so the child's stdout/stderr match our decoding
    if extra_env:
        env.update({k: str(v) for k, v in extra_env.items()})
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "app.run_plugin", str(plugin_dir), str(input_path)],
            cwd=str(backend_root), env=env, capture_output=True,
            encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        raise PluginRunError(f"plugin exceeded the {timeout}s time limit")
    if proc.returncode != 0:
        tail = (proc.stderr or "").strip()[-2000:]
        raise PluginRunError("plugin failed", tail)
    try:
        result = json.loads(proc.stdout)
    except json.JSONDecodeError:
        raise PluginRunError("plugin produced no valid JSON",
                             (proc.stdout or "")[-2000:])
    return _validate(result)
