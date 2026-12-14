"""Save/load of game progress to a JSON file."""
import json
import os
import sys

# When frozen into an .exe (PyInstaller onefile), __file__ lives in a temp
# extraction dir — save next to the actual exe/script instead.
if getattr(sys, "frozen", False):
    _BASE_DIR = os.path.dirname(sys.executable)
else:
    _BASE_DIR = os.path.dirname(os.path.abspath(__file__))

SAVE_DIR = os.path.join(_BASE_DIR, "saves")
SAVE_PATH = os.path.join(SAVE_DIR, "save.json")


def save(balance: int, click_level: int, passive_level: int,
         owned_skins: list[str] | None = None,
         selected_skin: str = "skin_1") -> None:
    """Write current progress to disk. Silently ignores write errors."""
    try:
        os.makedirs(SAVE_DIR, exist_ok=True)
        data = {
            "balance": balance,
            "click_level": click_level,
            "passive_level": passive_level,
            "owned_skins": list(owned_skins or ["skin_1"]),
            "selected_skin": selected_skin,
        }
        tmp_path = SAVE_PATH + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        os.replace(tmp_path, SAVE_PATH)  # atomic write, avoids corrupt saves
    except OSError:
        pass


def load() -> dict | None:
    """Return saved progress as {'balance', 'click_level', 'passive_level'}, or None."""
    try:
        with open(SAVE_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        owned_skins = data.get("owned_skins", ["skin_1"])
        if not isinstance(owned_skins, list):
            owned_skins = ["skin_1"]
        return {
            "balance": int(data["balance"]),
            "click_level": int(data["click_level"]),
            "passive_level": int(data["passive_level"]),
            "owned_skins": [str(skin) for skin in owned_skins],
            "selected_skin": str(data.get("selected_skin", "skin_1")),
        }
    except (OSError, ValueError, KeyError, TypeError):
        return None
