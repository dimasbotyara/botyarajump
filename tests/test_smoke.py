"""Smoke tests: every module imports, generated levels are loadable, platforms are reachable."""

import glob
import importlib
import json
import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODULES = sorted(
    os.path.splitext(os.path.basename(p))[0]
    for p in glob.glob(os.path.join(ROOT, "*.py"))
    if os.path.basename(p) not in ("main.py",)
)


@pytest.mark.parametrize("module", MODULES)
def test_module_imports(module):
    importlib.import_module(module)


def test_story_levels_are_valid_json_and_loadable():
    from platforms import PlatformManager
    from story_mode import generate_default_levels
    import settings

    generate_default_levels()
    files = sorted(glob.glob(os.path.join(settings.STORY_LEVELS_DIR, "level_*.json")))
    assert len(files) >= 5

    pm = PlatformManager(settings.DEFAULT_WIDTH, settings.DEFAULT_HEIGHT)
    for path in files:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        assert "platforms" in data
        pm.load_from_level_data(data)
        assert len(pm.platforms) > 0, path


def test_generated_gaps_are_always_jumpable():
    from platforms import PlatformManager

    pm = PlatformManager(480, 800)
    assert pm.max_jump_height > 0
    for difficulty in ("easy", "normal", "hard"):
        import settings

        settings.save_manager.data["settings"]["difficulty"] = difficulty
        for mode in ("classic", "hardcore"):
            pm.set_mode(mode)
            pm._update_difficulty()
            pm._apply_mode_overrides()
            for y in range(800, 6000, 37):
                gap = pm._get_platform_gap(y)
                assert pm.min_vertical_gap <= gap <= pm.max_jump_height - 9.999, (
                    difficulty, mode, y, gap
                )
    settings.save_manager.data["settings"]["difficulty"] = "normal"


def test_new_game_generates_playable_platforms(game):
    game.start_new_game("classic")
    platforms = game.platform_manager.platforms
    assert len(platforms) >= 6
    # The starting platform sits in the middle of the screen, near the bottom
    start = platforms[0]
    assert abs((start.x + start.width // 2) - game.screen_width // 2) < 5
    assert start.y > game.screen_height - 100
