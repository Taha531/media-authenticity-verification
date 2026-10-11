import importlib

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def results(tmp_path):
    r = tmp_path / "results"
    (r / "comparison").mkdir(parents=True)
    (r / "visualizations").mkdir()
    (r / "comparison.csv").write_text(
        "Model,ROC-AUC,Latency (ms)\nB0,0.74,\nC3,0.63,57.9\n", encoding="utf-8")
    (r / "ablations.csv").write_text(
        "comparison,delta AUC,verdict\nC3 - B0,-0.1111,RESOLVED\n", encoding="utf-8")
    (r / "comparison" / "leakage_cost.csv").write_text(
        "Split regime,linear AUC\nleaky,0.61\n", encoding="utf-8")
    (r / "visualizations" / "roc.png").write_bytes(b"\x89PNG\r\n\x1a\nfake")
    (r / "visualizations" / "notes.txt").write_text("x", encoding="utf-8")
    return r


@pytest.fixture
def client(tmp_path, results):
    import app.config as config
    config.settings.plugins_root = tmp_path / "models"
    config.settings.results_dir = results
    config.settings.admin_password = "secret"
    config.settings.supabase_url = ""
    config.settings.supabase_key = ""
    import app.main as main
    importlib.reload(main)
    return TestClient(main.app)


def test_research_reads_csvs_and_figures(client):
    body = client.get("/api/research").json()
    assert body["comparison"] == [{"Model": "B0", "ROC-AUC": 0.74, "Latency (ms)": None},
                                  {"Model": "C3", "ROC-AUC": 0.63, "Latency (ms)": 57.9}]
    assert body["ablations"][0]["verdict"] == "RESOLVED"
    assert body["calibration"] == []                 # file missing -> empty list
    assert body["leakage"][0]["linear AUC"] == 0.61
    assert body["integrity"] == []
    assert body["figures"] == ["roc.png"]


def test_research_missing_dir_is_all_empty(client, tmp_path):
    import app.config as config
    config.settings.results_dir = tmp_path / "nope"
    body = client.get("/api/research").json()
    assert all(v == [] for v in body.values())


def test_figure_served_and_traversal_refused(client):
    r = client.get("/api/research/figures/roc.png")
    assert r.status_code == 200 and r.headers["content-type"] == "image/png"
    assert client.get("/api/research/figures/notes.txt").status_code == 404
    assert client.get("/api/research/figures/..%2Fcomparison.csv").status_code == 404
    assert client.get("/api/research/figures/missing.png").status_code == 404


def test_settings_default_then_update_persists(client):
    from app.app_settings import DEFAULT_WATERMARK
    assert client.get("/api/settings").json() == {"watermark_text": DEFAULT_WATERMARK}
    r = client.put("/api/settings", json={"watermark_text": "  CONFIDENTIAL  "},
                   headers={"X-Admin-Password": "secret"})
    assert r.status_code == 200 and r.json() == {"watermark_text": "CONFIDENTIAL"}
    import app.main as main
    importlib.reload(main)                            # fresh app instance reads the file
    assert TestClient(main.app).get("/api/settings").json() == {"watermark_text": "CONFIDENTIAL"}


def test_settings_empty_text_allowed(client):
    r = client.put("/api/settings", json={"watermark_text": ""},
                   headers={"X-Admin-Password": "secret"})
    assert r.status_code == 200 and r.json() == {"watermark_text": ""}


def test_settings_requires_password(client):
    assert client.put("/api/settings", json={"watermark_text": "x"}).status_code == 401
    assert client.put("/api/settings", json={"watermark_text": "x"},
                      headers={"X-Admin-Password": "wrong"}).status_code == 401


@pytest.mark.parametrize("value", ["x" * 81, 123, "Deepfake 🔍", "ಪರಿಶೀಲನೆ"])
def test_settings_rejects_bad_text(client, value):
    # Review Focus 3: text the PDF fonts cannot draw is refused, not saved
    r = client.put("/api/settings", json={"watermark_text": value},
                   headers={"X-Admin-Password": "secret"})
    assert r.status_code == 422
