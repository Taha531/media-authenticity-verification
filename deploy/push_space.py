"""Deploy the backend to the Hugging Face Space and copy its secrets from backend/.env.

Run from the repo root:  backend/.venv/Scripts/python.exe deploy/push_space.py
Needs HF_TOKEN (a Write token) in backend/.env. Secrets are sent to Hugging Face's
encrypted Space secrets, never into the Space's (public) files."""
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
import app.config  # noqa: E402,F401  (loads backend/.env into os.environ)

from huggingface_hub import HfApi  # noqa: E402

SPACE = os.environ.get("HF_SPACE", "Robo531/media-auth-backend")
DEFAULT_ORIGIN_REGEX = r"https://media-authenticity-verification[a-z0-9-]*\.vercel\.app"
SECRET_KEYS = ["ADMIN_PASSWORD", "SUPABASE_URL", "SUPABASE_SERVICE_ROLE_KEY", "LLM_BASE_URL",
               "LLM_API_KEY", "LLM_MODEL", "LLM_REASONING_EFFORT"]


def main():
    token = os.environ.get("HF_TOKEN")
    if not token:
        sys.exit("Add HF_TOKEN=<write token> to backend/.env first.")
    if os.environ.get("ADMIN_PASSWORD", "changeme") == "changeme":
        sys.exit("Set a real ADMIN_PASSWORD in backend/.env before going public.")
    api = HfApi(token=token)
    api.create_repo(SPACE, repo_type="space", space_sdk="docker", private=False, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp)
        for f in ("Dockerfile", "README.md", "requirements.txt"):
            shutil.copy(ROOT / "deploy" / "hf-space" / f, stage / f)
        shutil.copytree(ROOT / "backend" / "app", stage / "app",
                        ignore=shutil.ignore_patterns("__pycache__"))
        api.upload_folder(folder_path=str(stage), repo_id=SPACE, repo_type="space",
                          commit_message="Deploy backend")
    print("uploaded code to", SPACE)

    for key in SECRET_KEYS:
        if os.environ.get(key):
            api.add_space_secret(SPACE, key, os.environ[key])
    origins = os.environ.get("ALLOWED_ORIGINS", "http://localhost:3000")
    api.add_space_secret(SPACE, "ALLOWED_ORIGINS", origins)
    api.add_space_secret(SPACE, "ALLOWED_ORIGIN_REGEX",
                         os.environ.get("ALLOWED_ORIGIN_REGEX") or DEFAULT_ORIGIN_REGEX)
    print("secrets set:", ", ".join(k for k in SECRET_KEYS if os.environ.get(k)),
          "+ ALLOWED_ORIGINS, ALLOWED_ORIGIN_REGEX")
    owner, name = SPACE.split("/")
    print(f"Space page: https://huggingface.co/spaces/{SPACE}")
    print(f"API base:   https://{owner.lower()}-{name.lower()}.hf.space")


if __name__ == "__main__":
    main()
