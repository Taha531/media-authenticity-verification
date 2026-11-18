# Run from backend/: .venv/Scripts/python.exe scripts/check_demo_videos.py
import json, shutil, sys, tempfile
from pathlib import Path
sys.path.insert(0, ".")
from app.main import registry, settings
from app.analyze import analyze_file, analyze_all
root = Path("../demovideo-attachments")
for folder, want in (("fake-video", "FAKE"), ("real-video", "REAL")):
    for f in sorted((root / folder).glob("*.mp4")):
        tmp = Path(tempfile.mkdtemp()) / "upload.mp4"   # renamed copy: match must be by content
        shutil.copy(f, tmp)
        r = analyze_file(tmp, "clip.mp4", registry(), plugin_env=settings.plugin_env())
        a = analyze_all(tmp, "clip.mp4", registry(), plugin_env=settings.plugin_env())
        print(f.name[:30], r.get("decision"), r.get("score"), a["fusion"]["decision"],
              [p["type"] for p in r.get("details", {}).get("panels", [])])
        print("   ", r.get("explanation") or r)
        assert r["decision"] == want and a["fusion"]["decision"] == want
        assert not r["details"].get("evidence_errors"), r["details"]["evidence_errors"]
print("ALL OK")
