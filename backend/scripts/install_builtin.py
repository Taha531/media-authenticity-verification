"""Build and install the shipped plugin(s): copy the checkpoint in as the
weights file, zip the package, and install it through the Registry."""
import os
import shutil
import sys
import zipfile
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
from app.config import settings           # noqa: E402
from app.registry import Registry         # noqa: E402
from app.store import get_store           # noqa: E402

CKPTS = (BACKEND / os.environ.get("FSVNET_CHECKPOINTS",
         "../Deepfake-Detection/models/checkpoints")).resolve()


def build_and_install(src_name: str, checkpoint: str, replace_id: str | None = None):
    src = BACKEND / "plugins_src" / src_name
    ckpt = CKPTS / checkpoint
    if not ckpt.exists():
        print(f"SKIP {src_name}: checkpoint {ckpt} not found")
        return
    staging = BACKEND / "models" / f".build-{src_name}"
    if staging.exists():
        shutil.rmtree(staging)
    shutil.copytree(src, staging)
    shutil.copy(ckpt, staging / "weights.pt")
    zpath = BACKEND / "models" / f"{src_name}.zip"
    with zipfile.ZipFile(zpath, "w") as z:
        for p in staging.iterdir():
            z.write(p, p.name)
    shutil.rmtree(staging)
    reg = Registry(get_store(), settings.plugins_root / "plugins")
    entry = reg.update_zip(replace_id, zpath) if replace_id else reg.install_zip(zpath)
    zpath.unlink(missing_ok=True)
    print(f"installed {entry['id']} ({entry['media_type']})")


if __name__ == "__main__":
    # --replace MODEL_ID swaps the files of an already-installed model in place
    replace = sys.argv[sys.argv.index("--replace") + 1] if "--replace" in sys.argv else None
    build_and_install("fsvnet_video", "fsvnet_dfe_C1.pt", replace_id=replace)