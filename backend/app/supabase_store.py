from __future__ import annotations
from dataclasses import asdict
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
        return [self._row(d) for d in self.client.table(TABLE).select("*").execute().data]

    def get_row(self, model_id: str) -> ModelRow | None:
        res = self.client.table(TABLE).select("*").eq("id", model_id).execute()
        return self._row(res.data[0]) if res.data else None

    def insert_row(self, row: ModelRow) -> None:
        self.client.table(TABLE).insert(asdict(row)).execute()

    def update_row(self, model_id: str, **fields) -> None:
        self.client.table(TABLE).update(fields).eq("id", model_id).execute()

    def delete_row(self, model_id: str) -> None:
        self.client.table(TABLE).delete().eq("id", model_id).execute()

    def set_default(self, media_type: str, model_id: str) -> None:
        # unset others of this type first to respect the partial unique index, then set this one
        self.client.table(TABLE).update({"is_default": False}).eq("media_type", media_type).execute()
        self.client.table(TABLE).update({"is_default": True}).eq("id", model_id).execute()
