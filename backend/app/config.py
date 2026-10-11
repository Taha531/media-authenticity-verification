import os
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]


def _load_dotenv(path: Path) -> None:
    """Minimal .env loader (no dependency). Sets only keys not already in the
    environment, so real env vars still win over the file."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        os.environ.setdefault(key.strip(), val.strip())


_load_dotenv(BACKEND_ROOT / ".env")


class Settings:
    def __init__(self):
        self.plugins_root = BACKEND_ROOT / "models"
        self.admin_password = os.environ.get("ADMIN_PASSWORD", "changeme")
        self._fsvnet_src = os.environ.get("FSVNET_SRC", "")
        self._fsvnet_ckpts = os.environ.get("FSVNET_CHECKPOINTS", "")
        self.results_dir = (BACKEND_ROOT / os.environ.get(
            "FSVNET_RESULTS", "../Deepfake-Detection/results")).resolve()
        self.supabase_url = os.environ.get("SUPABASE_URL", "")
        self.supabase_key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")
        # comma-separated site origins allowed to call the API (add the Vercel URL here)
        self.allowed_origins = [o.strip() for o in os.environ.get(
            "ALLOWED_ORIGINS", "http://localhost:3000").split(",") if o.strip()]

    def plugin_env(self) -> dict:
        env = {}
        if self._fsvnet_src:
            env["FSVNET_SRC"] = str((BACKEND_ROOT / self._fsvnet_src).resolve())
        if self._fsvnet_ckpts:
            env["FSVNET_CHECKPOINTS"] = str((BACKEND_ROOT / self._fsvnet_ckpts).resolve())
        env["FSVNET_RESULTS"] = str(self.results_dir)
        return env


settings = Settings()
