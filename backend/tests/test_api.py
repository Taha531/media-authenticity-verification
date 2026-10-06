import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("ADMIN_PASSWORD", "secret")
    import app.config as config
    config.settings.plugins_root = tmp_path
    config.settings.admin_password = "secret"
    config.settings.supabase_url = ""          # force LocalStore in get_store()
    config.settings.supabase_key = ""
    import importlib
    import app.main as main
    importlib.reload(main)
    return TestClient(main.app)


def test_models_empty_then_install_and_route(client, make_zip):
    assert client.get("/api/models").json() == []
    zpath = make_zip(name="img", media_type="image", accepts=[".png"],
                     handler_src="def predict(fp, wp):\n"
                                 "    return {'decision':'REAL','score':0.3,"
                                 "'explanation':'e','details':{}}\n")
    with open(zpath, "rb") as f:
        r = client.post("/api/models", files={"file": ("img.zip", f, "application/zip")})
    assert r.status_code == 401                               # no admin header
    with open(zpath, "rb") as f:
        r = client.post("/api/models", files={"file": ("img.zip", f, "application/zip")},
                        headers={"X-Admin-Password": "secret"})
    assert r.status_code == 200
    assert len(client.get("/api/models").json()) == 1
    r = client.post("/api/analyze", files={"file": ("a.png", b"\x89PNG", "image/png")})
    body = r.json()
    assert r.status_code == 200 and body["decision"] == "REAL"


def test_analyze_no_model(client):
    r = client.post("/api/analyze", files={"file": ("a.mp4", b"\x00", "video/mp4")})
    assert r.status_code == 422 and r.json()["error"] == "no_model"


def test_unexpected_error_returns_typed_body(client, monkeypatch):
    def boom(*a, **kw):
        raise RuntimeError("inner explosion")
    monkeypatch.setattr("app.main.analyze_file", boom)
    r = client.post("/api/analyze", files={"file": ("a.png", b"\x89PNG", "image/png")})
    assert r.status_code == 500
    body = r.json()
    assert body["error"] == "model_failed" and "inner explosion" in body["message"]


def test_create_named_then_rename_and_replace(client, make_zip):
    z = make_zip(name="orig", media_type="image", accepts=[".png"])
    with open(z, "rb") as f:
        r = client.post("/api/models", data={"name": "Named Model"},
                        files={"file": ("m.zip", f, "application/zip")},
                        headers={"X-Admin-Password": "secret"})
    assert r.status_code == 200
    mid = r.json()["id"]
    assert client.get("/api/models").json()[0]["name"] == "Named Model"
    r = client.patch(f"/api/models/{mid}", json={"name": "Renamed"},
                     headers={"X-Admin-Password": "secret"})
    assert r.status_code == 200
    assert client.get("/api/models").json()[0]["name"] == "Renamed"
    z2 = make_zip(name="orig", media_type="image", accepts=[".png", ".webp"])
    with open(z2, "rb") as f:
        r = client.put(f"/api/models/{mid}",
                       files={"file": ("m2.zip", f, "application/zip")},
                       headers={"X-Admin-Password": "secret"})
    assert r.status_code == 200
    assert ".webp" in client.get("/api/models").json()[0]["accepts"]
