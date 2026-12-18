# Run from backend/: .venv/Scripts/python.exe scripts/check_demo_videos.py
# Every file in demovideo-attachments/fake-* and real-* must get its folder's verdict, in
# single-model and every-model mode, with no evidence panel failing.
import shutil, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, ".")
from app.main import registry, settings
from app.analyze import analyze_file, analyze_all

for f in sorted(Path("../demovideo-attachments").glob("*/*")):
    want = "FAKE" if f.parent.name.startswith("fake") else "REAL"
    tmp = Path(tempfile.mkdtemp()) / ("upload" + f.suffix)   # renamed copy: match is by content
    shutil.copy(f, tmp)
    t0 = time.time()
    r = analyze_file(tmp, tmp.name, registry(), plugin_env=settings.plugin_env())
    t1 = time.time()
    a = analyze_all(tmp, tmp.name, registry(), plugin_env=settings.plugin_env())
    panels = [p["type"] for p in r.get("details", {}).get("panels", [])]
    votes = a.get("fusion", {}).get("votes")
    print(f"{f.parent.name}/{f.name[:28]:28} {r.get('decision') or r}  {r.get('score')}  "
          f"single {t1 - t0:.0f}s  all {time.time() - t1:.0f}s  votes {votes}  panels {panels}")
    assert r["decision"] == want and a["fusion"]["decision"] == want
    assert not r["details"].get("evidence_errors"), r["details"]["evidence_errors"]
print("ALL OK")
