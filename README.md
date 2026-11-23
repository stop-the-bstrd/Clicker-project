# Desktop Clicker

A simple desktop clicker game built with Python and Pygame.

## Features
- Big click area in the center of the screen — each click adds to your balance.
- Total balance displayed at the top.
- Click upgrades on the right (each click gives more balance).
- Passive income upgrades on the right (balance per second).
- Upgrade prices increase with every purchase.
- Progress auto-saves to `saves/save.json` and reloads on launch.

## Setup

```bash
pip install -r requirements.txt
```

## Run

```bash
python main.py
```

## Build a standalone .exe

```bash
python -m PyInstaller --onefile --noconsole --name Clicker --clean main.py
```

The result is `dist/Clicker.exe` — double-click to play, no Python needed.
The save file is created in a `saves/` folder next to the .exe.

## Project layout

```
main.py          # entry point
settings.py      # window config, upgrade definitions, cost scaling
game.py          # game state, loop and rendering
savegame.py      # save/load to JSON
saves/           # save file location (created automatically)
```
