from pathlib import Path

from .media import detect_media_type
from .registry import Registry
from .runner import run_plugin, PluginRunError


def analyze_file(path: Path, filename: str, registry: Registry,
                 plugin_env: dict | None = None) -> dict:
    media_type = detect_media_type(filename)
    if media_type is None:
        return {"error": "unsupported_type", "filename": filename,
                "message": "This file type is not supported (image, video or audio only)."}

    plugin = registry.default_for(media_type)
    if plugin is None:
        return {"error": "no_model", "media_type": media_type,
                "message": f"No {media_type} model is installed."}

    try:
        result = run_plugin(plugin["path"], path, extra_env=plugin_env)
    except PluginRunError as e:
        return {"error": "model_failed", "model": plugin["name"],
                "message": str(e) + (f": {e.stderr_tail}" if e.stderr_tail else ""),
                "stderr_tail": e.stderr_tail}

    return {"media_type": media_type, "model": plugin["name"], **result}
