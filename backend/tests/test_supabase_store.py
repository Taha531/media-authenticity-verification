import os
import pytest
from app.store import ModelRow

needs_supabase = pytest.mark.skipif(
    not (os.environ.get("SUPABASE_URL") and os.environ.get("SUPABASE_SERVICE_ROLE_KEY")),
    reason="Supabase credentials not configured")


@needs_supabase
def test_supabase_roundtrip():
    from app.supabase_store import SupabaseStore
    s = SupabaseStore(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_ROLE_KEY"])
    row = ModelRow(id="pytest-tmp", name="t", media_type="image", accepts=[".png"],
                   version="1.0", entrypoint="handler.py:predict", weights_file="w.pt",
                   plugin_dir="/tmp/x", created_at="now", updated_at="now")
    try:
        s.insert_row(row)
        assert s.get_row("pytest-tmp").name == "t"
        s.update_row("pytest-tmp", name="t2")
        assert s.get_row("pytest-tmp").name == "t2"
    finally:
        s.delete_row("pytest-tmp")
    assert s.get_row("pytest-tmp") is None


def test_exec_retries_once_after_dropped_connection():
    import httpx
    import pytest
    from app.supabase_store import _exec

    class Q:
        calls = 0

        def execute(self):
            Q.calls += 1
            if Q.calls == 1:
                raise httpx.ConnectError("[WinError 10054] forcibly closed")
            return "ok"

    assert _exec(Q()) == "ok" and Q.calls == 2

    class Dead:
        def execute(self):
            raise httpx.ConnectError("down")

    with pytest.raises(httpx.ConnectError):
        _exec(Dead())


def test_list_rows_cached_until_a_write(monkeypatch):
    import app.supabase_store as ss
    calls = []

    class Q:
        def __init__(self, op): self.op = op
        def select(self, *_): return Q("select")
        def update(self, *_): return Q("update")
        def eq(self, *_): return self
        def execute(self):
            calls.append(self.op)
            return type("R", (), {"data": []})()

    class C:
        def table(self, _): return Q("table")

    monkeypatch.setattr(ss, "_client", lambda url, key: C())
    ss._changed()
    s = ss.SupabaseStore("u", "k")
    s.list_rows(); s.list_rows()
    assert calls == ["select"]
    s.update_row("m", name="x")
    s.list_rows()
    assert calls == ["select", "update", "select"]
