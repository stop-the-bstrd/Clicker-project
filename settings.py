"""Game configuration: window, colors, upgrade definitions and cost scaling."""

# Window. WIDTH/HEIGHT are the *reference* size the layout is designed for;
# the actual window can be any resolution — everything scales from it.
DEFAULT_WIDTH = 960
DEFAULT_HEIGHT = 600
WIDTH = DEFAULT_WIDTH
HEIGHT = DEFAULT_HEIGHT
FPS = 60
TITLE = "Desktop Clicker"

RESOLUTION_PRESETS = [
    (960, 600),
    (1280, 800),
    (1600, 900),
    (1920, 1080),
    (2560, 1440),
]

# Layout
SIDE_PANEL_WIDTH = 220
BALANCE_BAR_HEIGHT = 70
CLICK_AREA_RADIUS = 120

# Colors
BG_COLOR = (30, 33, 43)
PANEL_COLOR = (40, 44, 56)
BAR_COLOR = (26, 28, 37)
TEXT_COLOR = (235, 235, 235)
MUTED_TEXT_COLOR = (150, 155, 170)
ACCENT_COLOR = (86, 156, 214)
CLICK_AREA_COLOR = (86, 156, 214)
CLICK_AREA_HOVER_COLOR = (110, 180, 255)
CLICK_AREA_PRESSED_COLOR = (60, 120, 175)
BUY_BUTTON_COLOR = (60, 66, 84)
BUY_BUTTON_AFFORDABLE_COLOR = (70, 130, 90)
BUY_BUTTON_AFFORDABLE_HOVER_COLOR = (88, 155, 110)

# Economy
SAVE_INTERVAL = 5.0
PASSIVE_TICK_RATE = 10.0
MAX_MAIN_CLICK_LEVEL = 150
MAX_MAIN_PASSIVE_LEVEL = 150
# Compatibility names used by older callers.
MAX_CLICK_LEVEL = MAX_MAIN_CLICK_LEVEL
MAX_PASSIVE_LEVEL = MAX_MAIN_PASSIVE_LEVEL


def _scaled_integer(value: float) -> int:
    return max(1, int(value))


def click_upgrade_cost(level: int) -> int:
    """Return the cost of the next click level, including infinite mode."""
    level = max(0, int(level))
    if level <= MAX_MAIN_CLICK_LEVEL:
        return _scaled_integer(25 * (1.045 ** level))
    main_cost = 25 * (1.045 ** MAX_MAIN_CLICK_LEVEL)
    infinite_step = level - MAX_MAIN_CLICK_LEVEL
    return _scaled_integer(main_cost * (1.12 ** infinite_step))


def passive_upgrade_cost(level: int) -> int:
    """Return the cost of the next passive level, including infinite mode."""
    level = max(0, int(level))
    if level <= MAX_MAIN_PASSIVE_LEVEL:
        return _scaled_integer(50 * (1.05 ** level))
    main_cost = 50 * (1.05 ** MAX_MAIN_PASSIVE_LEVEL)
    infinite_step = level - MAX_MAIN_PASSIVE_LEVEL
    return _scaled_integer(main_cost * (1.13 ** infinite_step))


def click_power(level: int) -> int:
    """Return clicks gained per press at the given level."""
    level = max(0, int(level))
    if level <= MAX_MAIN_CLICK_LEVEL:
        return 1 + level
    return 1 + MAX_MAIN_CLICK_LEVEL + (level - MAX_MAIN_CLICK_LEVEL) * 2


def passive_income(level: int) -> int:
    """Return passive income per second at the given level."""
    level = max(0, int(level))
    if level <= MAX_MAIN_PASSIVE_LEVEL:
        return int(round(3 * (1.028 ** (level - 1)))) if level else 0
    main_income = passive_income(MAX_MAIN_PASSIVE_LEVEL)
    return main_income + (level - MAX_MAIN_PASSIVE_LEVEL) * max(1, main_income // 8)


def click_upgrade_name(level: int) -> str:
    """Return a stable display name for any active upgrade level."""
    level = max(0, int(level))
    if level == 0:
        return "Bare hands"
    if level <= MAX_MAIN_CLICK_LEVEL:
        return f"Click training {level}"
    return f"Infinite click mastery {level - MAX_MAIN_CLICK_LEVEL}"


MAX_CLICK_LEVEL = len(CLICK_UPGRADE_NAMES) - 1
MAX_PASSIVE_LEVEL = len(PASSIVE_INCOME_TABLE) - 1

# Skins
import os
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SKIN_IMAE_DIR = os.path.join(BASE_DIR, "assets", "skins")
SKINS = [
	{"id": "skin_1", "name": "Skin 1", "price": 10000, "image": "skin_1.png"}
	{"id": "skin_2", "name": "Skin 2", "price": 50000, "image": "skin_2.png"}
	{"id": "skin_3", "name": "Skin 3", "price": 150000, "image": "skin_3.png"}
	{"id": "skin_4", "name": "Skin 4", "price": 300000, "image": "skin_4.png"}
	{"id": "skin_5", "name": "Skin 5", "price": 700000, "image": "skin_5.png"}
	{"id": "skin_6", "name": "Skin 6", "price": 1000000, "image": "skin_6.png"}
	{"id": "skin_7", "name": "Skin 7", "price": 2000000, "image": "skin_7.png"}
	{"id": "skin_8", "name": "Skin 8", "price": 5000000, "image": "skin_8.png"}
	{"id": "skin_9", "name": "Skin 9", "price": 100000000, "image": "skin_9.png"}
	{"id": "skin_10", "name": "skin 10", "price": 100000000000, "image": "skin_10.png"}
]
