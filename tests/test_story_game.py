"""Story mode inside the game loop: progress, finish flag, unlocking."""

import pygame

import settings
from game import GameState


def _climb_to(game, progress):
    """Move the player up to the given fraction of the chapter."""
    total = game.story_start_y - game.story_finish_y
    game.player.y = game.story_start_y - total * progress
    game.player.vy = 0.0
    game.update(1 / 60)


def test_story_level_starts(game):
    assert game.start_story_level(1)
    assert game.state == GameState.STORY_PLAYING
    assert game.story_level == 1
    assert game.story_finish_y < game.story_start_y


def test_locked_chapter_cannot_be_started(game, isolated_save):
    isolated_save.story_progress["unlocked_level"] = 1
    assert not game.start_story_level(2)
    assert game.state != GameState.STORY_PLAYING


def test_progress_follows_the_player(game):
    game.start_story_level(1)
    _climb_to(game, 0.25)
    assert 0.2 <= game.story_progress <= 0.3

    _climb_to(game, 0.75)
    assert 0.7 <= game.story_progress <= 0.8


def test_reaching_the_flag_completes_the_chapter(game, isolated_save):
    game.start_story_level(1)
    _climb_to(game, 0.5)

    game.player.y = game.story_finish_y - 40
    game.player.vy = 0.0
    game.update(1 / 60)

    assert game.state == GameState.GAME_OVER
    data = game.ui.game_over_data
    assert data["story"] is True
    assert data["completed"] is True
    assert data["story_progress"] == 1.0
    assert 1 <= data["story_stars"] <= 3
    assert isolated_save.story_progress["unlocked_level"] == 2
    assert isolated_save.story_progress["stars"]["1"] == data["story_stars"]


def test_dying_early_does_not_unlock_the_next_chapter(game, isolated_save):
    game.start_story_level(1)
    _climb_to(game, 0.2)
    game._on_player_death()

    assert game.state == GameState.GAME_OVER
    assert game.ui.game_over_data["completed"] is False
    assert isolated_save.story_progress["unlocked_level"] == 1


def test_half_way_is_enough_to_unlock(game, isolated_save):
    game.start_story_level(1)
    _climb_to(game, 0.6)
    game._on_player_death()

    assert isolated_save.story_progress["unlocked_level"] == 2
    assert game.ui.game_over_data["story_unlocked"] == 2


def test_story_progress_bar_is_drawn(game):
    game.start_story_level(1)
    _climb_to(game, 0.4)
    game.draw()  # must not raise
    assert game.story_progress > 0


def test_achievement_toasts_disappear(game):
    from achievements import AchievementNotification

    game.achievement_manager.notifications = [
        AchievementNotification("ach_first_jump")]
    for _ in range(240):  # 4 seconds
        game.update(1 / 60)

    assert game.achievement_manager.notifications == []


def test_toasts_expire_in_the_menu_too(game):
    from achievements import AchievementNotification

    game.state = GameState.MENU
    game.achievement_manager.notifications = [
        AchievementNotification("ach_first_jump")]
    for _ in range(240):
        game.update(1 / 60)

    assert game.achievement_manager.notifications == []


def test_story_result_screen_draws(game, isolated_save):
    game.start_story_level(1)
    _climb_to(game, 0.6)
    game._on_player_death()
    game.draw()  # story failure screen

    game.state = GameState.MENU
    game.start_story_level(2)
    game.player.y = game.story_finish_y - 40
    game.update(1 / 60)
    game.draw()  # story success screen


def test_story_select_starts_a_chapter(game, isolated_save):
    game.ui.state = "story_select"
    game.draw()

    card, level_num = game.ui._story_buttons[0]
    assert level_num == 1

    game.handle_event(pygame.event.Event(
        pygame.MOUSEBUTTONDOWN, {"pos": card.center, "button": 1}))

    assert game.state == GameState.STORY_PLAYING
    assert game.story_level == 1


def test_story_select_ignores_locked_chapters(game, isolated_save):
    isolated_save.story_progress["unlocked_level"] = 1
    game.ui.state = "story_select"
    game.draw()

    for card, level_num in game.ui._story_buttons:
        if level_num is None:
            game.handle_event(pygame.event.Event(
                pygame.MOUSEBUTTONDOWN, {"pos": card.center, "button": 1}))
            break

    assert game.state != GameState.STORY_PLAYING
