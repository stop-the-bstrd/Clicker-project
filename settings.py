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

# Colors — soft pastel yellow theme.
BG_COLOR = (250, 241, 194)
PANEL_COLOR = (244, 231, 190)
BAR_COLOR = (255, 247, 214)
TEXT_COLOR = (82, 70, 54)
MUTED_TEXT_COLOR = (145, 126, 94)
ACCENT_COLOR = (126, 159, 157)
CLICK_AREA_COLOR = (169, 190, 169)
CLICK_AREA_HOVER_COLOR = (187, 204, 181)
CLICK_AREA_PRESSED_COLOR = (145, 169, 151)
BUY_BUTTON_COLOR = (226, 211, 171)
BUY_BUTTON_AFFORDABLE_COLOR = (184, 202, 174)
BUY_BUTTON_AFFORDABLE_HOVER_COLOR = (198, 213, 187)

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


def passive_upgrade_name(level: int) -> str:
    """Return a stable display name for any passive upgrade level."""
    level = max(0, int(level))
    if level == 0:
        return "No income"
    if level <= MAX_MAIN_PASSIVE_LEVEL:
        return f"Income system {level}"
    return f"Infinite income core {level - MAX_MAIN_PASSIVE_LEVEL}"


SKINS = [
    {"id": "skin_1", "name": "Ocean", "price": 0, "color": (86, 156, 214), "effect": "none"},
    {"id": "skin_2", "name": "Mint", "price": 1000, "color": (70, 180, 130), "effect": "leaf"},
    {"id": "skin_3", "name": "Sunset", "price": 5000, "color": (230, 130, 80), "effect": "spark"},
    {"id": "skin_4", "name": "Violet", "price": 15000, "color": (150, 100, 210), "effect": "glow"},
    {"id": "skin_5", "name": "Ruby", "price": 40000, "color": (210, 75, 90), "effect": "heart"},
    {"id": "skin_6", "name": "Gold", "price": 100000, "color": (220, 175, 55), "effect": "star"},
    {"id": "skin_7", "name": "Aurora", "price": 250000, "color": (70, 190, 200), "effect": "spark"},
    {"id": "skin_8", "name": "Lavender", "price": 600000, "color": (180, 130, 220), "effect": "glow"},
    {"id": "skin_9", "name": "Lime", "price": 1500000, "color": (145, 205, 70), "effect": "leaf"},
    {"id": "skin_10", "name": "Royal", "price": 5000000, "color": (70, 95, 190), "effect": "snow"},
]
