"""App-wide settings editable from the admin panel (currently: the PDF watermark)."""
from __future__ import annotations

import json
from pathlib import Path

DEFAULT_WATERMARK = "PESU C-ISFCR · Media Authenticity Verification"
MAX_WATERMARK = 80


def load_settings(path: Path) -> dict:
    data = {}
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            data = {}
    wm = data.get("watermark_text") if isinstance(data, dict) else None
    return {"watermark_text": wm if isinstance(wm, str) else DEFAULT_WATERMARK}


def save_settings(path: Path, watermark_text: str) -> dict:
    s = {"watermark_text": watermark_text.strip()}
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)                     # atomic: never a half-written settings file
    return s
