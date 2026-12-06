"""Save/load of the window resolution to a JSON file."""
import json
import os
import sys

import settings as cfg

# When frozen into an .exe (PyInstaller onefile), __file__ lives in a temp
# extraction dir — save next to the actual exe/script instead.
if getattr(sys, "frozen", False):
    _BASE_DIR = os.path.dirname(sys.executable)
else:
    _BASE_DIR = os.path.dirname(os.path.abspath(__file__))

_SETTINGS_DIR = os.path.join(_BASE_DIR, "saves")
_SETTINGS_PATH = os.path.join(_SETTINGS_DIR, "settings.json")


def load_resolution() -> tuple[int, int]:
    """Return the saved resolution, or the default one if missing/corrupt."""
    try:
        with open(_SETTINGS_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        width = int(data["width"])
        height = int(data["height"])
        if width >= 320 and height >= 240:
            return width, height
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return cfg.DEFAULT_WIDTH, cfg.DEFAULT_HEIGHT


def save_resolution(width: int, height: int) -> None:
    """Write the resolution to disk. Silently ignores write errors."""
    try:
        os.makedirs(_SETTINGS_DIR, exist_ok=True)
        data = {"width": int(width), "height": int(height)}
        tmp_path = _SETTINGS_PATH + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        os.replace(tmp_path, _SETTINGS_PATH)  # atomic write, avoids corrupt saves
    except OSError:
        pass
