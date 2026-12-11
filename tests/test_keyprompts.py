"""Keyboard prompt assets used by the controls screen."""

import os

import pygame
import pytest

import keyprompts
from keyprompts import KeyPromptSet, keyprompts as prompts


def test_assets_are_bundled():
    assert os.path.exists(keyprompts.FONT_PATH)
    assert os.path.exists(keyprompts.MAP_PATH)
    assets_dir = os.path.dirname(os.path.dirname(keyprompts.MAP_PATH))
    assert os.path.exists(os.path.join(assets_dir, "..", "LICENSE-Kenney-InputPrompts.txt"))


def test_prompt_font_loads():
    assert prompts.available()


def test_key_mapping():
    assert prompts.for_key("K_LEFT") == "keyboard_arrow_left"
    assert prompts.for_key("K_SPACE") == "keyboard_space"
    assert prompts.for_key("K_ESCAPE") == "keyboard_escape"
    assert prompts.for_key("K_LSHIFT") == "keyboard_shift"
    assert prompts.for_key("K_a") == "keyboard_a"
    assert prompts.for_key("K_5") == "keyboard_5"
    assert prompts.for_key("K_F5") == "keyboard_f5"


def test_unknown_keys_have_no_prompt():
    assert prompts.for_key("") is None
    assert prompts.for_key(None) is None
    assert prompts.for_key("K_NOT_A_KEY") is None


def test_render_scales_to_requested_height():
    surface = prompts.render("keyboard_escape", 24)
    assert surface is not None
    assert surface.get_height() == 24


def test_draw_returns_a_rect():
    canvas = pygame.Surface((200, 100))
    rect = prompts.draw(canvas, "keyboard_arrow_left", (10, 10), 30)
    assert rect is not None
    assert rect.width > 0 and rect.height == 30

    assert prompts.draw(canvas, "nope", (0, 0), 20) is None


def test_draw_key_for_known_and_unknown_bindings():
    canvas = pygame.Surface((200, 100))
    assert prompts.draw_key(canvas, "K_SPACE", (10, 10), 24) is not None
    assert prompts.draw_key(canvas, "K_NOPE", (10, 10), 24) is None


def test_missing_font_degrades_gracefully(tmp_path):
    empty = KeyPromptSet(font_path=str(tmp_path / "missing.ttf"),
                         map_path=str(tmp_path / "missing.txt"))
    assert not empty.available()
    assert empty.render("keyboard_a", 20) is None


def test_controls_screen_draws_prompts(game):
    game.ui.state = "controls"
    game.draw()
    assert game.ui._control_rects


def test_digit_caps_are_square_and_punched_out():
    """Digits use hand-made caps: square, and the glyph is a transparent hole."""
    pygame.init()
    surf = pygame.Surface((200, 200), pygame.SRCALPHA)
    rect = prompts.draw(surf, "keyboard_4", (10, 10), 40)
    assert rect is not None
    assert rect.width == rect.height

    transparent = sum(1 for px in range(rect.x, rect.right)
                      for py in range(rect.y, rect.bottom)
                      if surf.get_at((px, py)).a == 0)
    assert transparent > 0, "the digit should be punched out of the cap"
    assert surf.get_at((rect.x + 2, rect.centery)).a == 255


def test_every_digit_key_maps_to_a_prompt():
    for digit in "0123456789":
        assert prompts.for_key(f"K_{digit}") == f"keyboard_{digit}"
        assert prompts.render(f"keyboard_{digit}", 24) is not None
