import importlib

import pytest
from fastapi.testclient import TestClient

RESULT = {"media_type": "video", "model": "FSV-Net", "decision": "FAKE", "score": 0.8,
          "explanation": "e", "details": {"p_fake": 0.8, "face_ratio": 1.0, "panels": [
              {"type": "frames", "title": "g", "frames": [{"t": 0, "image": "AAAA", "overlay": "BBBB", "intensity": 0.2}]},
              {"type": "measurements", "title": "m", "items": [
                  {"name": "odd", "value": 9.0, "p5": 0.0, "p95": 1.0, "percentile": 99.0, "meaning": "x", "why": "y"},
                  {"name": "fine", "value": 0.5, "p5": 0.0, "p95": 1.0, "percentile": 50.0, "meaning": "", "why": ""}]}]}}


def test_facts_keep_anomalies_and_drop_images():
    from app.ai_explain import facts
    f = facts(RESULT)
    assert len(f["unusual_measurements"]) == 1 and "99%" in f["unusual_measurements"][0]["compared_to_real_videos"]
    assert f["measurements_checked"] == 2 and f["p_fake"] == 0.8
    assert "AAAA" not in str(f) and "BBBB" not in str(f)


@pytest.fixture
def client():
    import app.config as config
    config.settings.supabase_url = config.settings.supabase_key = ""
    import app.main as main
    importlib.reload(main)
    return TestClient(main.app), config


def test_explain_without_key_is_503(client):
    c, config = client
    config.settings.llm_api_key = ""
    config.settings.llm_base_url = "https://example.invalid/v1"
    r = c.post("/api/explain", json={"result": RESULT})
    assert r.status_code == 503 and r.json()["error"] == "ai_unavailable"


def test_explain_returns_provider_text(client, monkeypatch):
    c, config = client
    config.settings.llm_api_key = "k"
    sent = {}

    class Resp:
        status_code = 200
        def raise_for_status(self): pass
        def json(self): return {"choices": [{"message": {"content": "  Plain words.  "}}]}

    def fake_post(url, headers, json, timeout):
        sent.update(url=url, body=json)
        return Resp()

    import app.ai_explain as ai
    monkeypatch.setattr(ai.httpx, "post", fake_post)
    r = c.post("/api/explain", json={"result": RESULT})
    assert r.status_code == 200 and r.json()["text"] == "Plain words."
    assert sent["url"].endswith("/chat/completions") and "AAAA" not in str(sent["body"])


def test_explain_dropped_connection_falls_back_to_next_model(client, monkeypatch):
    c, config = client
    config.settings.llm_api_key = "k"
    config.settings.llm_model = "first,second"
    import app.ai_explain as ai

    class Resp:
        status_code = 200
        def raise_for_status(self): pass
        def json(self): return {"choices": [{"message": {"content": "ok"}}]}

    def fake_post(url, headers, json, timeout):
        if json["model"] == "first":
            raise ai.httpx.ConnectError("[WinError 10054] forcibly closed")
        return Resp()

    monkeypatch.setattr(ai.httpx, "post", fake_post)
    r = c.post("/api/explain", json={"result": RESULT})
    assert r.status_code == 200 and r.json()["model"] == "second"
