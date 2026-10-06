from __future__ import annotations
import json
from dataclasses import asdict
from pathlib import Path
from .store import ModelRow


class LocalStore:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def _load(self) -> dict:
        return json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {"rows": {}}

    def _save(self, data: dict) -> None:
        self.path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def list_rows(self) -> list[ModelRow]:
        return [ModelRow(**r) for r in self._load()["rows"].values()]

    def get_row(self, model_id: str) -> ModelRow | None:
        r = self._load()["rows"].get(model_id)
        return ModelRow(**r) if r else None

    def insert_row(self, row: ModelRow) -> None:
        d = self._load(); d["rows"][row.id] = asdict(row); self._save(d)

    def update_row(self, model_id: str, **fields) -> None:
        d = self._load()
        if model_id in d["rows"]:
            d["rows"][model_id].update(fields); self._save(d)

    def delete_row(self, model_id: str) -> None:
        d = self._load(); d["rows"].pop(model_id, None); self._save(d)

    def set_default(self, media_type: str, model_id: str) -> None:
        d = self._load()
        for rid, r in d["rows"].items():
            if r["media_type"] == media_type:
                r["is_default"] = (rid == model_id)
        self._save(d)
