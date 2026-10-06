from __future__ import annotations
from dataclasses import dataclass
from typing import Protocol


@dataclass
class ModelRow:
    id: str
    name: str
    media_type: str
    accepts: list[str]
    version: str | None
    entrypoint: str
    weights_file: str
    plugin_dir: str
    enabled: bool = True
    is_default: bool = False
    created_at: str = ""
    updated_at: str = ""


class Store(Protocol):
    def list_rows(self) -> list[ModelRow]: ...
    def get_row(self, model_id: str) -> ModelRow | None: ...
    def insert_row(self, row: ModelRow) -> None: ...
    def update_row(self, model_id: str, **fields) -> None: ...
    def delete_row(self, model_id: str) -> None: ...
    def set_default(self, media_type: str, model_id: str) -> None: ...


def get_store() -> Store:
    from .config import settings
    if settings.supabase_url and settings.supabase_key:
        from .supabase_store import SupabaseStore
        return SupabaseStore(settings.supabase_url, settings.supabase_key)
    from .local_store import LocalStore
    return LocalStore(settings.plugins_root / "registry.json")
