"""Regression tests for the reported bug list.

* board platforms must crack with a proper sound, not the old low rumble
* normal / spring / portal jumps all have to make a (quiet) noise
* the save file must not be rewritten every frame (the real lag source)
* custom levels are finite: they stop generating at the flag and can be beaten
"""

import json

import pygame

import audio
import settings
from game import GameState


# ---------------------------------------------------------------- sounds ---

def test_board_break_uses_a_crisp_crack():
    """The old group led with `lowRandom`, a low rumble that sounded wrong."""
    gain, names = audio.SOUND_GROUPS["break"]
    assert "lowRandom" not in names
    assert "spaceTrash5" in names


def test_jump_sound_is_quiet():
    gain, names = audio.SOUND_GROUPS["jump"]
    assert names
    assert gain <= 0.25, "jump blips must stay under the game, not on top of it"
    # and the master volume scales it down even further
    assert gain * audio.DEFAULT_VOLUME < 0.1


def test_jump_plays_a_sound(game, monkeypatch):
    played = []
    monkeypatch.setattr(audio.sound_manager, "play", lambda ev, *a, **kw: played.append(ev))
    game.start_new_game("classic")
    game.player.jump()
    assert "jump" in played


def test_portal_platform_uses_the_spring_sound(game, monkeypatch):
    played = []
    monkeypatch.setattr(audio.sound_manager, "play", lambda ev, *a, **kw: played.append(ev))
    game.start_new_game("classic")
    game.player.apply_portal()
    assert "spring" in played


def test_spring_pad_sound_is_not_doubled(game, monkeypatch):
    """Landing on a spring pad must emit exactly one 'spring' cue."""
    from platforms import PlatformManager

    played = []
    monkeypatch.setattr(audio.sound_manager, "play", lambda ev, *a, **kw: played.append(ev))

    manager = PlatformManager(game.screen_width, game.screen_height)
    manager.platforms.clear()
    platform = platform_for(manager, "spring")
    # Put the player right above the pad so the feet overlap it horizontally.
    game.player.x = platform.x + platform.width // 2 - game.player.width // 2
    # Feet one pixel below the surface: the swept test sees a crossing.
    game.player.y = platform.y - game.player.height + 1
    game.player.vy = 5
    game.player.last_dy = 5
    game.player.on_platform = False

    hit = manager.check_collision(game.player, 1 / 60)
    assert hit is platform
    assert played.count("spring") == 1


def platform_for(manager, ptype):
    """Create a single platform of ``ptype`` and register it with the manager."""
    from platforms import (SpringPlatform, PortalPlatform, NormalPlatform)

    factory = {
        "spring": SpringPlatform,
        "portal": PortalPlatform,
        "normal": NormalPlatform,
    }[ptype]
    platform = factory(100, 400, width=90)
    manager.platforms = [platform]
    manager.highest_platform_y = platform.y
    return platform


# ------------------------------------------------------------- disk I/O ---

def test_collecting_coins_does_not_write_the_save_file_every_pickup(game, monkeypatch):
    """Coins were persisted with a full json.dump + fsync on *every* pickup,
    which is what capped the frame rate on both test machines."""
    saves = []
    monkeypatch.setattr(settings.save_manager, "save", lambda: saves.append(1))

    game.start_new_game("classic")
    game.coin_manager.reset()
    game.coin_manager._try_spawn_custom = None  # keep the field untouched

    from coins import Coin

    for i in range(20):
        coin = Coin(100 + i * 12, game.player.y + 10)
        coin.base_y = coin.y
        game.coin_manager.coins.append(coin)

    game.coin_manager.update(1 / 60, game.player, game.camera)

    assert saves == [], "coin pickups must not hit the disk"


def test_daily_quest_score_updates_do_not_write_every_frame(game, monkeypatch):
    from daily_quests import quest_manager

    saves = []
    monkeypatch.setattr(settings.save_manager, "save", lambda: saves.append(1))
    monkeypatch.setattr(quest_manager, "_last_score_save", 0.0)

    for score in range(0, 600, 10):
        quest_manager.on_score(score)

    # 60 scope updates must be throttled down to at most a couple of writes
    assert len(saves) <= 2


# ---------------------------------------------------------- custom levels ---

def _write_level(tmp_path, name="Test", finish_y=5):
    level = {
        "name": name,
        "author": "tester",
        "grid_size": 32,
        "height": 6400,
        "platforms": [
            {"x": 8, "y": 197, "width": 4, "type": "normal", "is_start": True},
            {"x": 8, "y": 160, "width": 4, "type": "normal"},
            {"x": 8, "y": 120, "width": 4, "type": "normal"},
            {"x": 8, "y": finish_y, "width": 4, "type": "normal", "is_finish": True},
        ],
        "start": {"x": 8, "y": 197},
        "finish": {"x": 8, "y": finish_y},
        "finish_y": finish_y,
    }
    path = tmp_path / "level.json"
    path.write_text(json.dumps(level), encoding="utf-8")
    return str(path), level


def test_custom_level_has_a_finish(game, tmp_path):
    path, _ = _write_level(tmp_path)
    assert game.start_custom_level({"name": "Test", "filepath": path})
    assert game.state == GameState.PLAYING
    assert game.level_has_finish is True
    assert game.story_finish_y == 5 * 32


def test_custom_level_stops_generating_platforms_at_the_flag(game, tmp_path):
    """The endless staircase after a custom level's end was the reported bug."""
    path, _ = _write_level(tmp_path)
    game.start_custom_level({"name": "Test", "filepath": path})
    ceiling = game.platform_manager.generation_ceiling
    assert ceiling == game.story_finish_y

    for _ in range(240):
        game.update(1 / 60)

    above = [p for p in game.platform_manager.platforms if p.y < ceiling]
    assert above == [], "no platform may be generated above the finish line"


def test_custom_level_reports_progress(game, tmp_path):
    path, _ = _write_level(tmp_path)
    game.start_custom_level({"name": "Test", "filepath": path})

    total = game.story_start_y - game.story_finish_y
    game.player.y = game.story_start_y - total * 0.5
    game.player.vy = 0.0
    game.update(1 / 60)

    assert 0.45 <= game.story_progress <= 0.55


def test_reaching_the_custom_flag_finishes_the_level(game, tmp_path, isolated_save):
    path, _ = _write_level(tmp_path, name="Мой уровень")
    game.start_custom_level({"name": "Мой уровень", "filepath": path})

    # Just below the flag, still inside the ±6px tolerance used by update().
    game.player.y = game.story_finish_y + 2
    game.player.vy = -1.0
    game.update(1 / 60)

    assert game.state == GameState.GAME_OVER
    data = game.ui.game_over_data
    assert data["completed"] is True
    assert data["custom"] is True
    assert data["custom_name"] == "Мой уровень"
    assert data["story_stars"] == 0
    # no story chapter must be unlocked by a custom level
    assert isolated_save.story_progress["unlocked_level"] == 1
    assert path in isolated_save.data["custom_levels_beaten"]


def test_custom_completion_screen_renders(game, tmp_path):
    path, _ = _write_level(tmp_path)
    game.start_custom_level({"name": "Test", "filepath": path})
    game.player.y = game.story_finish_y + 2
    game.player.vy = -1.0
    game.update(1 / 60)
    game.draw()  # must not raise (no get_chapter(None) crash)


def test_custom_progress_bar_renders(game, tmp_path):
    path, _ = _write_level(tmp_path)
    game.start_custom_level({"name": "Test", "filepath": path})
    game.player.y = game.story_start_y - 600
    game.update(1 / 60)
    game.draw()  # must not raise


def test_endless_mode_after_a_custom_level_is_endless_again(game, tmp_path):
    """A leftover generation ceiling used to freeze endless mode entirely."""
    path, _ = _write_level(tmp_path)
    game.start_custom_level({"name": "Test", "filepath": path})
    assert game.platform_manager.generation_ceiling is not None

    game.start_new_game("classic")
    assert game.level_has_finish is False
    assert game.story_finish_y == 0
    assert game.platform_manager.generation_ceiling is None

    top_before = min(p.y for p in game.platform_manager.platforms)
    for _ in range(300):
        game.update(1 / 60)
    top_after = min(p.y for p in game.platform_manager.platforms)
    assert top_after < top_before, "endless mode must keep building upwards"


def test_editor_test_run_is_finite_too(game):
    """Test runs from the level editor are custom levels as well."""
    from level_editor import LevelEditor

    editor = LevelEditor(game.screen_width, game.screen_height)
    data = editor.export_level_data()
    game.start_editor_test(data)

    assert game.state == GameState.PLAYING
    assert game.level_has_finish is True
    assert game.platform_manager.generation_ceiling == data["finish_y"] * data["grid_size"]


# ------------------------------------------------------------ rendering ---

def test_every_theme_renders_after_caching_refactor():
    import renderer

    surface = pygame.Surface((480, 800)).convert()
    r = renderer.SpriteRenderer() if hasattr(renderer, "SpriteRenderer") else None
    sr = r or renderer.sprite_renderer
    for theme in renderer.THEME_COLORS:
        for camera_y in (0, 900, 9000):
            sr.draw_background(surface, theme, camera_y, 480, 800)
        sr.clear_cache()
