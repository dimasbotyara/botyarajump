"""Retrying always restarts the same mode / level that was just played."""

import pygame
import pytest

import settings
from game import GameState

MODES = ["classic", "lava", "dark", "gravity", "time_attack",
         "hardcore", "mirror", "boss", "ice"]


@pytest.mark.parametrize("mode", MODES)
def test_retry_restarts_the_same_endless_mode(game, mode):
    game.start_new_game(mode)
    assert game.current_mode == mode

    game._on_player_death()
    assert game.state == GameState.GAME_OVER

    game._handle_gameover_action("retry")

    assert game.state == GameState.PLAYING
    assert game.current_mode == mode
    assert game.ui.state == "playing"


def test_retry_restarts_story_chapter(game):
    game.start_story_level(1)
    game._on_player_death()
    game._handle_gameover_action("retry")

    assert game.state == GameState.STORY_PLAYING
    assert game.story_level == 1


def test_ending_an_endless_run_clears_custom_state(game):
    game.start_new_game("lava")
    assert game.custom_level_info is None
    assert game.story_level is None


def _editor_level(game):
    editor = game._level_editor
    if editor is None:
        game._open_level_editor()
        editor = game._level_editor
    editor.reset()
    for i in range(8):
        editor._place_object("platform_normal", 4, 192 - i * 2, width=3)
    editor.start_pos = (5, 193)
    return editor.export_level_data()


def test_editor_test_run_spawns_on_solid_ground(game):
    data = _editor_level(game)
    game.start_editor_test(data)

    player_y = game.player.y
    for _ in range(90):  # 1.5 seconds without input
        game.update(1 / 60)

    assert game.player.alive
    assert game.state == GameState.PLAYING
    # The player must land on the exported start platform instead of falling
    assert game.player.y <= player_y + 60


def test_editor_test_is_not_a_story_run(game):
    data = _editor_level(game)
    game.start_editor_test(data)

    assert game.story_level is None
    assert game.state == GameState.PLAYING

    game._on_player_death()

    assert game.ui.game_over_data.get("story") is None
    assert game.ui.game_over_data.get("completed") is None
    assert settings.save_manager.story_progress["unlocked_level"] == 1


def test_editor_test_retry_reloads_the_same_level(game):
    data = _editor_level(game)
    game.start_editor_test(data)
    spawn_y = game.player.y

    game._on_player_death()
    game._handle_gameover_action("retry")

    assert game.state == GameState.PLAYING
    assert game.custom_level_info == {"editor_test": True}
    assert game.current_mode == "custom"
    assert abs(game.player.y - spawn_y) < 1


def test_editor_test_menu_returns_to_the_editor(game):
    data = _editor_level(game)
    game.start_editor_test(data)

    game._on_player_death()
    game._handle_gameover_action("menu")

    assert game.ui.state == "level_editor"


def test_custom_level_retry_reloads_the_file(game, tmp_path, isolated_save):
    import json

    data = _editor_level(game)
    path = tmp_path / "mine.json"
    path.write_text(json.dumps(data), encoding="utf-8")

    assert game.start_custom_level({"filepath": str(path), "name": "Mine"})
    spawn_y = game.player.y

    game._on_player_death()
    game._handle_gameover_action("retry")

    assert game.state == GameState.PLAYING
    assert game.current_mode == "custom"
    assert abs(game.player.y - spawn_y) < 1
    assert game.custom_level_info["filepath"] == str(path)
