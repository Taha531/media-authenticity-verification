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
        # optional regex for preview deployments, e.g. https://media-auth.*\.vercel\.app
        self.allowed_origin_regex = os.environ.get("ALLOWED_ORIGIN_REGEX") or None
        # any OpenAI-compatible chat API; default is Gemini's
        self.llm_base_url = os.environ.get(
            "LLM_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai")
        self.llm_api_key = os.environ.get("LLM_API_KEY", "")
        self.llm_model = os.environ.get("LLM_MODEL", "gemini-3.5-flash,gemini-3.5-flash-lite")
        # "none" skips Gemini's thinking step: about 3 s instead of 30 s. Empty = don't send.
        self.llm_reasoning_effort = os.environ.get("LLM_REASONING_EFFORT", "low")

    @property
    def fsvnet_src_dir(self):
        return (BACKEND_ROOT / self._fsvnet_src).resolve() if self._fsvnet_src else None

    def plugin_env(self) -> dict:
        env = {}
        if self._fsvnet_src:
            env["FSVNET_SRC"] = str((BACKEND_ROOT / self._fsvnet_src).resolve())
        if self._fsvnet_ckpts:
            env["FSVNET_CHECKPOINTS"] = str((BACKEND_ROOT / self._fsvnet_ckpts).resolve())
        env["FSVNET_RESULTS"] = str(self.results_dir)
        return env


settings = Settings()
