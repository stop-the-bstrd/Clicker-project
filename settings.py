"""Game configuration: window, colors, upgrade definitions and cost scaling."""

# Window. WIDTH/HEIGHT are the *reference* size the layout is designed for;
# the actual window can be any resolution — everything scales from it.
DEFAULT_WIDTH = 960
DEFAULT_HEIGHT = 600
WIDTH = DEFAULT_WIDTH
HEIGHT = DEFAULT_HEIGHT
FPS = 60
TITLE = "Desktop Clicker"

# Preset resolutions shown in the settings screen.
RESOLUTION_PRESETS = [
    (960, 600),
    (1280, 800),
    (1600, 900),
    (1920, 1080),
    (2560, 1440),
]

# Layout
SIDE_PANEL_WIDTH = 300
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
SAVE_INTERVAL = 5.0          # seconds between auto-saves
PASSIVE_TICK_RATE = 10.0     # passive income applied this many times per second


def click_upgrade_cost(level: int) -> int:
    """Cost of the NEXT click-power level, given the current level (0-based)."""
    return int(25 * (1.6 ** level))


def passive_upgrade_cost(level: int) -> int:
    """Cost of the NEXT passive-income level, given the current level (0-based)."""
    return int(50 * (1.7 ** level))


# Upgrade names for each level index (level 0 = base state before any purchase).
CLICK_UPGRADE_NAMES = [
    "Bare hands",
    "Firm tap",
    "Double click",
    "Iron finger",
    "Turbo click",
    "Cyber finger",
    "Quantum click",
]

# Passive income per second, indexed by upgrade level (level 0 = no income).
PASSIVE_INCOME_TABLE = [0, 3, 5, 10, 20, 40, 75]
PASSIVE_UPGRADE_NAMES = [
    "No income",
    "Slow drip",
    "Coin stream",
    "Money flow",
    "Gold river",
    "Cash tycoon",
    "Infinite vault",
]

MAX_CLICK_LEVEL = len(CLICK_UPGRADE_NAMES) - 1
MAX_PASSIVE_LEVEL = len(PASSIVE_INCOME_TABLE) - 1
