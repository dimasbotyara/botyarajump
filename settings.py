"""
botyarajump - Settings Manager
Handles loading/saving all game settings and save data.
"""

import json
import os
import shutil
import sys
import tempfile

APP_NAME = "botyarajump"


def get_resource_path(relative_path):
    """Get absolute path to bundled resource (works in dev and PyInstaller)."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)


def get_config_dir():
    """Get OS-appropriate configuration/data directory for the application."""
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or os.path.expanduser("~\\AppData\\Roaming")
    elif sys.platform == "darwin":
        base = os.path.expanduser("~/Library/Application Support")
    else:
        base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(base, APP_NAME)


# User config & data paths (stored in OS config directory)
CONFIG_DIR = get_config_dir()
SAVE_FILE = os.path.join(CONFIG_DIR, "save_data.json")
BACKUP_FILE = SAVE_FILE + ".bak"
CUSTOM_LEVELS_DIR = os.path.join(CONFIG_DIR, "custom_levels")


def get_backup_path():
    """Backup file path, derived at call time so SAVE_FILE stays patchable."""
    return SAVE_FILE + ".bak"


# Bundled resources path
STORY_LEVELS_DIR = get_resource_path("levels")

# Ensure user directories exist (never crash on read-only environments)
for _directory in (CONFIG_DIR, CUSTOM_LEVELS_DIR):
    try:
        os.makedirs(_directory, exist_ok=True)
    except OSError:
        pass

# Screen defaults
DEFAULT_WIDTH = 480
DEFAULT_HEIGHT = 800

# Selectable window sizes (all keep the 3:5 aspect ratio of the virtual screen,
# so there is never any letterboxing; the game surface is always 480x800).
WINDOW_RESOLUTIONS = [
    (360, 600),
    (480, 800),
    (600, 1000),
    (720, 1200),
    (900, 1500),
]

# Physics defaults
GRAVITY = 0.5
PLAYER_JUMP_VELOCITY = -12
PLAYER_SPEED = 6
PLAYER_MAX_FALL_SPEED = 15

# Platform defaults
PLATFORM_WIDTH = 70
PLATFORM_HEIGHT = 15
PLATFORM_COUNT_BASE = 8

# Difficulty multipliers
# NOTE on spawn chances: they are rolled once per spawn-check step
# (coins every 80 px of climb, enemies every 100 px), roughly once per
# platform. The old values (coins 0.07-0.15, enemies 0.03-0.10) meant about
# one coin per 1000 px and one enemy per 1700+ px on Normal — coins and
# monsters were so rare that the "collect 30 coins" daily quest was almost
# impossible and most screens had nothing on them. The values below target
# roughly 3-5 coin spawns (plus clusters) and 1-2 enemies per 1000 px.
DIFFICULTY_SETTINGS = {
    "easy": {
        "enemy_spawn_chance": 0.08,
        "breakable_chance": 0.08,
        "disappearing_chance": 0.03,
        "moving_chance": 0.1,
        "spring_chance": 0.08,
        "ice_chance": 0.06,
        "sand_chance": 0.04,
        "conveyor_chance": 0.05,
        "portal_chance": 0.04,
        "coin_spawn_chance": 0.40,
        "enemy_speed_mult": 0.7,
        "platform_gap_mult": 0.85,
        "score_mult": 0.8
    },
    "normal": {
        "enemy_spawn_chance": 0.16,
        "breakable_chance": 0.12,
        "disappearing_chance": 0.06,
        "moving_chance": 0.15,
        "spring_chance": 0.06,
        "ice_chance": 0.08,
        "sand_chance": 0.07,
        "conveyor_chance": 0.08,
        "portal_chance": 0.03,
        "coin_spawn_chance": 0.32,
        "enemy_speed_mult": 1.0,
        "platform_gap_mult": 1.0,
        "score_mult": 1.0
    },
    "hard": {
        "enemy_spawn_chance": 0.24,
        "breakable_chance": 0.18,
        "disappearing_chance": 0.1,
        "moving_chance": 0.2,
        "spring_chance": 0.04,
        "ice_chance": 0.10,
        "sand_chance": 0.12,
        "conveyor_chance": 0.10,
        "portal_chance": 0.02,
        "coin_spawn_chance": 0.24,
        "enemy_speed_mult": 1.4,
        "platform_gap_mult": 1.2,
        "score_mult": 1.5
    }
}

# Booster defaults
BOOSTER_COOLDOWN = 15.0  # seconds, shared cooldown
BOOSTER_TYPES = {
    "super_jump": {
        "duration": 0,  # instant
        "price": 50
    },
    "shield": {
        "duration": 5.0,
        "price": 80
    },
    "slowmo": {
        "duration": 3.0,
        "price": 60
    },
    "bomb": {
        "duration": 0,  # instant
        "price": 100
    }
}

# Shop items
SHOP_SKINS = {
    "default": {"price": 0, "name_key": "skin_default"},
    "red": {"price": 50, "name_key": "skin_red"},
    "blue": {"price": 50, "name_key": "skin_blue"},
    "gold": {"price": 150, "name_key": "skin_gold"},
    "neon": {"price": 200, "name_key": "skin_neon"},
    "pixel": {"price": 100, "name_key": "skin_pixel"},
    "ghost": {"price": 250, "name_key": "skin_ghost"},
    "rainbow": {"price": 300, "name_key": "skin_rainbow"},
    "ninja": {"price": 200, "name_key": "skin_ninja"},
    "robot": {"price": 350, "name_key": "skin_robot"}
}

SHOP_TRAILS = {
    "none": {"price": 0, "name_key": "trail_none"},
    "fire": {"price": 100, "name_key": "trail_fire"},
    "stars": {"price": 100, "name_key": "trail_stars"},
    "rainbow": {"price": 150, "name_key": "trail_rainbow"},
    "bubbles": {"price": 80, "name_key": "trail_bubbles"},
    "snow": {"price": 120, "name_key": "trail_snow"},
    "hearts": {"price": 130, "name_key": "trail_hearts"},
    "lightning": {"price": 200, "name_key": "trail_lightning"}
}

SHOP_THEMES = {
    "day": {"price": 0, "name_key": "theme_day"},
    "night": {"price": 100, "name_key": "theme_night"},
    "sunset": {"price": 120, "name_key": "theme_sunset"},
    "space": {"price": 200, "name_key": "theme_space"},
    "forest": {"price": 150, "name_key": "theme_forest"},
    "ocean": {"price": 150, "name_key": "theme_ocean"},
    "candy": {"price": 180, "name_key": "theme_candy"},
    "lava": {"price": 250, "name_key": "theme_lava"}
}


def get_default_save_data():
    """Return default save data structure."""
    return {
        "high_score": 0,
        "coins": 0,
        "settings": {
            "language": "en",
            "music_volume": 0.7,
            "sfx_volume": 1.0,
            "hud_opacity": 255,
            "sound_volume": 32,
            "controls": {
                "left": ["K_LEFT", "K_a"],
                "right": ["K_RIGHT", "K_d"],
                "shoot": ["K_UP", "K_w"],
                "pause": ["K_ESCAPE", "K_p"],
                "booster_1": ["K_1", ""],
                "booster_2": ["K_2", ""],
                "booster_3": ["K_3", ""],
                "booster_4": ["K_4", ""]
            },
            "fullscreen": False,
            "resolution": [DEFAULT_WIDTH, DEFAULT_HEIGHT],
            "difficulty": "normal",
            "show_fps": False
        },
        "unlocks": {
            "skins": ["default"],
            "trails": ["none"],
            "themes": ["day"],
            "boosters": []
        },
        "equipped": {
            "skin": "default",
            "trail": "none",
            "theme": "day",
            "boosters": ["", "", "", ""]
        },
        "statistics": {
            "total_jumps": 0,
            "total_games": 0,
            "total_kills": 0,
            "total_coins_collected": 0,
            "total_coins_spent": 0,
            "total_platforms_landed": 0,
            "total_breakable_broken": 0,
            "total_playtime_seconds": 0.0,
            "highest_combo": 0,
            "max_height_reached": 0,
            "powerups_used": {
                "spring": 0,
                "jetpack": 0,
                "blaster": 0,
                "shield": 0,
                "magnet": 0
            },
            "enemies_killed_by_type": {
                "slug": 0,
                "bat": 0,
                "black_hole": 0,
                "ghost": 0,
                "red_ball": 0,
                "snake": 0,
                "evil_cloud": 0,
                "ufo": 0
            },
            "deaths": 0,
            "boosters_used": 0
        },
        "achievements": {},
        "mode_high_scores": {
            "classic": 0,
            "lava": 0,
            "dark": 0,
            "gravity": 0,
            "time_attack": 0,
            "hardcore": 0,
            "mirror": 0,
            "boss": 0,
            "ice": 0
        },
        "story_progress": {
            "unlocked_level": 1,
            "stars": {
                "1": 0,
                "2": 0,
                "3": 0,
                "4": 0,
                "5": 0
            }
        },
        # Custom levels completed by the player, keyed by level file path:
        # {path: {"name": str, "best_time": float, "times_beaten": int}}
        "custom_levels_beaten": {}
    }


def deep_merge(base, override):
    """Deep merge override into base, keeping base keys that don't exist in override."""
    result = base.copy()
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = value
    return result


class SaveManager:
    """Manages loading and saving game data."""

    def __init__(self):
        self.data = get_default_save_data()
        self.load()

    def load(self):
        """Load save data from file, merging with defaults.

        Falls back to the ``.bak`` copy if the main file is missing or corrupt,
        so a crash in the middle of a write can no longer wipe all progress.
        """
        backup_path = get_backup_path()
        for path in (SAVE_FILE, backup_path):
            if not os.path.exists(path):
                continue
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    loaded = json.load(f)
                if not isinstance(loaded, dict):
                    raise ValueError("save file root is not a JSON object")
                self.data = deep_merge(get_default_save_data(), loaded)
                if path == backup_path:
                    print("Warning: main save file unreadable, restored from backup")
                    self.save()
                return
            except (json.JSONDecodeError, IOError, KeyError, TypeError, ValueError) as e:
                print(f"Warning: Could not load save file '{path}': {e}")

        # Nothing usable: keep the broken file around for inspection, then start fresh
        if os.path.exists(SAVE_FILE):
            try:
                shutil.copyfile(SAVE_FILE, SAVE_FILE + ".corrupt")
            except OSError:
                pass
        self.data = get_default_save_data()
        self.save()

    def save(self):
        """Save data atomically.

        Writes to a temp file in the same directory, fsyncs it, rotates the
        previous save to ``.bak`` and only then replaces the real file with
        ``os.replace``. A crash or power loss can no longer leave a half-written
        JSON that destroys the player's progress.
        """
        directory = os.path.dirname(SAVE_FILE) or "."
        tmp_path = None
        try:
            os.makedirs(directory, exist_ok=True)

            fd, tmp_path = tempfile.mkstemp(prefix=".save_data_", suffix=".tmp",
                                            dir=directory)
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2, ensure_ascii=False)
                f.flush()
                os.fsync(f.fileno())

            if os.path.exists(SAVE_FILE):
                try:
                    shutil.copyfile(SAVE_FILE, get_backup_path())
                except OSError:
                    pass  # A stale backup is better than a failed save

            os.replace(tmp_path, SAVE_FILE)
            tmp_path = None
        except (OSError, TypeError, ValueError) as e:
            print(f"Warning: Could not save file: {e}")
        finally:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass

    # --- Convenience getters/setters ---

    @property
    def save_data(self):
        return self.data

    @property
    def settings(self):
        return self.data["settings"]

    @property
    def statistics(self):
        return self.data["statistics"]

    @property
    def unlocks(self):
        return self.data["unlocks"]

    @property
    def equipped(self):
        return self.data["equipped"]

    def get_mode_high_score(self, mode_id):
        """Get high score for a specific mode."""
        scores = self.data.get("mode_high_scores", {})
        return scores.get(mode_id, 0)

    def set_mode_high_score(self, mode_id, score):
        """Set high score for a specific mode if higher."""
        if "mode_high_scores" not in self.data:
            self.data["mode_high_scores"] = {}
        curr = self.data["mode_high_scores"].get(mode_id, 0)
        if score > curr:
            self.data["mode_high_scores"][mode_id] = score
            self.save()
            return True
        return False

    @property
    def story_progress(self):
        return self.data["story_progress"]

    @property
    def high_score(self):
        return self.data["high_score"]

    @high_score.setter
    def high_score(self, value):
        self.data["high_score"] = value

    @property
    def coins(self):
        return self.data["coins"]

    @coins.setter
    def coins(self, value):
        self.data["coins"] = value

    def get_language(self):
        lang = self.settings.get("language", "en")
        # A corrupt/hand-edited save could hold anything here (even an
        # unhashable list, which would crash every get_text() call).
        return lang if lang in ("en", "ru") else "en"

    def set_language(self, lang):
        self.settings["language"] = lang
        self.save()

    def get_difficulty(self):
        return self.settings.get("difficulty", "normal")

    def get_difficulty_settings(self):
        diff = self.get_difficulty()
        return DIFFICULTY_SETTINGS.get(diff, DIFFICULTY_SETTINGS["normal"])

    def get_controls(self):
        return self.settings.get("controls", get_default_save_data()["settings"]["controls"])

    def set_control(self, action, slot, key_name):
        """Set a control binding. action='left', slot=0 or 1, key_name='K_LEFT'."""
        controls = self.get_controls()
        if action in controls:
            while len(controls[action]) <= slot:
                controls[action].append("")
            controls[action][slot] = key_name
            self.save()

    def get_sound_volume(self):
        """Sound effects volume in percent (0..100)."""
        try:
            return max(0, min(100, int(self.settings.get("sound_volume", 32))))
        except (TypeError, ValueError):
            return 32

    def set_sound_volume(self, value, persist=True):
        self.settings["sound_volume"] = max(0, min(100, int(value)))
        if persist:
            self.save()
        try:
            from audio import sound_manager
            sound_manager.set_volume(self.settings["sound_volume"] / 100.0)
        except Exception:
            pass

    def get_hud_opacity(self):
        return self.settings.get("hud_opacity", 255)

    def set_hud_opacity(self, value, persist=True):
        self.settings["hud_opacity"] = max(0, min(255, int(value)))
        if persist:
            self.save()

    def get_resolution(self):
        """Window size. Falls back to the default if the saved value is odd."""
        res = self.settings.get("resolution", [DEFAULT_WIDTH, DEFAULT_HEIGHT])
        try:
            res = (int(res[0]), int(res[1]))
        except (TypeError, ValueError, IndexError):
            return (DEFAULT_WIDTH, DEFAULT_HEIGHT)
        return res

    def set_resolution(self, width, height):
        self.settings["resolution"] = [int(width), int(height)]
        self.save()

    def get_resolution_index(self):
        """Index of the current window size within WINDOW_RESOLUTIONS."""
        current = self.get_resolution()
        if current in WINDOW_RESOLUTIONS:
            return WINDOW_RESOLUTIONS.index(current)
        return WINDOW_RESOLUTIONS.index((DEFAULT_WIDTH, DEFAULT_HEIGHT))

    def cycle_resolution(self, step=1):
        """Switch to the next selectable window size and return it."""
        index = (self.get_resolution_index() + step) % len(WINDOW_RESOLUTIONS)
        width, height = WINDOW_RESOLUTIONS[index]
        self.set_resolution(width, height)
        return (width, height)

    def is_fullscreen(self):
        return self.settings.get("fullscreen", False)

    def set_fullscreen(self, value):
        self.settings["fullscreen"] = value
        self.save()

    def get_music_volume(self):
        return self.settings.get("music_volume", 0.7)

    def get_sfx_volume(self):
        return self.settings.get("sfx_volume", 1.0)

    # --- Statistics ---

    def add_stat(self, key, amount=1):
        """Increment a statistic."""
        if key in self.statistics:
            self.statistics[key] += amount

    def add_nested_stat(self, category, key, amount=1):
        """Increment a nested statistic like enemies_killed_by_type.slug."""
        if category in self.statistics and isinstance(self.statistics[category], dict):
            if key not in self.statistics[category]:
                self.statistics[category][key] = 0
            self.statistics[category][key] += amount

    def set_stat_max(self, key, value):
        """Set statistic only if new value is higher."""
        if key in self.statistics:
            if value > self.statistics[key]:
                self.statistics[key] = value

    # --- Unlocks ---

    def unlock_item(self, category, item_id):
        """Unlock a shop item. category='skins','trails','themes','boosters'."""
        if category in self.unlocks:
            if item_id not in self.unlocks[category]:
                self.unlocks[category].append(item_id)
                self.save()

    def is_unlocked(self, category, item_id):
        """Check if item is unlocked."""
        if category in self.unlocks:
            return item_id in self.unlocks[category]
        return False

    def equip_item(self, category, item_id):
        """Equip an item. category='skin','trail','theme'."""
        if category in self.equipped:
            self.equipped[category] = item_id
            self.save()

    def equip_booster(self, slot, booster_id):
        """Equip a booster to slot 0-3."""
        if 0 <= slot < 4:
            boosters = self.equipped.get("boosters")
            if not isinstance(boosters, list):
                boosters = []
                self.equipped["boosters"] = boosters
            # Older saves may carry fewer than 4 slots (deep_merge replaces
            # the whole list), which used to IndexError here.
            while len(boosters) <= slot:
                boosters.append("")
            boosters[slot] = booster_id
            self.save()

    def spend_coins(self, amount):
        """Spend coins if enough. Returns True if successful."""
        if self.coins >= amount:
            self.coins -= amount
            self.add_stat("total_coins_spent", amount)
            self.save()
            return True
        return False

    def earn_coins(self, amount, persist=True):
        """Add coins. persist=False skips saving to disk (useful for frequent calls)."""
        self.coins += amount
        self.add_stat("total_coins_collected", amount)
        if persist:
            self.save()

    def add_coins(self, amount):
        """Add coins to save data (alias for earn_coins)."""
        self.earn_coins(amount, persist=True)

    # --- Achievements ---

    def unlock_achievement(self, achievement_id):
        """Mark achievement as unlocked. Returns True if newly unlocked."""
        if achievement_id not in self.data["achievements"]:
            import time
            self.data["achievements"][achievement_id] = {
                "unlocked": True,
                "timestamp": time.time()
            }
            self.save()
            return True
        return False

    def is_achievement_unlocked(self, achievement_id):
        return achievement_id in self.data["achievements"]

    # --- Story ---

    def complete_story_level(self, level_num, stars):
        """Mark story level as complete with star rating."""
        key = str(level_num)
        if key in self.story_progress["stars"]:
            if stars > self.story_progress["stars"][key]:
                self.story_progress["stars"][key] = stars
        # 6 means "everything completed" (used by the story achievements);
        # the UI clamps the playable range to 1..5.
        if level_num >= self.story_progress["unlocked_level"]:
            self.story_progress["unlocked_level"] = min(level_num + 1, 6)
        self.save()


# Global save manager instance
save_manager = SaveManager()