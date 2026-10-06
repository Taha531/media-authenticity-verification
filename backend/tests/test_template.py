import shutil, zipfile
from pathlib import Path
from app.registry import Registry
from app.local_store import LocalStore

TEMPLATE = Path(__file__).resolve().parents[1] / "plugin_template"


def test_template_is_a_valid_package(tmp_path):
    # the template ships no real weights; add a stub so it validates
    stage = tmp_path / "pkg"; shutil.copytree(TEMPLATE, stage)
    (stage / "weights.bin").write_bytes(b"\x00")
    z = tmp_path / "t.zip"
    with zipfile.ZipFile(z, "w") as zf:
        for p in stage.iterdir():
            zf.write(p, p.name)
    reg = Registry(LocalStore(tmp_path / "reg.json"), tmp_path / "plugins")
    entry = reg.install_zip(z)
    assert entry["media_type"] in {"image", "video", "audio"}