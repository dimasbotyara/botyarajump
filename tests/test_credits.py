"""The credits screen: data, licensing and navigation."""

import re

import pygame
import pytest

import credits
import ui
from localization import TEXTS
from icons import icons


def test_version_is_semver():
    assert re.fullmatch(r"\d+\.\d+\.\d+", credits.__version__)
    assert credits.VERSION_TAG == f"v{credits.__version__}"


def test_credit_rows_have_licence_and_link():
    rows = list(credits.iter_rows())
    assert len(rows) == sum(len(s["items"]) for s in credits.CREDIT_SECTIONS)
    assert len(rows) >= 8

    for _section, item in rows:
        assert item["name"].strip()
        assert item["licence"].strip()
        assert item["url"].startswith("https://")
        assert item["icon"]


def test_credits_mention_the_engine_and_our_assets():
    names = {item["name"] for _section, item in credits.iter_rows()}
    for required in ("pygame-ce", "Lucide", "Kenney Input Prompts",
                     "Kenney Digital Audio", "Nunito", "JetBrains Mono"):
        assert required in names


def test_every_credit_string_is_translated():
    keys = set()
    for section in credits.CREDIT_SECTIONS:
        keys.add(section["title"])
        keys.update(item["role"] for item in section["items"])
    keys.update({"credits_title", "credits_hint", "credits_thanks",
                 "credits_section_engine", "credits_section_assets",
                 "credits_section_fonts", "menu_credits"})

    for key in keys:
        assert key in TEXTS, f"missing localization key {key}"
        assert TEXTS[key].get("en"), key
        assert TEXTS[key].get("ru"), key


def test_every_credit_icon_exists_in_the_icon_font():
    for _section, item in credits.iter_rows():
        assert icons.available(item["icon"]), item["icon"]


def test_credits_screen_draws_with_every_row(game, monkeypatch):
    drawn = []
    monkeypatch.setattr(ui, "open_url", lambda url: drawn.append(url))

    game.ui.state = "credits"
    game.ui.credits_scroll = 0
    game.draw()

    assert len(game.ui._credit_rects) == len(list(credits.iter_rows()))


def test_clicking_a_credit_row_opens_the_link(game, monkeypatch):
    opened = []
    monkeypatch.setattr(ui, "open_url", lambda url: opened.append(url))

    game.ui.state = "credits"
    game.ui.credits_scroll = 0
    game.draw()

    rect, url = game.ui._credit_rects[0]
    game.ui.handle_credits(pygame.event.Event(
        pygame.MOUSEBUTTONDOWN, {"pos": rect.center, "button": 1}))

    assert opened == [url]


def test_credits_back_button_and_escape(game):
    game.ui.state = "credits"
    game.draw()

    assert game.ui.handle_credits(pygame.event.Event(
        pygame.MOUSEBUTTONDOWN, {"pos": (30, 25), "button": 1})) == "back"
    assert game.ui.handle_credits(pygame.event.Event(
        pygame.KEYDOWN, {"key": pygame.K_ESCAPE})) == "back"


def test_credits_scroll_is_clamped(game):
    game.ui.state = "credits"
    game.draw()
    game.ui.handle_credits(pygame.event.Event(pygame.MOUSEWHEEL, {"y": -50}))
    assert 0 <= game.ui.credits_scroll <= game.ui.credits_max_scroll


def test_menu_has_a_credits_button_before_quit(game):
    game.ui.state = "main_menu"
    game.draw()

    assert len(game.ui._menu_buttons) == 11
    quit_rect = game.ui._menu_buttons[-1]
    credits_rect = game.ui._menu_buttons[-2]

    assert game.ui.handle_main_menu(pygame.event.Event(
        pygame.MOUSEBUTTONDOWN, {"pos": credits_rect.center, "button": 1})) == "credits"
    assert game.ui.handle_main_menu(pygame.event.Event(
        pygame.MOUSEBUTTONDOWN, {"pos": quit_rect.center, "button": 1})) == "quit"


def test_menu_button_opens_the_credits_screen(game):
    game.ui.state = "main_menu"
    game.draw()
    credits_rect = game.ui._menu_buttons[-2]

    game.handle_event(pygame.event.Event(
        pygame.MOUSEBUTTONDOWN, {"pos": credits_rect.center, "button": 1}))

    assert game.ui.state == "credits"


def test_credits_screen_is_not_squeezed_by_the_old_footer():
    """The bottom attribution strip is gone, so nothing overlaps the rows."""
    src = open(ui.__file__, encoding="utf-8").read()
    assert "Icons: Lucide (ISC)" not in src
