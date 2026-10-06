import os
import pytest
from app.store import ModelRow

pytestmark = pytest.mark.skipif(
    not (os.environ.get("SUPABASE_URL") and os.environ.get("SUPABASE_SERVICE_ROLE_KEY")),
    reason="Supabase credentials not configured")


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
