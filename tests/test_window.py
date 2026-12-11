"""Window / resolution handling: fixed-size window with preset sizes only."""

import pygame
import pytest

import settings
from settings import DEFAULT_HEIGHT, DEFAULT_WIDTH, WINDOW_RESOLUTIONS


def test_presets_are_ordered_and_keep_the_aspect_ratio():
    assert len(WINDOW_RESOLUTIONS) >= 3
    assert WINDOW_RESOLUTIONS == sorted(WINDOW_RESOLUTIONS, key=lambda r: r[0])
    for width, height in WINDOW_RESOLUTIONS:
        assert width < height, "the game is portrait"
        # Same 3:5 aspect ratio as the 480x800 design surface
        assert height * 3 == width * 5


def test_default_resolution_is_a_preset(isolated_save):
    assert isolated_save.get_resolution() == (DEFAULT_WIDTH, DEFAULT_HEIGHT)
    assert (DEFAULT_WIDTH, DEFAULT_HEIGHT) in WINDOW_RESOLUTIONS


def test_cycle_resolution_moves_through_the_presets(isolated_save):
    isolated_save.set_resolution(*WINDOW_RESOLUTIONS[0])
    seen = [isolated_save.get_resolution()]
    for _ in range(len(WINDOW_RESOLUTIONS)):
        isolated_save.cycle_resolution()
        seen.append(isolated_save.get_resolution())

    # Full loop: every preset is visited once and we end where we started
    assert set(seen) == set(WINDOW_RESOLUTIONS)
    assert seen[0] == seen[-1]


def test_broken_saved_resolution_falls_back_to_default(isolated_save):
    isolated_save.settings["resolution"] = ["huge", "small"]
    assert isolated_save.get_resolution() == (DEFAULT_WIDTH, DEFAULT_HEIGHT)

    isolated_save.settings["resolution"] = [1]
    assert isolated_save.get_resolution() == (DEFAULT_WIDTH, DEFAULT_HEIGHT)


def test_off_preset_resolution_does_not_crash(isolated_save):
    isolated_save.set_resolution(500, 900)
    assert isolated_save.get_resolution() == (500, 900)
    # Falls back to the default preset index when the size is not a preset
    assert isolated_save.get_resolution_index() == WINDOW_RESOLUTIONS.index(
        (DEFAULT_WIDTH, DEFAULT_HEIGHT))


def test_window_is_not_resizable(game):
    assert not (game._window_flags() & pygame.RESIZABLE)


def test_internal_render_surface_stays_at_design_size(isolated_save):
    """Changing the window size must not change physics/level geometry."""
    from game import Game

    isolated_save.set_resolution(*WINDOW_RESOLUTIONS[-1])
    g = Game()
    g.window = pygame.Surface((10, 10))

    assert (g.virtual_w, g.virtual_h) == (DEFAULT_WIDTH, DEFAULT_HEIGHT)
    assert g.screen.get_size() == (DEFAULT_WIDTH, DEFAULT_HEIGHT)
    assert g.window_w == WINDOW_RESOLUTIONS[-1][0]


def test_resize_events_are_ignored(game):
    game.window = pygame.Surface((game.window_w, game.window_h))
    before = (game.window_w, game.window_h)

    game.handle_event(pygame.event.Event(
        pygame.VIDEORESIZE, {"w": 1234, "h": 567, "size": (1234, 567)}))

    assert (game.window_w, game.window_h) == before


def test_settings_screen_exposes_a_resolution_row(game):
    game.ui.state = "settings"
    game.draw()
    assert "resolution" in game.ui._settings_rects


def test_clicking_the_resolution_row_applies_a_new_window_size(isolated_save):
    from game import Game

    g = Game()
    g.window = pygame.Surface((g.window_w, g.window_h))
    g.ui.state = "settings"
    g.draw()

    start = isolated_save.get_resolution()
    rect = g.ui._settings_rects["resolution"]
    g.handle_event(pygame.event.Event(
        pygame.MOUSEBUTTONDOWN, {"pos": rect.center, "button": 1}))

    assert isolated_save.get_resolution() != start
    assert g.window_w == isolated_save.get_resolution()[0]
