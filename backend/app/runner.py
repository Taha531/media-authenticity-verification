from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
from pathlib import Path

from .panels import clean_findings, clean_panels

VALID_DECISIONS = {"FAKE", "REAL", "UNCERTAIN"}
PROGRESS_PREFIX = "[progress] "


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
        clean_findings(result["details"])
    return result


def _parse_progress(line: str) -> tuple[float | None, str]:
    """'[progress] 0.35 Decoding frame 5 of 16' -> (0.35, 'Decoding frame 5 of 16')."""
    rest = line[len(PROGRESS_PREFIX):].strip()
    head, _, tail = rest.partition(" ")
    try:
        frac = float(head)
    except ValueError:
        return None, rest
    return (min(max(frac, 0.0), 1.0), tail.strip()) if tail else (None, rest)


def run_plugin(plugin_dir: Path, input_path: Path,
               extra_env: dict | None = None, timeout: int = 1800,
               on_progress=None) -> dict:
    """Run a plugin in a subprocess. Stderr lines starting with '[progress] ' are passed
    live to on_progress(fraction | None, message); other stderr is kept for errors."""
    backend_root = Path(__file__).resolve().parents[1]   # ROOT/backend
    env = os.environ.copy()
    env["PYTHONPATH"] = str(backend_root) + os.pathsep + env.get("PYTHONPATH", "")
    env["PYTHONIOENCODING"] = "utf-8"   # so the child's stdout/stderr match our decoding
    env["PYTHONUNBUFFERED"] = "1"       # progress lines arrive as they are written
    if extra_env:
        env.update({k: str(v) for k, v in extra_env.items()})
    # PLUGIN_PYTHON_<MEDIA> in .env picks another interpreter for that media type (e.g. a
    # CUDA-enabled Python for video); else python.exe even when the server runs under pythonw.exe
    try:
        media = json.loads((Path(plugin_dir) / "manifest.json").read_text(encoding="utf-8"))["media_type"]
    except Exception:
        media = ""
    exe = (os.environ.get(f"PLUGIN_PYTHON_{media.upper()}")
           or sys.executable.replace("pythonw.exe", "python.exe"))
    proc = subprocess.Popen(
        [exe, "-m", "app.run_plugin", str(plugin_dir), str(input_path)],
        cwd=str(backend_root), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        encoding="utf-8", errors="replace",
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    err_lines: list[str] = []
    out_chunks: list[str] = []

    def pump_stderr():
        for line in proc.stderr:
            line = line.rstrip("\n")
            if line.startswith(PROGRESS_PREFIX):
                if on_progress is not None:
                    try:
                        on_progress(*_parse_progress(line))
                    except Exception:
                        pass                    # progress is cosmetic; never break a run
            else:
                err_lines.append(line)

    readers = [threading.Thread(target=pump_stderr, daemon=True),
               threading.Thread(target=lambda: out_chunks.append(proc.stdout.read()), daemon=True)]
    for t in readers:
        t.start()
    try:
        proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
        raise PluginRunError(f"plugin exceeded the {timeout}s time limit")
    for t in readers:
        t.join(timeout=5)
    stdout = "".join(out_chunks)
    if proc.returncode != 0:
        tail = "\n".join(err_lines).strip()[-2000:]
        raise PluginRunError("plugin failed", tail)
    try:
        result = json.loads(stdout)
    except json.JSONDecodeError:
        raise PluginRunError("plugin produced no valid JSON", stdout[-2000:])
    return _validate(result)
