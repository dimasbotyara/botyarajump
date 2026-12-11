# 🦘 botyarajump

> **A juice-infused Doodle Jump–style platformer with 9 game modes, skin passives, daily quests, a story campaign, and a built-in level editor.** Pure Pygame-CE, zero engine bloat.

![Python CI](https://github.com/dimasbotyara/botyarajump/actions/workflows/python-app.yml/badge.svg)
![Python 3.10](https://img.shields.io/badge/python-3.10-blue.svg)
![Python 3.11](https://img.shields.io/badge/python-3.11-blue.svg)
![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)
![Pygame-CE](https://img.shields.io/badge/Engine-Pygame--CE%202.5%2B-green.svg)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-orange.svg)
![License](https://img.shields.io/badge/License-MIT-purple.svg)
![Version](https://img.shields.io/badge/version-1.1.0-blue.svg)

---

## ✨ Features

### 🎮 9 Unique Endless Game Modes
Every mode flips the formula:

| Mode | Twist |
|------|-------|
| 🌟 **Classic** | The timeless balance — all powerups, no surprises |
| 🌋 **Rising Lava** | Escape molten lava climbing from below |
| 🌑 **Dark Hunt** | Pitch-dark world with a flashlight spotlight around you |
| 🌀 **Gravity Chaos** | Gravity shifts every 15s — moon, heavy, hyper speed |
| ⏱️ **Time Attack** | 30-second clock; gain time by jumping, coins, and kills |
| 💀 **Hardcore** | No powerups, no shields (skins included), wider gaps |
| 🪞 **Mirror World** | Reversed controls to melt your brain |
| 👾 **Boss Mayhem** | UFOs and shooting clouds everywhere |
| 🧊 **Ice Avalanche** | Slippery platforms + falling icicles |

### 🎭 Skin Passive Abilities
Each skin isn't just cosmetic — it changes how you play:

- 🥷 **Ninja** — mid-air **Double Jump**
- 🪙 **Gold** — coin magnet + 25% extra coins
- 👻 **Ghost** — free **shield** that absorbs one lethal hit
- 🤖 **Robot** — rapid-fire **laser blaster**
- 🌈 **Rainbow** — +15% jump velocity
- ⚡ **Neon** — +25% movement speed
- 🧊 **Blue** — immune to ice platform slipping

Mix and match with the mode of your choice — Hardcore + Ghost is a completely different game from Classic + Neon.

### 📅 Daily Quests
3 unique challenges generated every day, each worth coin rewards. Come back daily — the quests rotate.

### 🧊 8+ Interactive Platform Types
- **Normal** — the reliable bread and butter
- **Moving** — slides horizontally
- **Breakable** — one jump and it's gone
- **Disappearing** — vanishes after you touch it
- **Spring** — super jump
- **Ice** — slippery (unless you're Blue skin)
- **Sand** — collapses after a short delay
- **Conveyor** — pushes you sideways
- **Portal** — teleports you across the level

### 📜 Story Mode + Level Editor
- **Story Mode** — a real 5-chapter campaign with hand-tuned procedural levels: ~1 minute for Chapter 1, ~3 minutes for the finale
- A progress bar at the top shows how much of the chapter you have climbed; reach the flag to finish
- Chapters unlock by playing: finish one, or at least get **50%** of the way up
- Star ratings per chapter (speed-based), saved best result
- **Level Editor** — grid-based builder with undo, adjustable brush width and a built-in control cheat-sheet (`F1`)
- Ship with `levels/level_1.json` through `level_5.json`, plus a `custom_levels/` folder for your own creations
- Share your levels as plain JSON

### 🔊 Sound
- 60+ CC0 sound effects from Kenney's **Digital Audio** pack — coins, powerups, stomps, springs, breaking platforms, boosters, shots, UI clicks, chapter completion
- Every event picks a **random variant**, so nothing turns into a metronome
- Master volume sits at **32%** by default and is adjustable in **Settings → Sound volume** (a preview plays when you let go of the slider)

### ⌨️ Real key prompts
- Control bindings are drawn with the **Kenney Input Prompts** key-cap font (`assets/prompts/`), so arrows, Space, Shift, F-keys and letters look like actual keyboard keys instead of text — or tofu squares

### 🎨 Juice & Visuals
- **Dynamic squash & stretch** body deformation
- **Camera screen shake** on impacts
- **Trail effects** and custom **particle systems** (`particles.py`)
- **Combo system** (`combo.py`) for chained jumps
- **Coins** with pickup effects (`coins.py`)
- **Powerups** and **boosters** — 4 booster slots bound to `1`–`4`

### 🏆 Progression
- **Achievements** system (`achievements.py`)
- **Shop** with skin unlocks (`shop.py`)
- Persistent `save_data.json` keeps your coins, unlocks, and progress
- **Daily quest tracking**

### 🌍 Localization
- **EN / RU** translation out of the box (`localization.py`)

### 🎛️ Fully Remappable Controls
Everything bindable in Settings — including the four booster hotkeys.

### 🖥️ Fixed-Size Window
The game is not manually resizable — the window size is picked from presets in **Settings → Window size** (360×600 up to 900×1500), or use fullscreen. All physics runs on a fixed 480×800 design surface, so levels play identically at any window size.

---

## 🚀 Quick Start

### 🚀 One-Click Launchers

```bash
./run.sh          # Linux / macOS
run.bat           # Windows (CMD)
.\run.ps1         # Windows (PowerShell)
```

### 📦 Manual Installation

```bash
git clone https://github.com/dimasbotyara/botyarajump.git
cd botyarajump

python -m venv .venv
source .venv/bin/activate       # Linux / macOS
# .venv\Scripts\activate        # Windows

pip install -r requirements.txt
python main.py
```

**Requires:** Python 3.10+ and **Pygame-CE 2.5+** (Community Edition).

---

## 🎮 Default Controls

| Action | Primary | Secondary |
| :--- | :---: | :---: |
| **Move Left** | `←` | `A` |
| **Move Right** | `→` | `D` |
| **Shoot Blaster** | `↑` | `W` |
| **Pause / Resume** | `Esc` | `P` |
| **Use Boosters** | `1` `2` `3` `4` | remappable |

> 💡 Everything can be rebound in **Settings**.

---

## 📂 Project Structure

```
botyarajump/
├── main.py              # 🎯 Entry point
├── game.py              # Main loop, states, game-mode controller
├── player.py            # Physics, skin passives, squash & stretch
├── platforms.py         # 9 platform types + procedural generator
├── enemies.py           # Snakes, UFOs, clouds — AI + collisions
├── powerups.py          # In-run powerups
├── boosters.py          # Active boosters (1-4 keys)
├── coins.py             # Coin pickup logic + magnet
├── combo.py             # Combo chain tracker
├── camera.py            # Camera, shake, parallax
├── particles.py         # Trail, portal, stomp emitters
├── renderer.py          # All drawing routines
├── ui.py                # Menus, mode select, HUD, buttons
├── icons.py             # Bundled Lucide icon set (ISC)
├── keyprompts.py        # Kenney key-cap prompts for control bindings
├── audio.py             # Sound effects (Kenney Digital Audio, CC0)
├── level_editor.py      # Grid level builder (undo, brush width, help)
├── story_mode.py        # Campaign generation, progression + stars
├── daily_quests.py      # Daily challenge generator & tracking
├── achievements.py      # Achievement tracker
├── shop.py              # Skin shop + passive abilities
├── settings.py          # SaveManager & config persistence
├── localization.py      # EN / RU strings
├── utils.py             # Shared helpers
├── assets/fonts/        # Nunito, Comfortaa, JetBrains Mono, Noto Emoji (OFL)
├── assets/icons/        # lucide.ttf + codepoints + ISC license
├── assets/prompts/      # Kenney keyboard prompts (CC0)
├── assets/audio/        # Kenney digital audio (CC0)
├── levels/              # 📁 level_1.json … level_5.json
├── custom_levels/       # 📁 your own creations
├── save_data.json       # Auto-generated progress
├── run.sh / .bat / .ps1 # Launchers
├── requirements.txt
└── LICENSE
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Language** | Python 3.10+ |
| **Engine** | Pygame-CE 2.5+ |
| **Physics** | Custom (squash & stretch, dynamic gravity) |
| **Data** | JSON (levels, save file, custom levels) |
| **i18n** | Built-in (EN / RU) |

Zero external Python dependencies beyond `pygame-ce` — everything else is hand-rolled.

---

## 🔧 Customization

### Creating your own levels
Use the **in-game Level Editor**: pick a tool on the left, click (or drag) in the grid to paint, right-click to erase, `[` / `]` change the platform width, `Ctrl+Z` undoes and `F1` shows every control. Hit the ▶ button to play-test instantly; levels export as JSON to `custom_levels/` and can be shared as plain text.

### Adding a new game mode
Each mode is a config block in `game.py`. Copy a mode's dict, tweak the gravity / powerup rules / enemy density, and add it to the mode-select list in `ui.py`.

### Adding a new skin passive
Add an entry to `shop.py`, then read it in `player.py` at runtime to change jump velocity, speed, double-jump availability, etc.

### Tweaking juice
`particles.py`, `camera.py`, and `player.py` hold all the squash/stretch, shake, and trail parameters.

---

## 🐛 Troubleshooting

**`pygame` module not found**
- Install **pygame-ce**, not the original pygame: `pip install pygame-ce`. The project relies on CE-specific rendering.

**`run.sh` permission denied**
- `chmod +x run.sh`

**High scores aren't saving**
- Saves live in your OS config directory (`%APPDATA%\botyarajump` on Windows, `~/.config/botyarajump` on Linux, `~/Library/Application Support/botyarajump` on macOS). Check that it is writable.
- Saves are written atomically and a `.bak` copy is kept. If the main file is ever corrupt, it is restored from the backup automatically; the broken file is preserved as `save_data.json.corrupt`.

**Level editor crashes on save**
- Make sure `custom_levels/` exists. The launchers create it automatically, but manual installs might skip it.

**Story mode stars wrong after editing levels**
- Stars are stored per chapter in `save_data.json`. Delete the file to reset progress. Bundled chapters are regenerated automatically whenever their layout version changes (`LEVEL_VERSION` in `story_mode.py`).

---

## 🧪 Tests

The project ships a headless test suite (physics, platform collisions, game modes, save-file recovery, localization, story campaign geometry and unlocking, window presets, icon and key-prompt coverage, sound loading/volume, per-mode retry, editor undo and editor test runs):

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

Tests run with the dummy SDL drivers, so no display or sound device is needed.

---

## 📜 Credits & Licenses

Everything the game uses is credited **inside the game** — open **Credits** (Титры) on the main menu, right above *Quit*. Every row is a link that opens the original project in your browser. The same list lives here:

| Asset | Source | License |
|---|---|---|
| **pygame-ce** (engine) | [pyga.me](https://pyga.me) | LGPL-2.1 |
| **Python** | [python.org](https://www.python.org) | PSF-2.0 |
| **pyperclip** (clipboard) | [asweigart/pyperclip](https://github.com/asweigart/pyperclip) | BSD-3-Clause |
| **Icons** (`assets/icons/lucide.ttf`) | [Lucide](https://lucide.dev) icon set | ISC — see `assets/icons/LICENSE-Lucide.txt` |
| **Nunito** (body / UI) | [googlefonts/nunito](https://github.com/googlefonts/nunito) | SIL OFL 1.1 |
| **Comfortaa** (titles) | [googlefonts/comfortaa](https://github.com/googlefonts/comfortaa) | SIL OFL 1.1 |
| **JetBrains Mono** (numbers / HUD) | [JetBrains/JetBrainsMono](https://github.com/JetBrains/JetBrainsMono) | SIL OFL 1.1 |
| **Noto Emoji** (emoji fallback) | [googlefonts/noto-emoji](https://github.com/googlefonts/noto-emoji) | SIL OFL 1.1 |
| **Keyboard prompts** (`assets/prompts/`) | [Kenney Input Prompts](https://kenney.nl/assets/input-prompts) | CC0 1.0 |
| **Sound effects** (`assets/audio/`) | [Kenney Digital Audio](https://kenney.nl/assets/digital-audio) | CC0 1.0 |

The licence texts live next to the files (`assets/fonts/OFL-*.txt`, `assets/icons/LICENSE-Lucide.txt`, `assets/prompts/LICENSE-Kenney-InputPrompts.txt`, `assets/audio/kenney_digital-audio/License.txt`). See [CHANGELOG.md](CHANGELOG.md) for what changed in each version.

---

## 🚧 Roadmap

- ✅ 9 endless modes
- ✅ Daily quests
- ✅ Skin passives
- ✅ Story campaign
- ✅ Level editor
- ⬜ Community level browser (via URL paste)
- ⬜ More skins

---

## ⚠️ Disclaimer

This is a **fan-made platformer inspired by Doodle Jump**. Not affiliated with the original creators. All art, code, and audio in this repo are original or properly licensed — see `LICENSE`.

---

## 📜 License

Distributed under the **MIT License**. See [LICENSE](LICENSE).

---

## 💖 Acknowledgements

- Built with **[Pygame-CE](https://pyga.me)** (Community Edition)
- Inspired by the classic **Doodle Jump**

---

## 👤 Author

**dimasbotyara** — [@dimasbotyara](https://github.com/dimasbotyara)

Made with 🦘, ☕, and an unhealthy love for squash & stretch.

---

<div align="center">

**If you bounced your way to a new high score, drop a ⭐**

</div>
