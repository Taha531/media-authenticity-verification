from __future__ import annotations
import time
from dataclasses import asdict
import httpx
from supabase import create_client
from .store import ModelRow

TABLE = "models"

# create_client builds gotrue/postgrest/httpx clients and is slow (seconds); a new
# SupabaseStore is made per request, so reuse the underlying client across requests.
_CLIENTS: dict = {}


def _client(url: str, key: str):
    c = _CLIENTS.get((url, key))
    if c is None:
        c = _CLIENTS[(url, key)] = create_client(url, key)
    return c


def _exec(query):
    """execute(), retried once when the pooled connection was dropped while idle
    (seen as WinError 10054 on the first request after a long video analysis)."""
    try:
        return query.execute()
    except (httpx.ConnectError, httpx.RemoteProtocolError):
        return query.execute()


# Every analysis lists the models to find the default, and a Supabase round trip from
# the laptop takes 1-10 s. Rows only change through the write methods below (which
# clear this), so cache the list in-process.
# ponytail: per-process cache; edits made straight in the Supabase dashboard show up
# after ROWS_TTL_S, and a second backend instance would not see this one's writes.
ROWS_TTL_S = 300
_ROWS: dict = {"at": 0.0, "rows": None}


def _changed():
    _ROWS["rows"] = None


class SupabaseStore:
    def __init__(self, url: str, key: str):
        self.client = _client(url, key)

    def _row(self, d: dict) -> ModelRow:
        return ModelRow(id=d["id"], name=d["name"], media_type=d["media_type"],
                        accepts=d.get("accepts") or [], version=d.get("version"),
                        entrypoint=d["entrypoint"], weights_file=d["weights_file"],
                        plugin_dir=d["plugin_dir"], enabled=d["enabled"],
                        is_default=d["is_default"],
                        created_at=str(d.get("created_at") or ""),
                        updated_at=str(d.get("updated_at") or ""))

    def list_rows(self) -> list[ModelRow]:
        if _ROWS["rows"] is None or time.monotonic() - _ROWS["at"] > ROWS_TTL_S:
            rows = [self._row(d) for d in _exec(self.client.table(TABLE).select("*")).data]
            _ROWS.update(at=time.monotonic(), rows=rows)
        return list(_ROWS["rows"])

    def get_row(self, model_id: str) -> ModelRow | None:
        res = _exec(self.client.table(TABLE).select("*").eq("id", model_id))
        return self._row(res.data[0]) if res.data else None

    def insert_row(self, row: ModelRow) -> None:
        _changed()
        _exec(self.client.table(TABLE).insert(asdict(row)))

    def update_row(self, model_id: str, **fields) -> None:
        _changed()
        _exec(self.client.table(TABLE).update(fields).eq("id", model_id))

    def delete_row(self, model_id: str) -> None:
        _changed()
        _exec(self.client.table(TABLE).delete().eq("id", model_id))

    def set_default(self, media_type: str, model_id: str) -> None:
        _changed()
        # unset others of this type first to respect the partial unique index, then set this one
        _exec(self.client.table(TABLE).update({"is_default": False}).eq("media_type", media_type))
        _exec(self.client.table(TABLE).update({"is_default": True}).eq("id", model_id))
