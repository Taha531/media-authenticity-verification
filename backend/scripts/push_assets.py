"""One-time (re-run after changes): copy everything a fresh server needs into the
private Supabase bucket: the installed model packages, Surya's fsvnet code, and the
reference/results data. Run from backend/:  .venv/Scripts/python.exe scripts/push_assets.py"""
import io
import sys
import zipfile
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
from app import cloud_sync                      # noqa: E402
from app.config import settings                 # noqa: E402
from app.registry import Registry               # noqa: E402
from app.store import get_store                 # noqa: E402

RESULT_FILES = ["tsc_descriptors_08f.csv", "comparison.csv", "ablations.csv", "calibration.csv",
                "comparison/leakage_cost.csv", "comparison/evaluation_integrity.csv"]


def zip_files(root: Path, rels: list[str]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in rels:
            if (root / rel).is_file():
                z.write(root / rel, rel)
    return buf.getvalue()


def main():
    b = cloud_sync._bucket()
    if b is None:
        sys.exit("Supabase is not configured in backend/.env")

    src = settings.fsvnet_src_dir
    rels = [str(p.relative_to(src)) for p in (src / "fsvnet").rglob("*.py")]
    cloud_sync._upload(b, cloud_sync.ASSETS["fsvnet_src"], zip_files(src, rels), "application/zip")
    print(f"uploaded fsvnet code ({len(rels)} files)")

    res = settings.results_dir
    rels = RESULT_FILES + [f"visualizations/{p.name}" for p in (res / "visualizations").glob("*.png")]
    cloud_sync._upload(b, cloud_sync.ASSETS["results"], zip_files(res, rels), "application/zip")
    print(f"uploaded results data ({len(rels)} files)")

    reg = Registry(get_store(), settings.plugins_root / "plugins")
    ids = [m["id"] for m in reg.installed()]
    for mid in ids:
        cloud_sync.push_plugin(mid, settings.plugins_root / "plugins" / mid)
        print("uploaded model", mid)

    # drop packages that no longer belong to an installed model (e.g. test leftovers)
    stray = [f"plugins/{o['name']}" for o in b.list("plugins")
             if o["name"].endswith(".zip") and o["name"][:-4] not in ids]
    if stray:
        b.remove(stray)
        print("removed stray", stray)
    print("bucket now:", [o["name"] for o in b.list("plugins")])


if __name__ == "__main__":
    main()
