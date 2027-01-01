"""Regression tests for the 2027 audit fixes.

Each test pins a bug that was verified against the unfixed code:

* story chapters inherited the previous endless mode (lava rose and
  killed the player in chapter 1, the Time Attack clock drained,
  Gravity Chaos re-rolled gravity mid-chapter);
* story slug/snake enemies patrolled straight off their platforms;
* UI handlers crashed on a click arriving before the first draw;
* the statistics screen scrolled away into a blank void, and custom
  levels past the bottom of the list were unreachable;
* daily quests crashed on a mangled save and never rolled over at
  midnight during a long session;
* clipboard helpers raised pyperclip's exception instead of returning
  False on machines without a clipboard tool;
* Player.reset() leaked double-jump/ice/squash state between runs and
  take_damage() re-counted a corpse's death;
* a finished story/custom run lost its combo record;
* malformed custom-level JSON crashed the game instead of being refused;
* equip_booster() IndexErrored on saves with fewer than 4 booster slots.
"""

import datetime
import json
import sys
import types

import pygame
import pytest

import settings
from game import GameState


# --------------------------------------------------------------------- game

@pytest.mark.parametrize("mode", ["lava", "time_attack", "gravity", "ice"])
def test_story_level_does_not_inherit_endless_mode(game, mode):
    game.start_new_game(mode)
    assert game.start_story_level(1) is True
    assert game.current_mode == "story"

    lava_y = game.lava_y
    time_left = game.time_left
    for _ in range(120):
        game.update(1 / 60)

    # No endless-mode mechanic may advance inside a finite level
    assert game.lava_y == lava_y
    assert game.time_left == time_left
    assert game.gravity_mode == "normal"
    assert game.player.gravity_scale == 1.0


def test_story_death_does_not_pollute_mode_high_scores(game, isolated_save):
    game.start_new_game("boss")
    game.start_story_level(1)
    game.score = 5000
    game._on_player_death()

    assert isolated_save.data["mode_high_scores"]["boss"] == 0
    assert "story" not in isolated_save.data["mode_high_scores"]


def test_story_completion_flushes_combo_stat(game, isolated_save):
    game.start_story_level(1)
    game.combo.max_combo_this_game = 9
    game.player.y = game.story_finish_y - 40
    game.player.vy = 0.0
    game.update(1 / 60)

    assert game.state == GameState.GAME_OVER
    assert isolated_save.statistics["highest_combo"] == 9


def _write_level(tmp_path, data, name="level.json"):
    path = tmp_path / name
    path.write_text(json.dumps(data), encoding="utf-8")
    return str(path)


@pytest.mark.parametrize("data", [
    ["not", "a", "dict"],
    {"platforms": ["oops"]},
    {"platforms": [{"type": "normal", "x": "a", "y": 3}]},
    {"platforms": [{"type": "normal", "x": 1, "y": 3, "width": -2}]},
    {"platforms": [{"type": "normal", "x": 1, "y": 3}], "enemies": "many"},
    {"platforms": [{"type": "normal", "x": 1, "y": 3}], "start": [1, 2]},
])
def test_malformed_custom_levels_are_refused(game, tmp_path, data):
    filepath = _write_level(tmp_path, data)
    assert game.start_custom_level({"filepath": filepath, "name": "bad"}) is False


def test_valid_custom_level_still_loads(game, tmp_path):
    filepath = _write_level(tmp_path, {
        "name": "Ok", "grid_size": 32, "finish_y": 5,
        "platforms": [
            {"type": "normal", "x": 7, "y": 20, "width": 2},
            {"type": "conveyor", "x": 3, "y": 15, "width": 2, "direction": -1},
        ],
    })
    assert game.start_custom_level({"filepath": filepath, "name": "Ok"}) is True

    belts = [p for p in game.platform_manager.platforms
             if p.platform_type == "conveyor"]
    assert belts and belts[0].direction == -1, \
        "authored conveyor direction must survive the loader"


# ---------------------------------------------------------------------- UI

def _click():
    return pygame.event.Event(
        pygame.MOUSEBUTTONDOWN, {"pos": (10, 10), "button": 1})


def test_ui_handlers_survive_click_before_first_draw():
    from ui import UI

    ui = UI(480, 800)  # no draw() call yet
    assert ui.handle_main_menu(_click()) is None
    assert ui.handle_pause(_click()) is None


def test_statistics_scroll_is_bounded():
    from ui import UI

    ui = UI(480, 800)
    ui.draw_statistics(pygame.Surface((480, 800)))
    for _ in range(60):
        ui.handle_statistics(pygame.event.Event(pygame.MOUSEWHEEL, {"y": -1}))
    assert ui.stats_scroll == ui.stats_max_scroll


def test_custom_levels_list_scrolls_to_the_last_level():
    from ui import UI

    ui = UI(480, 800)
    ui.custom_level_files = [
        {"filename": f"l{i}.json", "filepath": f"/tmp/l{i}.json",
         "name": f"Level {i}", "author": "t"}
        for i in range(30)
    ]
    surface = pygame.Surface((480, 800))
    ui.draw_custom_levels(surface)
    assert ui.custom_max_scroll > 0

    ui.handle_custom_levels(pygame.event.Event(pygame.MOUSEWHEEL, {"y": -100}))
    assert ui.custom_scroll == ui.custom_max_scroll

    ui.draw_custom_levels(surface)
    last_rect, info = ui._custom_buttons[-1]
    assert info["name"] == "Level 29"
    assert last_rect.top < 800, "the last level must be reachable on screen"


# ------------------------------------------------------------------- player

def test_player_reset_clears_transient_state():
    from player import Player

    player = Player(100, 100, 480)
    player.has_double_jumped = True
    player.on_ice_timer = 5.0
    player.scale_x, player.scale_y = 0.5, 1.6
    player.last_dy = 99.0

    player.reset(100, 100)

    assert player.has_double_jumped is False
    assert player.on_ice_timer == 0.0
    assert player.scale_x == 1.0
    assert player.scale_y == 1.0
    assert player.last_dy == 0.0


def test_take_damage_on_corpse_does_not_recount_death(isolated_save):
    from player import Player

    player = Player(0, 0, 480)
    assert player.take_damage() is True
    assert player.take_damage() is True
    assert player.take_damage() is True
    assert isolated_save.statistics["deaths"] == 1


# ------------------------------------------------------------------ enemies

def test_snake_on_too_narrow_platform_does_not_teleport():
    from enemies import Snake

    snake = Snake(100, 100, platform_width=30)  # narrower than the snake
    assert snake.platform_width >= snake.width
    positions = []
    for _ in range(30):
        snake.update(1 / 60)
        positions.append(snake.x)
    assert max(positions) - min(positions) < 2.0


def test_slug_negative_patrol_range_is_clamped():
    from enemies import Slug

    assert Slug(0, 0, patrol_range=-10).patrol_range == 0


@pytest.mark.parametrize("chapter", [2, 3, 4, 5])
def test_story_ground_enemies_patrol_within_their_platform(chapter):
    from enemies import EnemyManager
    from platforms import PlatformManager
    from story_mode import get_story_level

    data = get_story_level(chapter)
    platforms = PlatformManager(480, 800)
    platforms.load_from_level_data(data)
    enemies = EnemyManager(480, 800)
    enemies.load_from_level_data(data)

    unstable = {"moving", "breakable", "disappearing", "sand"}
    for enemy in enemies.enemies:
        if enemy.enemy_type not in ("slug", "snake"):
            continue
        under = [p for p in platforms.platforms
                 if p.y == enemy.y + enemy.height
                 and p.x <= enemy.x
                 and enemy.x + enemy.width <= p.x + p.width]
        assert under, f"{enemy.enemy_type} at {enemy.x},{enemy.y} stands on nothing"
        platform = under[0]
        assert platform.platform_type not in unstable, \
            f"{enemy.enemy_type} would be left floating on a {platform.platform_type}"
        if enemy.enemy_type == "slug":
            assert enemy.x - enemy.patrol_range >= platform.x - 1
            assert (enemy.x + enemy.patrol_range + enemy.width
                    <= platform.x + platform.width + 1)
        else:
            assert enemy.platform_width <= platform.width + 1


# -------------------------------------------------------------- daily quests

def test_daily_quests_survive_corrupt_save_data(isolated_save):
    from daily_quests import DailyQuestManager

    isolated_save.data["daily_quests_data"] = "garbage-string"
    manager = DailyQuestManager()
    assert len(manager.quests) == 3

    # Entries with the progress keys missing are repaired from the pool
    today = datetime.date.today().isoformat()
    isolated_save.data["daily_quests_data"] = {
        "date": today, "quests": [{"id": "coins_30"}]}
    manager = DailyQuestManager()
    assert manager.quests and manager.quests[0]["type"] == "coins"
    manager.on_coin(1)  # used to KeyError on the missing keys
    assert manager.quests[0]["current"] == 1


def test_daily_quests_roll_over_at_midnight(isolated_save):
    from daily_quests import DailyQuestManager

    manager = DailyQuestManager()
    manager._date = "2000-01-01"
    isolated_save.data["daily_quests_data"]["date"] = "2000-01-01"

    manager.on_coin(1)

    assert manager._date == datetime.date.today().isoformat()
    assert (isolated_save.data["daily_quests_data"]["date"]
            == manager._date)


# --------------------------------------------------------- settings / utils

def test_equip_booster_pads_short_saved_list(isolated_save):
    isolated_save.data["equipped"]["boosters"] = ["shield"]
    isolated_save.equip_booster(3, "bomb")
    assert isolated_save.equipped["boosters"] == ["shield", "", "", "bomb"]


def test_invalid_saved_language_falls_back_to_english(isolated_save):
    from localization import get_text

    isolated_save.settings["language"] = ["ru"]  # unhashable junk
    assert isolated_save.get_language() == "en"
    assert get_text("menu_play") == "Play"


def test_draw_slider_degenerate_range_does_not_raise():
    from utils import draw_slider, format_time

    surface = pygame.Surface((200, 40))
    draw_slider(surface, 0, 0, 100, 20, 5, min_val=5, max_val=5)
    draw_slider(surface, 0, 0, 100, 20, 999, min_val=0, max_val=10)
    assert format_time(-5) == "0s"


def test_clipboard_failures_return_instead_of_raising(monkeypatch):
    from utils import copy_to_clipboard, paste_from_clipboard

    fake = types.ModuleType("pyperclip")

    class PyperclipException(Exception):
        pass

    def boom(*args):
        raise PyperclipException("no clipboard tool installed")

    fake.copy = boom
    fake.paste = boom
    monkeypatch.setitem(sys.modules, "pyperclip", fake)
    monkeypatch.setattr(pygame.scrap, "init", boom)
    monkeypatch.setattr(pygame.scrap, "put", boom)
    monkeypatch.setattr(pygame.scrap, "get", boom)

    assert copy_to_clipboard("hello") is False
    assert paste_from_clipboard() == ""
