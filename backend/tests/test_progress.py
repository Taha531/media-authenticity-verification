import importlib

from fastapi.testclient import TestClient

HANDLER = (
    "import sys\n"
    "def predict(fp, wp):\n"
    "    print('[progress] 0.5 Halfway there', file=sys.stderr, flush=True)\n"
    "    print('ordinary log line', file=sys.stderr)\n"
    "    return {'decision': 'REAL', 'score': 0.9, 'explanation': 'e', 'details': {}}\n")


def test_progress_lines_reach_the_progress_endpoint(tmp_path, make_zip):
    import app.config as config
    config.settings.plugins_root = tmp_path
    config.settings.admin_password = "secret"
    config.settings.supabase_url = config.settings.supabase_key = ""
    import app.main as main
    importlib.reload(main)
    c = TestClient(main.app)
    with open(make_zip(name="p", media_type="image", accepts=[".png"], handler_src=HANDLER), "rb") as f:
        assert c.post("/api/models", files={"file": ("p.zip", f)},
                      headers={"X-Admin-Password": "secret"}).status_code == 200
    r = c.post("/api/analyze", files={"file": ("a.png", b"x")}, data={"job_id": "job-12345678"})
    assert r.status_code == 200 and r.json()["decision"] == "REAL"
    p = c.get("/api/progress/job-12345678").json()
    msgs = [line["msg"] for line in p["lines"]]
    assert "Halfway there" in msgs and "ordinary log line" not in msgs
    assert p["done"] is True and msgs[-1] == "Finished: REAL"
    assert c.get("/api/progress/unknown-job-id").status_code == 404
