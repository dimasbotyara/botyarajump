"""Icon set: bundled lucide glyphs resolve, render and are all available."""

import json
import os
import re

import pygame
import pytest

import icons as icons_module
from icons import ALIASES, IconSet, icons


ICON_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                        "assets", "icons")


@pytest.fixture(scope="module")
def codepoints():
    with open(os.path.join(ICON_DIR, "lucide-codepoints.json"), encoding="utf-8") as f:
        return json.load(f)


def _names_used_in_source():
    """Collect icon names used across the game code."""
    root = os.path.dirname(os.path.dirname(__file__))
    pattern = re.compile(r"""icon=(?:"|')([a-z0-9\-]+)(?:"|')""")
    draw_pattern = re.compile(r"""icons\.(?:draw|render|measure)\(\s*[^,]+,\s*(?:"|')([a-z0-9\-]+)(?:"|')""")

    found = set()
    for filename in os.listdir(root):
        if not filename.endswith(".py") or filename == "icons.py":
            continue
        with open(os.path.join(root, filename), encoding="utf-8") as f:
            source = f.read()
        found.update(pattern.findall(source))
        found.update(draw_pattern.findall(source))
    return found


def test_font_and_metadata_are_bundled():
    assert os.path.exists(os.path.join(ICON_DIR, "lucide.ttf"))
    assert os.path.exists(os.path.join(ICON_DIR, "lucide-codepoints.json"))
    assert os.path.exists(os.path.join(ICON_DIR, "LICENSE-Lucide.txt"))


def test_every_icon_used_in_the_game_exists(codepoints):
    missing = sorted(
        name for name in _names_used_in_source()
        if name not in codepoints and name not in ALIASES
    )
    assert missing == [], f"unknown icon names: {missing}"


def test_aliases_point_to_real_icons(codepoints):
    for alias, target in ALIASES.items():
        assert target in codepoints, f"alias {alias} -> {target} does not exist"


def test_available_flag(codepoints):
    assert icons.available("play")
    assert not icons.available("definitely-not-an-icon")


def test_render_produces_a_surface():
    surface = icons.render("play", 32, (255, 255, 255))
    assert isinstance(surface, pygame.Surface)
    assert surface.get_width() > 0 and surface.get_height() > 0


def test_render_unknown_icon_returns_none():
    assert icons.render("definitely-not-an-icon", 24, (255, 255, 255)) is None
    assert icons.draw(pygame.Surface((40, 40)), "definitely-not-an-icon",
                      (2, 2), 16, (255, 255, 255)) is None


def test_draw_changes_the_surface():
    surface = pygame.Surface((48, 48), pygame.SRCALPHA)
    icons.draw(surface, "star", (4, 4), 40, (255, 255, 255))
    colors = {surface.get_at((x, y))[:3]
              for x in range(6, 42, 3) for y in range(6, 42, 3)}
    assert colors != {(0, 0, 0)}


def test_all_icons_have_distinct_glyphs(codepoints):
    """Two different names must not silently map to the same character."""
    mapping = {name: code for name, code in codepoints.items()}
    used = {name: mapping[name] for name in _names_used_in_source()
            if name in mapping}
    assert len(set(used.values())) == len(used)


def test_icon_set_is_usable_without_display():
    """The icon font must load even on a headless run."""
    headless = IconSet()
    assert headless.available("play")
