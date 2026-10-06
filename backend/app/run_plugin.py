"""Subprocess entry. Usage: python -m app.run_plugin <plugin_dir> <input_file>
Prints the handler result dict as JSON on stdout. All logs go to stderr."""
import contextlib
import importlib.util
import json
import sys
from pathlib import Path


def _load_predict(plugin_dir: Path):
    manifest = json.loads((plugin_dir / "manifest.json").read_text(encoding="utf-8"))
    entry_file, func = manifest["entrypoint"].split(":")
    spec = importlib.util.spec_from_file_location("plugin_handler",
                                                  plugin_dir / entry_file)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(plugin_dir))
    spec.loader.exec_module(mod)
    return getattr(mod, func), plugin_dir / manifest["weights"]


def main() -> int:
    plugin_dir = Path(sys.argv[1])
    input_file = Path(sys.argv[2])
    with contextlib.redirect_stdout(sys.stderr):
        predict, weights = _load_predict(plugin_dir)
        result = predict(str(input_file), str(weights))
    sys.stdout.write(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
