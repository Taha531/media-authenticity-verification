"""Full-path backend smoke: real clip -> detect -> route -> subprocess runner -> FSV-Net -> verdict."""
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
from app.config import settings           # noqa: E402
from app.registry import Registry         # noqa: E402
from app.store import get_store           # noqa: E402
from app.analyze import analyze_file      # noqa: E402

REPO = BACKEND.parent / "Deepfake-Detection"
clip = next((REPO / "demo_clips" / "real").glob("*.mp4"), None)
if clip is None:
    raise SystemExit("no demo clip found")

reg = Registry(get_store(), settings.plugins_root / "plugins")
res = analyze_file(clip, clip.name, reg, plugin_env=settings.plugin_env())
print(res)
assert res.get("decision") in {"FAKE", "REAL", "UNCERTAIN"}, res
print("SMOKE OK:", res["decision"], "score", res.get("score"))
