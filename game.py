"""
botyarajump - Game
Main game logic, state management, and gameplay loop.
"""

import pygame
import math
import random
import time
import json
import os

from settings import save_manager, DEFAULT_WIDTH, DEFAULT_HEIGHT, STORY_LEVELS_DIR
from audio import sound_manager
from credits import VERSION_TAG
from keyprompts import keyprompts
from localization import get_text
from renderer import font_manager, sprite_renderer
from camera import Camera
from player import Player
from platforms import PlatformManager
from enemies import EnemyManager
from powerups import PowerupManager
from coins import CoinManager
from boosters import BoosterManager
from combo import ComboSystem
from particles import ParticleSystem
from achievements import AchievementManager
from ui import UI, UIState
from shop import Shop
from utils import (
    create_surface_with_alpha, draw_text_with_alpha,
    format_time, key_name_to_key
)


class GameState:
    """Possible game states."""
    MENU = "menu"
    PLAYING = "playing"
    PAUSED = "paused"
    GAME_OVER = "game_over"
    STORY_PLAYING = "story_playing"
    EDITOR = "editor"


class Game:
    """Main game class. Manages everything."""

    def __init__(self):
        """Initialize the game."""
        pygame.init()

        # The game always renders on a fixed 480x800 surface; the window size
        # is a separate setting and only affects scaling. This keeps physics
        # and level design identical on every screen.
        self.virtual_w, self.virtual_h = DEFAULT_WIDTH, DEFAULT_HEIGHT
        self.screen_width = self.virtual_w
        self.screen_height = self.virtual_h

        # Window is fixed-size (no manual resizing); size comes from settings
        self.window_w, self.window_h = save_manager.get_resolution()
        self._fullscreen = save_manager.is_fullscreen()

        self.window = pygame.display.set_mode(
            self._window_size(), self._window_flags())
        self._update_mouse_transform()
        pygame.display.set_caption(f"botyarajump {VERSION_TAG}")

        # Internal drawing surface (fixed size)
        self.screen = pygame.Surface((self.virtual_w, self.virtual_h)).convert()

        # Reusable target for window scaling (never allocated per frame)
        self._scaled_buffer = None
        self._scaled_size = None

        sound_manager.init(save_manager.get_sound_volume() / 100.0)

        self.clock = pygame.time.Clock()
        self.running = True
        self.fps = 60

        # Game state
        self.state = GameState.MENU

        # Core systems
        self.camera = Camera(self.screen_width, self.screen_height)
        self.player = Player(
            self.screen_width // 2 - 20,
            self.screen_height - 100,
            self.screen_width
        )
        self.platform_manager = PlatformManager(self.screen_width, self.screen_height)
        self.enemy_manager = EnemyManager(self.screen_width, self.screen_height)
        self.powerup_manager = PowerupManager(self.screen_width, self.screen_height)
        self.coin_manager = CoinManager(self.screen_width, self.screen_height)
        self.booster_manager = BoosterManager()
        self.combo = ComboSystem()
        self.particles = ParticleSystem()
        self.achievement_manager = AchievementManager()

        # UI
        self.ui = UI(self.screen_width, self.screen_height)
        self.shop = Shop(self.screen_width, self.screen_height)

        # Level editor (lazy import)
        self._level_editor = None
        self.custom_level_info = None
        self.current_mode = "classic"

        # Score and game session. The total is height points plus kill
        # bonuses (_bonus_score); keeping them separate stops the height
        # part from silently eating bonuses every time it overtakes them.
        self.score = 0
        self._height_score = 0
        self._bonus_score = 0
        self.coins_this_game = 0
        self.game_start_time = 0
        self.session_playtime = 0

        # Story mode
        self.story_level = None
        self.story_level_data = None
        self.story_finish_y = 0

        # Custom level
        self.custom_level_data = None

        # Pause keys
        self._pause_keys = []
        self._update_pause_keys()

        # Achievement check timer
        self._last_ach_check = 0.0

        # Booster callback
        self.booster_manager.on_activate = self._on_booster_activate

        # First run - show language select
        if save_manager.data.get("achievements", {}) == {}:
            self.ui.state = UIState.LANGUAGE_SELECT
        else:
            self.ui.state = UIState.MAIN_MENU

        # FPS tracking
        self._fps_display = 0
        self._fps_timer = 0

    def _update_pause_keys(self):
        """Cache pause key bindings."""
        controls = save_manager.get_controls()
        self._pause_keys = []
        for key_name in controls.get("pause", ["K_ESCAPE", "K_p"]):
            k = key_name_to_key(key_name)
            if k is not None:
                self._pause_keys.append(k)

    # ------------------------------------------------------------------
    # Window handling
    # ------------------------------------------------------------------

    def _update_mouse_transform(self):
        """Tell the UI how the virtual surface is scaled inside the window."""
        from utils import set_mouse_transform

        scale = min(self.window_w / self.virtual_w,
                    self.window_h / self.virtual_h)
        scaled_w = self.virtual_w * scale
        scaled_h = self.virtual_h * scale
        set_mouse_transform(scale,
                            (self.window_w - scaled_w) / 2,
                            (self.window_h - scaled_h) / 2)

    def _window_flags(self):
        return pygame.FULLSCREEN if self._fullscreen else 0

    def _window_size(self):
        if self._fullscreen:
            info = pygame.display.Info()
            return (max(1, info.current_w), max(1, info.current_h))
        return save_manager.get_resolution()

    def apply_window_settings(self, fullscreen=None):
        """Re-create the window using the saved resolution / fullscreen flag."""
        if fullscreen is not None:
            self._fullscreen = bool(fullscreen)
        self.window_w, self.window_h = self._window_size()
        self._scaled_buffer = None
        self._scaled_size = None
        try:
            self.window = pygame.display.set_mode(
                (self.window_w, self.window_h), self._window_flags())
            self._update_mouse_transform()
        except pygame.error:
            # Fall back to a windowed default if the mode is unsupported
            self._fullscreen = False
            self.window_w, self.window_h = save_manager.get_resolution()
            self.window = pygame.display.set_mode(
                (self.window_w, self.window_h), 0)
            self._update_mouse_transform()

    def start_new_game(self, mode_id="classic"):
        """Start a new endless game with specified mode."""
        self.current_mode = mode_id
        self.state = GameState.PLAYING
        self.ui.state = UIState.PLAYING
        self.score = 0
        self._height_score = 0
        self._bonus_score = 0
        self.coins_this_game = 0
        self.game_start_time = time.time()
        self.session_playtime = 0
        self._last_ach_check = 0.0
        self.story_level = None
        self.story_level_data = None
        self.custom_level_data = None
        self.custom_level_info = None

        # Endless modes have no finish line. Without this reset the previous
        # custom/story level would keep firing its completion check here.
        self.level_has_finish = False
        self.story_finish_y = 0
        self.story_progress = 0.0
        self.story_max_progress = 0.0
        self.story_elapsed = 0.0

        # Reset mode parameters
        self.lava_y = self.screen_height
        self.time_left = 30.0
        self.gravity_timer = 15.0
        self.gravity_mode = "normal"
        self.icicle_timer = 0.0

        # Mode rules that must be known *before* systems are reset:
        # player.reset() re-applies skin passives, and manager resets re-read
        # the difficulty profile.
        self.player.shields_disabled = (mode_id == "hardcore")
        self.player.gravity_scale = 1.0
        self.player.speed_scale = 1.0
        self.platform_manager.set_mode(mode_id)

        # Reset all systems
        self.camera.reset()
        self.player.reset(
            self.screen_width // 2 - 20,
            self.screen_height - 100
        )
        self.platform_manager.reset()

        self.enemy_manager.reset()
        if mode_id == "boss":
            # Boss Mayhem: denser UFO/cloud spawns (applied after the reset,
            # which would otherwise overwrite it with the difficulty value).
            self.enemy_manager.spawn_chance = 0.34

        self.powerup_manager.reset()
        # Hardcore: no powerups at all
        self.powerup_manager.enabled = (mode_id != "hardcore")
        self.coin_manager.reset()
        self.booster_manager.reset()
        self.combo.reset()
        self.particles.reset()
        self.achievement_manager.reset_session()

        self._update_pause_keys()

        # Stats
        save_manager.add_stat("total_games")

    def start_story_level(self, level_num):
        """Start a story mode chapter (locked chapters cannot be started)."""
        from story_mode import load_story_level

        unlocked = save_manager.story_progress.get("unlocked_level", 1)
        if level_num > min(unlocked, 5) or level_num < 1:
            return False

        level_data = load_story_level(level_num)
        if not level_data or not level_data.get("platforms"):
            return False

        # A chapter is not an endless mode: without this, the previous
        # mode's mechanics kept running inside the story (lava kept
        # rising after a Lava run, Time Attack kept draining its clock,
        # Gravity Chaos kept re-rolling gravity, kills granted time
        # bonuses, and a story death recorded its score under the stale
        # endless mode). Custom levels already set "custom" the same way.
        self.current_mode = "story"
        self.story_level = level_num
        self.story_level_data = level_data
        self._load_level(level_data)
        self.state = GameState.STORY_PLAYING
        self.ui.state = UIState.STORY_PLAYING
        return True

    @staticmethod
    def _level_data_is_valid(level_data):
        """Structural check for user-supplied level JSON.

        Custom levels are plain JSON files a player can edit or download;
        the loaders assume dict entries with numeric coordinates. A
        malformed file (a list instead of an object, string entries,
        ``"x": "a"`` which silently becomes a 32-char string after the
        grid multiplication, negative widths...) used to crash the game
        with AttributeError/TypeError instead of simply refusing to load.
        """
        if not isinstance(level_data, dict):
            return False

        def _is_number(value):
            return isinstance(value, (int, float)) and not isinstance(value, bool)

        grid_size = level_data.get("grid_size", 32)
        if not _is_number(grid_size) or grid_size <= 0:
            return False

        for key in ("platforms", "enemies", "coins", "powerups"):
            entries = level_data.get(key, [])
            if not isinstance(entries, list):
                return False
            for entry in entries:
                if not isinstance(entry, dict):
                    return False
                for coord in ("x", "y"):
                    if coord in entry and not _is_number(entry[coord]):
                        return False
                for numeric in ("width", "range", "speed", "direction",
                                "fade_time", "patrol_range", "platform_width",
                                "fly_range", "pull_range", "pull_strength",
                                "bounce_height", "value"):
                    if numeric in entry and not _is_number(entry[numeric]):
                        return False
                if "width" in entry and entry["width"] <= 0:
                    return False

        for key in ("start", "finish"):
            marker = level_data.get(key)
            if marker is None:
                continue
            if not isinstance(marker, dict):
                return False
            for coord in ("x", "y"):
                if coord in marker and not _is_number(marker[coord]):
                    return False

        finish_y = level_data.get("finish_y")
        if finish_y is not None and not _is_number(finish_y):
            return False

        return True

    def start_custom_level(self, level_info):
        """Start a custom level."""
        try:
            with open(level_info["filepath"], 'r', encoding='utf-8') as f:
                level_data = json.load(f)
        except (json.JSONDecodeError, IOError):
            return False

        if not self._level_data_is_valid(level_data):
            return False

        self.custom_level_data = level_data
        self.custom_level_info = dict(level_info)
        self.custom_level_info.pop("editor_test", None)
        self.current_mode = "custom"
        self.story_level = None
        self.story_level_data = None
        self._load_level(level_data)
        self.state = GameState.PLAYING
        self.ui.state = UIState.PLAYING
        return True

    def start_editor_test(self, level_data):
        """Play the level currently open in the editor (test run)."""
        self.custom_level_data = level_data
        self.custom_level_info = {"editor_test": True}
        self.current_mode = "custom"
        self.story_level = None
        self.story_level_data = None
        self._load_level(level_data)
        self.state = GameState.PLAYING
        self.ui.state = UIState.PLAYING

    def _restart_custom_level(self):
        """Restart the custom level (or editor test) that is being played."""
        info = self.custom_level_info or {}
        if info.get("editor_test"):
            self.start_editor_test(self.custom_level_data)
            return True
        if info.get("filepath"):
            return self.start_custom_level(info)
        return False

    def _resolve_spawn(self, level_data, grid_size):
        """Find where the player should spawn in a custom/story level."""
        platforms = level_data.get("platforms", [])

        for pdata in platforms:
            if pdata.get("is_start"):
                # Centre the player on the start platform instead of its edge
                px = pdata.get("x", 0) * grid_size
                pw = max(1, pdata.get("width", 2)) * grid_size
                return (px + pw / 2 - self.player.width / 2,
                        pdata.get("y", 0) * grid_size - 50)

        start = level_data.get("start") or {}
        if "x" in start and "y" in start:
            sx = start.get("x", 0) * grid_size
            sy = start.get("y", 0) * grid_size
            # Snap onto the highest platform under the marker so the player
            # never spawns in mid-air (this is what broke editor test runs).
            best_y = None
            for pdata in platforms:
                px = pdata.get("x", 0) * grid_size
                pw = pdata.get("width", 64) * grid_size
                py = pdata.get("y", 0) * grid_size
                if px - 8 <= sx <= px + pw + 8 and sy - 160 <= py <= sy + 80:
                    if best_y is None or py < best_y:
                        best_y = py
            if best_y is not None:
                return (sx, best_y - 50)
            return (sx, sy - 50)

        return (self.screen_width // 2 - 20, self.screen_height - 100)

    def _load_level(self, level_data):
        """Load a level from JSON data."""
        self.score = 0
        self._height_score = 0
        self._bonus_score = 0
        self.coins_this_game = 0
        self.game_start_time = time.time()
        self.session_playtime = 0
        self._last_ach_check = 0.0

        self.camera.reset()

        # Story/custom levels always use default mode rules; make sure nothing
        # leaks over from a previous Hardcore/Gravity run.
        self.player.shields_disabled = False
        self.player.gravity_scale = 1.0
        self.player.speed_scale = 1.0

        # Same hygiene for the endless-mode timers: a finite level must
        # never inherit a half-risen lava line or a gravity preset timer
        # from whatever mode was played before it.
        self.lava_y = self.screen_height
        self.time_left = 30.0
        self.gravity_timer = 15.0
        self.gravity_mode = "normal"
        self.icicle_timer = 0.0

        # Find start position
        grid_size = level_data.get("grid_size", 32) or 1
        start_x, start_y = self._resolve_spawn(level_data, grid_size)

        self.player.reset(start_x, start_y)
        self.player.screen_width = self.screen_width

        # Line the camera up with the spawn (and record it as the origin for
        # height scoring — deep editor levels start around y=6300, far below
        # the fixed endless-mode origin). Harmless for shallow levels:
        # jump_to clamps the offset at 0.
        self.camera.jump_to(start_y)

        # Story progress tracking (percent of the climb)
        self.story_start_y = self.player.y
        self.story_progress = 0.0
        self.story_max_progress = 0.0
        self.story_elapsed = 0.0
        self.story_meta = level_data.get("meta", {}) or {}

        self.platform_manager = PlatformManager(self.screen_width, self.screen_height)
        self.platform_manager.load_from_level_data(level_data)

        self.enemy_manager = EnemyManager(self.screen_width, self.screen_height)
        self.enemy_manager.load_from_level_data(level_data)

        self.powerup_manager = PowerupManager(self.screen_width, self.screen_height)
        self.powerup_manager.load_from_level_data(level_data)

        self.coin_manager = CoinManager(self.screen_width, self.screen_height)
        self.coin_manager.load_from_level_data(level_data)

        self.booster_manager.reset()
        self.combo.reset()
        self.particles.reset()
        self.achievement_manager.reset_session()

        # World Y grows downward from the start, so finish_y is normally
        # negative (the flag sits above the spawn) — test for presence, not sign.
        finish_y_raw = level_data.get("finish_y", 0) or 0
        if not finish_y_raw:
            # Older/custom exports may only carry the finish marker
            finish_marker = level_data.get("finish") or {}
            finish_y_raw = finish_marker.get("y", 0) or 0
        self.story_finish_y = finish_y_raw * grid_size
        # Custom levels are *not* endless: any level that declares a finish line
        # is a closed course, so platform generation must stop at the flag.
        self.level_has_finish = bool(finish_y_raw)
        if self.level_has_finish:
            self.platform_manager.set_ceiling(self.story_finish_y)
        save_manager.add_stat("total_games")

    # Gravity Chaos presets: gravity_mode -> (gravity_scale, speed_scale)
    GRAVITY_MODE_PRESETS = {
        "normal": (1.0, 1.0),
        "low": (0.45, 1.0),     # Moon gravity: floaty jumps
        "heavy": (1.75, 1.0),   # Heavy: fast, punishing falls
        "hyper": (1.20, 1.25),  # Hyper speed: faster everything
    }

    def _apply_gravity_mode(self):
        """Apply the current Gravity Chaos preset to the player."""
        self.player.gravity_scale, self.player.speed_scale = \
            self.GRAVITY_MODE_PRESETS.get(self.gravity_mode, (1.0, 1.0))

    def _on_booster_activate(self, booster_id):
        """Callback when a booster is activated."""
        sound_manager.play("booster")
        if booster_id == "super_jump":
            self.player.activate_super_jump_booster()
            self.particles.emit_super_jump(
                self.player.x + self.player.width // 2,
                self.player.y + self.player.height
            )
            self.camera.shake(6, 0.2)

        elif booster_id == "shield":
            self.player.activate_shield_booster()
            self.particles.emit_powerup_collect(
                self.player.x + self.player.width // 2,
                self.player.y + self.player.height // 2,
                "shield"
            )

        elif booster_id == "slowmo":
            self.player.activate_slowmo()
            self.particles.emit_powerup_collect(
                self.player.x + self.player.width // 2,
                self.player.y + self.player.height // 2,
                "blaster"
            )

        elif booster_id == "bomb":
            killed = self.enemy_manager.kill_all_on_screen(self.camera)
            self.particles.emit_bomb(
                self.player.x + self.player.width // 2,
                self.player.y + self.player.height // 2
            )
            self.camera.shake(10, 0.5)

            for enemy in killed:
                self._on_enemy_killed(enemy)

    def _on_enemy_killed(self, enemy):
        """Handle enemy death effects."""
        sound_manager.play("stomp")
        self.particles.emit_enemy_death(
            enemy.x + enemy.width // 2,
            enemy.y + enemy.height // 2
        )

        self.coin_manager.spawn_from_enemy(
            enemy.x + enemy.width // 2,
            enemy.y + enemy.height // 2,
            count=max(1, enemy.score_value // 50)
        )

        actual_score = self.combo.add_kill(
            enemy.x + enemy.width // 2,
            enemy.y,
            enemy.score_value
        )
        self.score += actual_score
        self._bonus_score = getattr(self, "_bonus_score", 0) + actual_score

        save_manager.add_stat("total_kills")
        save_manager.add_nested_stat("enemies_killed_by_type", enemy.enemy_type)
        self.player.session_kills += 1
        self.achievement_manager.add_session_kill()

        self.achievement_manager.check_all(self.score)
        from daily_quests import quest_manager
        quest_manager.on_kill(1)
        if getattr(self, "current_mode", "classic") == "time_attack":
            self.time_left = min(60.0, self.time_left + 3.5)

    def update(self, dt):
        """Update game logic."""
        sprite_renderer.update(dt)
        self.ui.update(dt)

        # Notifications (and their fade-out timers) must advance in every
        # state: unlocked achievements used to stay on screen forever in menus.
        self.achievement_manager.update(dt)

        if self.state in (GameState.PLAYING, GameState.STORY_PLAYING):
            self._update_gameplay(dt)
        elif self.state == GameState.GAME_OVER:
            self.particles.update(dt)
            self.player.update(dt)

        if self.ui.state == UIState.LEVEL_EDITOR and self._level_editor:
            self._level_editor.update(dt)

        self._fps_timer += dt
        if self._fps_timer >= 0.5:
            self._fps_display = self.clock.get_fps()
            self._fps_timer = 0

    def _update_gameplay(self, dt):
        """Update active gameplay."""
        self.session_playtime += dt
        save_manager.add_stat("total_playtime_seconds", dt)

        self.player.update(dt)
        self.camera.update(self.player.y, dt)

        if self.player.alive and self.player.is_falling():
            landed_platform = self.platform_manager.check_collision(self.player, dt)
            if landed_platform:
                from daily_quests import quest_manager
                quest_manager.on_platform(landed_platform.platform_type)

                self.particles.emit_jump(
                    self.player.x + self.player.width // 2,
                    self.player.y + self.player.height
                )

                if getattr(self, "current_mode", "classic") == "time_attack":
                    self.time_left = min(60.0, self.time_left + 0.3)

                if landed_platform.platform_type == "portal":
                    self.camera.shake(8, 0.35)
                    self.particles.emit_super_jump(
                        self.player.x + self.player.width // 2,
                        self.player.y + self.player.height
                    )
                elif landed_platform.platform_type == "spring":
                    self.camera.shake(4, 0.15)

                if landed_platform.platform_type == "moving":
                    self.achievement_manager.flag("landed_moving")

                if landed_platform.platform_type == "breakable":
                    self.particles.emit_platform_break(
                        landed_platform.x, landed_platform.y,
                        landed_platform.width
                    )

        if self.state == GameState.PLAYING:
            self.platform_manager.update(dt, self.camera)
        else:
            for p in self.platform_manager.platforms:
                if p.alive:
                    p.update(dt)

        self.enemy_manager.update(dt, self.player, self.camera,
                                  self.platform_manager.platforms)

        if self.player.alive and self.player.is_falling():
            stomped = self.enemy_manager.check_stomp_collision(self.player)
            for enemy in stomped:
                self._on_enemy_killed(enemy)
                self.camera.shake(5, 0.2)

        if self.player.bullets:
            bullet_kills = self.enemy_manager.check_bullet_collision(self.player.bullets)
            for enemy in bullet_kills:
                self._on_enemy_killed(enemy)

        if self.player.alive:
            took_damage = self.enemy_manager.check_damage_collision(self.player)
            if took_damage:
                died = self.player.take_damage()
                if died:
                    self._on_player_death()
                else:
                    self.particles.emit_shield_break(
                        self.player.x + self.player.width // 2,
                        self.player.y + self.player.height // 2
                    )
                    self.camera.shake(4, 0.2)

        self.powerup_manager.update(dt, self.player, self.camera)
        self.coin_manager.update(dt, self.player, self.camera,
                                 self.platform_manager.platforms)
        self.booster_manager.update(dt)
        self.combo.update(dt)
        self.particles.update(dt)

        trail = save_manager.equipped.get("trail", "none")
        if trail != "none" and self.player.alive:
            self.particles.update_trail(
                dt,
                self.player.x + self.player.width // 2,
                self.player.y + self.player.height,
                trail
            )

        self.achievement_manager.update(dt)

        height_score = self.camera.get_score_from_height()
        diff = save_manager.get_difficulty_settings()
        self._height_score = max(getattr(self, "_height_score", 0),
                                  int(height_score * diff["score_mult"]))
        self.score = self._height_score + getattr(self, "_bonus_score", 0)

        new_coins = self.player.session_coins - self.coins_this_game
        if new_coins > 0:
            from daily_quests import quest_manager
            quest_manager.on_coin(new_coins)
            if getattr(self, "current_mode", "classic") == "time_attack":
                self.time_left = min(60.0, self.time_left + new_coins * 1.2)
        self.coins_this_game = self.player.session_coins

        from daily_quests import quest_manager
        quest_manager.on_score(self.score)

        # Mode mechanics updates
        mode = getattr(self, "current_mode", "classic")

        if mode == "lava":
            height_climbed = max(0, self.screen_height - self.camera.y_offset)
            spd = 0.8 + (height_climbed / 4500.0)
            self.lava_y -= spd * dt * 60
            if self.player.alive and self.player.y + self.player.height >= self.lava_y:
                self.player.alive = False
                self._on_player_death()

        elif mode == "time_attack":
            if self.player.alive:
                self.time_left -= dt
                if self.time_left <= 0:
                    self.time_left = 0
                    self.player.alive = False
                    self._on_player_death()

        elif mode == "gravity":
            self.gravity_timer -= dt
            if self.gravity_timer <= 0:
                self.gravity_timer = 15.0
                self.gravity_mode = random.choice(["normal", "low", "heavy", "hyper"])
                self._apply_gravity_mode()
                self.camera.shake(4, 0.2)

        elif mode == "ice" and self.player.alive:
            self.icicle_timer += dt
            if self.icicle_timer >= 2.2:
                self.icicle_timer = 0
                rx = random.randint(30, self.screen_width - 30)
                from enemies import create_enemy, Enemy
                hazard = create_enemy(Enemy.RED_BALL, rx, self.camera.y_offset - 40)
                self.enemy_manager.enemies.append(hazard)

        if self.player.alive and self.camera.is_below_death_line(self.player.y):
            self.player.alive = False
            self._on_player_death()

        in_level = self.state in (GameState.PLAYING, GameState.STORY_PLAYING)
        if in_level and self.player.alive and getattr(self, "level_has_finish", False):
            self.story_elapsed += dt
            self._update_story_progress()
            # Reaching the flag platform completes the level (the progress
            # check guards against the old instantly-triggering finish line)
            if self.player.y <= self.story_finish_y + 6 and self.story_progress >= 0.95:
                if self.state == GameState.STORY_PLAYING:
                    self._on_story_level_complete()
                else:
                    self._on_custom_level_complete()

        if self.session_playtime - self._last_ach_check >= 5.0:
            self._last_ach_check = self.session_playtime
            self.achievement_manager.check_all(self.score)

    def _on_player_death(self):
        """Handle player death."""
        # Reset physics modifiers (Gravity Chaos leaves them changed)
        self.player.gravity_scale = 1.0
        self.player.speed_scale = 1.0

        sound_manager.play("hurt")

        self.particles.emit_death(
            self.player.x + self.player.width // 2,
            self.player.y + self.player.height // 2
        )
        self.camera.shake(8, 0.4)

        self.player.vy = -5

        mode = getattr(self, "current_mode", "classic")
        # Finite levels (story/custom) are not endless modes: recording
        # their score under a mode id would invent bogus "story"/"custom"
        # records (and previously, under whatever endless mode happened
        # to be stale). The global high score below still counts them.
        if mode not in ("story", "custom"):
            save_manager.set_mode_high_score(mode, self.score)

        is_new_record = self.score > save_manager.high_score
        if is_new_record:
            save_manager.high_score = self.score
            sound_manager.play("record")

        save_manager.set_stat_max("max_height_reached",
                                  int(self.camera.get_height_climbed()))
        save_manager.set_stat_max("highest_combo", self.combo.max_combo_this_game)

        score_coins = self.score // 100
        total_coins = self.coins_this_game + score_coins
        save_manager.earn_coins(score_coins, persist=False)

        self.achievement_manager.check_all(self.score)

        self.ui.game_over_data = {
            "score": self.score,
            "high_score": save_manager.high_score,
            "coins_earned": total_coins,
            "is_new_record": is_new_record,
        }

        if self.state == GameState.STORY_PLAYING or self.story_level:
            self._finish_story_attempt()

        self.state = GameState.GAME_OVER
        self.ui.state = UIState.GAME_OVER

        save_manager.save()

    def _finish_story_attempt(self):
        """Handle a failed story run: unlock the next chapter at 50% progress."""
        from story_mode import calculate_stars, UNLOCK_PROGRESS

        self._update_story_progress()
        progress = self.story_max_progress
        unlocked_now = None

        if progress >= UNLOCK_PROGRESS:
            stars = calculate_stars(self.story_level, self.story_elapsed, False, progress)
            before = save_manager.story_progress.get("unlocked_level", 1)
            save_manager.complete_story_level(self.story_level, max(1, stars))
            after = save_manager.story_progress.get("unlocked_level", 1)
            if after > before:
                unlocked_now = min(after, 5)

        self.ui.game_over_data.update({
            "story": True,
            "completed": False,
            "story_level": self.story_level,
            "story_stars": 0,
            "story_progress": progress,
            "story_time": self.story_elapsed,
            "story_unlocked": unlocked_now,
            "story_need": UNLOCK_PROGRESS,
        })

    def _update_story_progress(self):
        """Recompute the climb progress (0..1) for the current level."""
        if not getattr(self, "level_has_finish", False):
            return
        total = self.story_start_y - self.story_finish_y
        if total <= 0:
            self.story_progress = 0.0
            return
        self.story_progress = max(
            0.0, min(1.0, (self.story_start_y - self.player.y) / total))
        self.story_max_progress = max(self.story_max_progress, self.story_progress)

    def _flush_run_stats(self):
        """Persist this run's combo/height records into the lifetime stats.

        Death does this in ``_on_player_death``, but a *finished* run used
        to skip it: a combo built up over a whole chapter (and never
        timed out) simply vanished instead of counting towards the
        combo achievements and the statistics screen.
        """
        save_manager.set_stat_max("max_height_reached",
                                  int(self.camera.get_height_climbed()))
        save_manager.set_stat_max("highest_combo",
                                  self.combo.max_combo_this_game)

    def _on_story_level_complete(self):
        """Handle story level completion."""
        from story_mode import calculate_stars

        self._flush_run_stats()
        self._update_story_progress()
        stars = calculate_stars(self.story_level, self.story_elapsed, True, 1.0)

        before = save_manager.story_progress.get("unlocked_level", 1)
        save_manager.complete_story_level(self.story_level, stars)
        unlocked = save_manager.story_progress.get("unlocked_level", 1)
        newly_unlocked = unlocked if unlocked > before else None

        self.achievement_manager.check_all(self.score)

        score_coins = self.score // 50
        save_manager.earn_coins(score_coins, persist=False)

        self.ui.game_over_data = {
            "score": self.score,
            "high_score": save_manager.high_score,
            "coins_earned": self.coins_this_game + score_coins,
            "is_new_record": False,
            "story": True,
            "completed": True,
            "story_level": self.story_level,
            "story_stars": stars,
            "story_progress": 1.0,
            "story_time": self.story_elapsed,
            "story_unlocked": newly_unlocked,
        }

        sound_manager.play("complete")

        self.state = GameState.GAME_OVER
        self.ui.state = UIState.STORY_COMPLETE

        save_manager.save()

    def _on_custom_level_complete(self):
        """Handle a custom level reached its finish line.

        Custom levels have no chapter number, so they must NOT go through
        calculate_stars()/get_chapter() (those assume a story level 1..5).
        Completion is tracked by the level file path instead.
        """
        self._flush_run_stats()
        self._update_story_progress()

        info = self.custom_level_info or {}
        level_name = info.get("name") or ""
        filepath = info.get("filepath")

        self.achievement_manager.check_all(self.score)

        score_coins = self.score // 50
        save_manager.earn_coins(score_coins, persist=False)

        # Mark the level as beaten (persisted with the save on exit/game over)
        if filepath:
            beaten = save_manager.data.setdefault("custom_levels_beaten", {})
            previous = beaten.get(filepath) or {}
            best_time = previous.get("best_time")
            if best_time is None or self.story_elapsed < best_time:
                best_time = self.story_elapsed
            beaten[filepath] = {
                "name": level_name,
                "best_time": best_time,
                "times_beaten": int(previous.get("times_beaten", 0)) + 1,
            }

        self.ui.game_over_data = {
            "score": self.score,
            "high_score": save_manager.high_score,
            "coins_earned": self.coins_this_game + score_coins,
            "is_new_record": False,
            "story": True,
            "completed": True,
            "custom": True,
            "custom_name": level_name,
            "story_stars": 0,
            "story_progress": 1.0,
            "story_time": self.story_elapsed,
            "story_unlocked": None,
        }

        sound_manager.play("complete")

        self.state = GameState.GAME_OVER
        self.ui.state = UIState.STORY_COMPLETE

        save_manager.save()

    def _map_mouse_coords(self, pos):
        """Translate window mouse coordinates to virtual screen coordinates."""
        mx, my = pos
        scale = min(self.window_w / self.virtual_w, self.window_h / self.virtual_h)
        scaled_w = self.virtual_w * scale
        scaled_h = self.virtual_h * scale
        offset_x = (self.window_w - scaled_w) / 2
        offset_y = (self.window_h - scaled_h) / 2

        vx = (mx - offset_x) / scale
        vy = (my - offset_y) / scale

        vx = max(0, min(self.virtual_w, vx))
        vy = max(0, min(self.virtual_h, vy))

        return (int(vx), int(vy))

    def handle_event(self, event):
        """Handle a single event based on current state."""
        if event.type == pygame.QUIT:
            self.running = False
            return

        if event.type == pygame.VIDEORESIZE:
            # The window is not resizable: ignore drags and keep the chosen size
            return

        ui_state = self.ui.state

        # Soft UI click for menu interactions
        if (event.type == pygame.MOUSEBUTTONDOWN and getattr(event, "button", 0) == 1
                and ui_state not in (UIState.PLAYING, UIState.STORY_PLAYING,
                                     UIState.PAUSED)):
            sound_manager.play("click", now=pygame.time.get_ticks() / 1000.0)

        if ui_state == UIState.LANGUAGE_SELECT:
            if self.ui.handle_language_select(event):
                self.ui.state = UIState.MAIN_MENU
                self.achievement_manager.flag("language_changed")

        elif ui_state == UIState.MAIN_MENU:
            action = self.ui.handle_main_menu(event)
            if action:
                self._handle_menu_action(action)

        elif ui_state == UIState.PLAYING or ui_state == UIState.STORY_PLAYING:
            self._handle_gameplay_event(event)

        elif ui_state == UIState.PAUSED:
            action = self.ui.handle_pause(event)
            if action:
                self._handle_pause_action(action)

        elif ui_state == UIState.GAME_OVER or ui_state == UIState.STORY_COMPLETE:
            action = self.ui.handle_game_over(event)
            if action:
                self._handle_gameover_action(action)

        elif ui_state == UIState.SETTINGS:
            action = self.ui.handle_settings(event)
            if action:
                self._handle_settings_action(action)

        elif ui_state == UIState.CONTROLS:
            action = self.ui.handle_controls(event)
            if action:
                if action == "back":
                    self.ui.state = UIState.SETTINGS

        elif ui_state == UIState.SHOP:
            action = self.shop.handle_event(event)
            if action == "back":
                self.ui.state = UIState.MAIN_MENU

        elif ui_state == UIState.ACHIEVEMENTS:
            action = self.ui.handle_achievements(event)
            if action == "back":
                self.ui.state = UIState.MAIN_MENU

        elif ui_state == UIState.DAILY_QUESTS:
            action = self.ui.handle_daily_quests(event)
            if action == "back":
                self.ui.state = UIState.MAIN_MENU

        elif ui_state == UIState.STATISTICS:
            action = self.ui.handle_statistics(event)
            if action == "back":
                self.ui.state = UIState.MAIN_MENU

        elif ui_state == UIState.STORY_SELECT:
            action = self.ui.handle_story_select(event)
            if action == "back":
                self.ui.state = UIState.MAIN_MENU
            elif isinstance(action, int):
                if self.start_story_level(action):
                    self.state = GameState.STORY_PLAYING
                    self.ui.state = UIState.STORY_PLAYING

        elif ui_state == UIState.MODE_SELECT:
            action = self.ui.handle_mode_select(event)
            if action == "back":
                self.ui.state = UIState.MAIN_MENU
            elif action:
                self.start_new_game(action)

        elif ui_state == UIState.CUSTOM_LEVELS:
            action = self.ui.handle_custom_levels(event)
            if action == "back":
                self.ui.state = UIState.MAIN_MENU
            elif isinstance(action, dict):
                if self.start_custom_level(action):
                    self.state = GameState.PLAYING
                    self.ui.state = UIState.PLAYING

        elif ui_state == UIState.CREDITS:
            action = self.ui.handle_credits(event)
            if action == "back":
                self.ui.state = UIState.MAIN_MENU

        elif ui_state == UIState.LEVEL_EDITOR:
            if self._level_editor:
                action = self._level_editor.handle_event(event)
                if action == "back":
                    self.ui.state = UIState.MAIN_MENU
                elif action == "test":
                    level_data = self._level_editor.export_level_data()
                    if level_data:
                        self.start_editor_test(level_data)

    def _handle_menu_action(self, action):
        """Handle main menu button press."""
        if action == "play":
            self.ui.state = UIState.MODE_SELECT
        elif action == "story":
            self.ui.state = UIState.STORY_SELECT
        elif action == "shop":
            self.ui.state = UIState.SHOP
        elif action == "quests":
            self.ui.state = UIState.DAILY_QUESTS
        elif action == "achievements":
            self.achievement_manager.check_all(0)
            self.ui.state = UIState.ACHIEVEMENTS
        elif action == "statistics":
            self.ui.state = UIState.STATISTICS
        elif action == "editor":
            self._open_level_editor()
        elif action == "custom_levels":
            self.ui.refresh_custom_levels()
            self.ui.state = UIState.CUSTOM_LEVELS
        elif action == "credits":
            self.ui.credits_scroll = 0
            self.ui.state = UIState.CREDITS
        elif action == "settings":
            self.achievement_manager.flag("settings_opened")
            self.achievement_manager.check_all(0)
            self.ui.state = UIState.SETTINGS
        elif action == "quit":
            self.running = False

    def _handle_gameplay_event(self, event):
        """Handle events during gameplay."""
        if event.type == pygame.KEYDOWN:
            if event.key in self._pause_keys:
                self.state = GameState.PAUSED
                self.ui.state = UIState.PAUSED
                return

        # Mirror mode control swap
        if getattr(self, "current_mode", "classic") == "mirror" and event.type in (pygame.KEYDOWN, pygame.KEYUP):
            ev_dict = event.__dict__.copy()
            if event.key in self.player._left_keys and self.player._right_keys:
                ev_dict["key"] = self.player._right_keys[0]
            elif event.key in self.player._right_keys and self.player._left_keys:
                ev_dict["key"] = self.player._left_keys[0]
            swapped_event = pygame.event.Event(event.type, ev_dict)
            self.player.handle_event(swapped_event)
        else:
            self.player.handle_event(event)

        self.booster_manager.handle_event(event)

    def _handle_pause_action(self, action):
        """Handle pause menu action."""
        if action == "resume":
            self.state = GameState.PLAYING if not self.story_level else GameState.STORY_PLAYING
            self.ui.state = UIState.PLAYING if not self.story_level else UIState.STORY_PLAYING
        elif action == "restart":
            if self.story_level:
                self.start_story_level(self.story_level)
            elif self.custom_level_info:
                # Restarting a custom/editor level from pause used to fall
                # through to start_new_game("custom") — an endless game that
                # silently abandoned the level (same fix as game-over retry).
                self._restart_custom_level()
            else:
                self.start_new_game(getattr(self, "current_mode", "classic"))
        elif action == "menu":
            self.state = GameState.MENU
            self.ui.state = UIState.MAIN_MENU

    def _handle_gameover_action(self, action):
        """Handle game over action."""
        if action == "retry":
            if self.story_level:
                self.start_story_level(self.story_level)
            elif self.custom_level_info:
                self._restart_custom_level()
            else:
                # Endless modes always restart the very same mode
                self.start_new_game(getattr(self, "current_mode", "classic"))
        elif action == "menu":
            self.state = GameState.MENU
            if (self.custom_level_info or {}).get("editor_test"):
                # Back to the editor instead of the main menu
                self.custom_level_info = None
                self.ui.state = UIState.LEVEL_EDITOR
            else:
                self.ui.state = UIState.MAIN_MENU

    def _handle_settings_action(self, action):
        """Handle settings action."""
        if action == "back":
            self.ui.state = UIState.MAIN_MENU
            save_manager.save()
        elif action == "controls":
            self.ui.state = UIState.CONTROLS
        elif action == "toggle_fullscreen":
            fs = save_manager.is_fullscreen()
            save_manager.set_fullscreen(not fs)
            self.apply_window_settings(fullscreen=not fs)
        elif action == "apply_resolution":
            if not save_manager.is_fullscreen():
                self.apply_window_settings(fullscreen=False)

    def _open_level_editor(self):
        """Open level editor (lazy import)."""
        if self._level_editor is None:
            from level_editor import LevelEditor
            self._level_editor = LevelEditor(self.screen_width, self.screen_height)
        self._level_editor.reset()
        self.ui.state = UIState.LEVEL_EDITOR
        self.achievement_manager.flag("level_created")
        self.achievement_manager.check_all(0)

    def draw(self):
        """Draw current frame."""
        ui_state = self.ui.state

        # All drawing happens on the fixed virtual screen
        if ui_state == UIState.LANGUAGE_SELECT:
            self.ui.draw_language_select(self.screen)

        elif ui_state == UIState.MAIN_MENU:
            self.ui.draw_main_menu(self.screen)

        elif ui_state in (UIState.PLAYING, UIState.STORY_PLAYING):
            self._draw_gameplay()

        elif ui_state == UIState.PAUSED:
            self._draw_gameplay()
            self.ui.draw_pause(self.screen)

        elif ui_state in (UIState.GAME_OVER, UIState.STORY_COMPLETE):
            self._draw_gameplay()
            self.ui.draw_game_over(self.screen)

        elif ui_state == UIState.SETTINGS:
            self.ui.draw_settings(self.screen)

        elif ui_state == UIState.CONTROLS:
            self.ui.draw_controls(self.screen)

        elif ui_state == UIState.SHOP:
            self.shop.update(1 / 60)
            self.shop.draw(self.screen)

        elif ui_state == UIState.ACHIEVEMENTS:
            self.ui.draw_achievements(self.screen, self.achievement_manager)

        elif ui_state == UIState.DAILY_QUESTS:
            self.ui.draw_daily_quests(self.screen)

        elif ui_state == UIState.STATISTICS:
            self.ui.draw_statistics(self.screen)

        elif ui_state == UIState.STORY_SELECT:
            self.ui.draw_story_select(self.screen)

        elif ui_state == UIState.MODE_SELECT:
            self.ui.draw_mode_select(self.screen)

        elif ui_state == UIState.CUSTOM_LEVELS:
            self.ui.draw_custom_levels(self.screen)

        elif ui_state == UIState.CREDITS:
            self.ui.draw_credits(self.screen)

        elif ui_state == UIState.LEVEL_EDITOR:
            if self._level_editor:
                self._level_editor.draw(self.screen)

        # Leave room for the story progress panel at the very top
        notif_top = 44 if self.state == GameState.STORY_PLAYING else 10
        self.achievement_manager.draw_notifications(self.screen, self.screen_width,
                                                    top=notif_top)

        if save_manager.settings.get("show_fps", False):
            fps_font = font_manager.get_font(12)
            fps_text = f"FPS: {int(self._fps_display)}"
            fps_surf = fps_font.render(fps_text, True, (200, 200, 200))
            self.screen.blit(fps_surf, (self.screen_width - fps_surf.get_width() - 5, 2))

        # Scale virtual screen to actual window size with letterboxing
        self.window.fill((15, 15, 15))  # Dark grey borders

        scale = min(self.window_w / self.virtual_w, self.window_h / self.virtual_h)
        scaled_w = int(self.virtual_w * scale)
        scaled_h = int(self.virtual_h * scale)

        offset_x = (self.window_w - scaled_w) // 2
        offset_y = (self.window_h - scaled_h) // 2

        if scaled_w == self.virtual_w and scaled_h == self.virtual_h:
            # 1:1 window: skip the resize entirely
            self.window.blit(self.screen, (offset_x, offset_y))
        else:
            if self._scaled_size != (scaled_w, scaled_h):
                self._scaled_buffer = pygame.Surface((scaled_w, scaled_h)).convert()
                self._scaled_size = (scaled_w, scaled_h)

            if scaled_w % self.virtual_w == 0 and scaled_h % self.virtual_h == 0:
                # Integer upscale (e.g. 2x, 3x): plain scale is several times
                # cheaper than smoothscale and looks the same for pixel art.
                pygame.transform.scale(self.screen, (scaled_w, scaled_h),
                                       self._scaled_buffer)
            else:
                pygame.transform.smoothscale(self.screen, (scaled_w, scaled_h),
                                             self._scaled_buffer)
            self.window.blit(self._scaled_buffer, (offset_x, offset_y))

        pygame.display.flip()

    def _draw_gameplay(self):
        """Draw the game world."""
        theme = save_manager.equipped.get("theme", "day")
        sprite_renderer.draw_background(
            self.screen, theme,
            self.camera.get_y_offset(),
            self.screen_width, self.screen_height
        )

        self.platform_manager.draw(self.screen, self.camera, sprite_renderer)
        self.coin_manager.draw(self.screen, self.camera, sprite_renderer)
        self.powerup_manager.draw(self.screen, self.camera, sprite_renderer)
        self.enemy_manager.draw(self.screen, self.camera, sprite_renderer)
        self.particles.draw(self.screen, self.camera)
        self.player.draw(self.screen, self.camera, sprite_renderer)

        # Mode Visual Overlays
        mode = getattr(self, "current_mode", "classic")
        if mode == "lava":
            lx, ly = self.camera.world_to_screen(0, self.lava_y)
            if ly < self.screen_height + 50:
                lava_h = max(20, self.screen_height + 100 - int(ly))
                lava_surf = create_surface_with_alpha(self.screen_width, lava_h)
                lava_surf.fill((230, 70, 20, 210))
                pygame.draw.rect(lava_surf, (255, 200, 50, 255), (0, 0, self.screen_width, 6))
                self.screen.blit(lava_surf, (0, int(ly)))

        elif mode == "dark":
            dark_overlay = create_surface_with_alpha(self.screen_width, self.screen_height)
            dark_overlay.fill((12, 12, 22, 235))
            px, py = self.camera.world_to_screen(
                self.player.x + self.player.width // 2,
                self.player.y + self.player.height // 2
            )
            pygame.draw.circle(dark_overlay, (0, 0, 0, 0), (int(px), int(py)), 115)
            self.screen.blit(dark_overlay, (0, 0))

        self.combo.draw_popups(self.screen, self.camera, sprite_renderer)

        # Story/custom runs have no per-mode record; show the global one.
        # The height argument is the climb from the level's own origin
        # (abs(highest_y) was meaningless in deep editor levels, whose
        # world Y starts around 6300).
        hud_high = (save_manager.high_score if mode in ("story", "custom")
                    else save_manager.get_mode_high_score(mode))
        self.ui.draw_hud(
            self.screen, self.score, self.coins_this_game,
            hud_high,
            int(self.camera.get_height_climbed())
        )

        # Mode HUD Banner
        if mode == "time_attack":
            t_font = font_manager.get_font(20)
            color = (255, 60, 60) if self.time_left < 6 else (255, 215, 0)
            t_surf = t_font.render(f"⏱️ {self.time_left:.1f}s", True, color)
            self.screen.blit(t_surf, (self.screen_width // 2 - t_surf.get_width() // 2, 35))

        elif mode == "gravity":
            g_font = font_manager.get_font(13)
            labels = {
                "normal": "🌀 Normal Gravity",
                "low": "🌕 Moon Gravity (Low)",
                "heavy": "🏋️ Heavy Gravity",
                "hyper": "⚡ Hyper Speed"
            }
            txt = labels.get(self.gravity_mode, "Gravity Chaos")
            g_surf = g_font.render(txt, True, (210, 170, 255))
            self.screen.blit(g_surf, (self.screen_width // 2 - g_surf.get_width() // 2, 38))

        elif mode == "mirror":
            m_font = font_manager.get_font(13)
            m_surf = m_font.render("🪞 MIRROR CONTROLS", True, (140, 220, 255))
            self.screen.blit(m_surf, (self.screen_width // 2 - m_surf.get_width() // 2, 38))

        self.combo.draw_hud(
            self.screen,
            self.screen_width // 2,
            self.screen_height - 60,
            save_manager.get_hud_opacity()
        )

        if self.booster_manager.has_any_booster():
            self._draw_booster_hud()

        # Progress bar + finish flag for every finite level (story *and* custom)
        if getattr(self, "level_has_finish", False):
            self._draw_story_progress()
            if self.story_finish_y:
                self._draw_finish_line()

    def _draw_story_progress(self):
        """Level name + progress bar at the top of every finite level."""
        if self.story_level:
            from story_mode import get_chapter
            title = get_text(get_chapter(self.story_level)["title_key"])
        else:
            info = getattr(self, "custom_level_info", None) or {}
            title = info.get("name") or get_text("menu_custom_levels")
        percent = int(round(self.story_progress * 100))

        panel_w = 200
        panel_h = 34
        panel_x = self.screen_width // 2 - panel_w // 2
        panel_y = 4

        panel = create_surface_with_alpha(panel_w, panel_h)
        pygame.draw.rect(panel, (20, 22, 32, 190), (0, 0, panel_w, panel_h),
                         border_radius=8)
        self.screen.blit(panel, (panel_x, panel_y))

        title_font = font_manager.get_bold_font(10)
        max_title_w = panel_w - 48
        while title and title_font.render(title, True, (255, 255, 255)).get_width() > max_title_w:
            title = title[:-2]
        title_surf = title_font.render(title, True, (215, 220, 235))
        self.screen.blit(title_surf, (panel_x + 8, panel_y + 4))

        pct_surf = font_manager.get_mono_font(11).render(f"{percent}%", True,
                                                         (255, 215, 0))
        self.screen.blit(pct_surf, (panel_x + panel_w - pct_surf.get_width() - 8,
                                    panel_y + 3))

        bar_x = panel_x + 8
        bar_y = panel_y + 21
        bar_w = panel_w - 16
        bar_h = 7
        pygame.draw.rect(self.screen, (55, 58, 76), (bar_x, bar_y, bar_w, bar_h),
                         border_radius=3)
        fill_w = int(bar_w * self.story_progress)
        if fill_w > 0:
            # Green -> gold as you get closer to the top
            color = (90, 210, 120) if self.story_progress < 0.5 else (255, 205, 70)
            pygame.draw.rect(self.screen, color, (bar_x, bar_y, fill_w, bar_h),
                             border_radius=3)

        # Half-way marker: the threshold that unlocks the next chapter.
        # Custom levels unlock nothing, so the marker would only confuse.
        if self.story_level:
            marker_x = bar_x + int(bar_w * 0.5)
            pygame.draw.line(self.screen, (235, 235, 245),
                             (marker_x, bar_y - 1), (marker_x, bar_y + bar_h + 1))

    def _draw_booster_hud(self):
        """Draw booster slots at bottom of screen."""
        opacity = save_manager.get_hud_opacity()
        slot_size = 45
        gap = 8
        total_w = 4 * slot_size + 3 * gap
        start_x = self.screen_width // 2 - total_w // 2
        y = self.screen_height - slot_size - 10

        for i in range(4):
            x = start_x + i * (slot_size + gap)
            info = self.booster_manager.get_slot_info(i)

            if info["is_empty"]:
                empty_surf = create_surface_with_alpha(slot_size, slot_size)
                pygame.draw.rect(empty_surf, (40, 40, 55, opacity // 2),
                                 (0, 0, slot_size, slot_size), border_radius=6)
                pygame.draw.rect(empty_surf, (60, 60, 75, opacity // 2),
                                 (0, 0, slot_size, slot_size), width=1, border_radius=6)
                self.screen.blit(empty_surf, (x, y))
            else:
                cd_pct = info["cooldown_pct"] if info["on_cooldown"] else 0
                sprite_renderer.draw_booster_icon(
                    self.screen, x, y, slot_size,
                    info["booster_id"], cd_pct
                )

                if info["uses"] > 0:
                    uses_font = font_manager.get_font(10)
                    uses_surf = uses_font.render(str(info["uses"]), True, (255, 255, 255))
                    uses_surf.set_alpha(opacity)
                    self.screen.blit(uses_surf, (x + slot_size - 12, y + 2))

                controls = save_manager.get_controls()
                key_name = controls.get(f"booster_{i + 1}", [""])[0]
                if key_name:
                    prompt_rect = keyprompts.draw(surface=self.screen,
                                                  name=keyprompts.for_key(key_name) or "",
                                                  pos=(x + slot_size // 2, y + slot_size - 9),
                                                  height=13, center=True)
                    if prompt_rect is None:
                        from localization import get_key_display_name
                        key_display = get_key_display_name(key_name)
                        key_font = font_manager.get_font(9)
                        key_surf = key_font.render(key_display, True, (180, 180, 200))
                        key_surf.set_alpha(opacity)
                        self.screen.blit(key_surf, (x + 2, y + slot_size - 12))

                if info["is_flashing"]:
                    flash_surf = create_surface_with_alpha(slot_size, slot_size)
                    pygame.draw.rect(flash_surf, (255, 255, 255, 80),
                                     (0, 0, slot_size, slot_size), border_radius=6)
                    self.screen.blit(flash_surf, (x, y))

    def _draw_finish_line(self):
        """Draw the finish line for story mode."""
        _, finish_screen_y = self.camera.world_to_screen(0, self.story_finish_y)
        finish_screen_y = int(finish_screen_y)

        if -50 < finish_screen_y < self.screen_height + 50:
            for x_pos in range(0, self.screen_width, 16):
                color = (255, 255, 255) if (x_pos // 16) % 2 == 0 else (0, 0, 0)
                pygame.draw.rect(self.screen, color, (x_pos, finish_screen_y, 16, 8))

            finish_font = font_manager.get_font(14)
            finish_text = "FINISH"
            finish_surf = finish_font.render(finish_text, True, (255, 255, 100))
            self.screen.blit(finish_surf,
                              (self.screen_width // 2 - finish_surf.get_width() // 2,
                               finish_screen_y - 20))

    def run(self):
        """Main game loop."""
        try:
            while self.running:
                dt = self.clock.tick(self.fps) / 1000.0
                dt = min(dt, 0.05)

                for event in pygame.event.get():
                    if event.type == pygame.VIDEORESIZE:
                        self.handle_event(event)
                        continue

                    # Translate mouse coordinates to virtual space
                    if hasattr(event, 'pos'):
                        event.pos = self._map_mouse_coords(event.pos)

                    self.handle_event(event)

                self.update(dt)
                self.draw()
        finally:
            self.shutdown()

    def shutdown(self):
        """Save progress and close pygame. Safe to call more than once."""
        if getattr(self, "_shutdown_done", False):
            return
        self._shutdown_done = True
        self.running = False

        try:
            save_manager.save()
        except Exception:
            pass

        sound_manager.stop_all()

        try:
            pygame.quit()
        except Exception:
            pass