import pytest
from pathlib import Path
from app.registry import Registry, RegistryError
from app.local_store import LocalStore


def _reg(tmp_path) -> Registry:
    return Registry(LocalStore(tmp_path / "registry.json"), tmp_path / "plugins")


def test_install_list_default_enable_remove(tmp_path, make_zip):
    reg = _reg(tmp_path)
    entry = reg.install_zip(make_zip(name="img", media_type="image", accepts=[".png"]))
    assert entry["media_type"] == "image"
    items = reg.installed()
    assert len(items) == 1 and items[0]["enabled"] and items[0]["is_default"]
    assert reg.default_for("image")["id"] == entry["id"]
    reg.set_enabled(entry["id"], False)
    assert reg.default_for("image") is None
    reg.set_enabled(entry["id"], True)
    reg.remove(entry["id"])
    assert reg.installed() == [] and reg.default_for("image") is None


def test_install_with_admin_name_overrides_manifest(tmp_path, make_zip):
    reg = _reg(tmp_path)
    entry = reg.install_zip(make_zip(name="mf", media_type="image", accepts=[".png"]),
                            name="My Custom Name")
    assert entry["name"] == "My Custom Name"


def test_second_model_default_switch(tmp_path, make_zip):
    reg = _reg(tmp_path)
    a = reg.install_zip(make_zip(name="a", media_type="video", accepts=[".mp4"]))
    b = reg.install_zip(make_zip(name="b", media_type="video", accepts=[".mp4"]))
    assert reg.default_for("video")["id"] == a["id"]
    reg.set_default(b["id"])
    assert reg.default_for("video")["id"] == b["id"]


def test_update_zip_replaces_files_same_id(tmp_path, make_zip):
    reg = _reg(tmp_path)
    e = reg.install_zip(make_zip(name="m", media_type="image", accepts=[".png"]))
    new = make_zip(name="m", media_type="image", accepts=[".png", ".webp"])
    reg.update_zip(e["id"], new)
    row = [r for r in reg.installed() if r["id"] == e["id"]][0]
    assert ".webp" in row["accepts"]


def test_update_zip_rejects_media_type_change(tmp_path, make_zip):
    reg = _reg(tmp_path)
    e = reg.install_zip(make_zip(name="m", media_type="image", accepts=[".png"]))
    with pytest.raises(RegistryError):
        reg.update_zip(e["id"], make_zip(name="m", media_type="audio", accepts=[".wav"]))


def test_rename(tmp_path, make_zip):
    reg = _reg(tmp_path)
    e = reg.install_zip(make_zip(name="m", media_type="image", accepts=[".png"]))
    reg.rename(e["id"], "Renamed")
    assert [r for r in reg.installed() if r["id"] == e["id"]][0]["name"] == "Renamed"


def test_rejects_bad_manifest(tmp_path):
    import zipfile
    bad = tmp_path / "bad.zip"
    with zipfile.ZipFile(bad, "w") as z:
        z.writestr("manifest.json", '{"name":"x"}')
    with pytest.raises(RegistryError):
        _reg(tmp_path).install_zip(bad)
