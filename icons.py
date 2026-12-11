"""Lucide icon font support.

The game ships the official Lucide icon font (ISC licence, see
``assets/icons/LICENSE-Lucide.txt``) together with the codepoint map, so the
UI can draw crisp vector-derived icons at any size without extra image assets.

Icons are referenced by their Lucide names, e.g. ``icons.draw(surface,
"shopping-bag", (x, y), 18)``. Use :func:`icons.available` to check whether a
name exists in the bundled version — missing names simply render nothing, so
the UI degrades gracefully instead of crashing.
"""

import json
import os

import pygame

ICON_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "icons")
FONT_PATH = os.path.join(ICON_DIR, "lucide.ttf")
CODEPOINTS_PATH = os.path.join(ICON_DIR, "lucide-codepoints.json")

# Semantic aliases used across the UI (keeps call sites readable)
ALIASES = {
    "back": "arrow-left",
    "quit": "log-out",
    "coin": "coins",
    "shop": "shopping-bag",
    "quests": "target",
    "achievements": "trophy",
    "statistics": "chart-column",
    "editor": "pencil-ruler",
    "custom_levels": "folder-open",
    "story": "book-open",
    "credits": "scroll-text",
    "play": "play",
    "pause": "pause",
    "lock": "lock",
    "star": "star",
    "time": "clock",
}


class IconSet:
    """Loads the Lucide font and renders named icons."""

    def __init__(self, font_path=FONT_PATH, codepoints_path=CODEPOINTS_PATH):
        self._font_path = font_path
        self._codepoints = {}
        self._fonts = {}
        self._cache = {}
        self._load_codepoints(codepoints_path)

    def _load_codepoints(self, path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                self._codepoints = json.load(f)
        except (OSError, ValueError):
            self._codepoints = {}

    def available(self, name):
        return self.resolve(name) in self._codepoints

    def resolve(self, name):
        return ALIASES.get(name, name)

    def char(self, name):
        """Return the private-use character for an icon, or None."""
        codepoint = self._codepoints.get(self.resolve(name))
        if codepoint is None:
            return None
        return chr(codepoint)

    def _font(self, size):
        if size not in self._fonts:
            try:
                self._fonts[size] = pygame.font.Font(self._font_path, size)
            except Exception:
                self._fonts[size] = None
        return self._fonts[size]

    def render(self, name, size, color=(255, 255, 255), alpha=255):
        """Render an icon surface (or None if the icon is unavailable)."""
        ch = self.char(name)
        font = self._font(size)
        if ch is None or font is None:
            return None

        key = (self.resolve(name), size, tuple(color))
        surf = self._cache.get(key)
        if surf is None:
            try:
                surf = font.render(ch, True, color)
            except Exception:
                return None
            self._cache[key] = surf

        if alpha < 255:
            surf = surf.copy()
            surf.set_alpha(alpha)
        return surf

    def draw(self, surface, name, pos, size, color=(255, 255, 255),
             alpha=255, center=False):
        """Draw an icon. ``pos`` is the top-left corner or the center point."""
        surf = self.render(name, size, color, alpha)
        if surf is None:
            return None
        rect = surf.get_rect()
        if center:
            rect.center = pos
        else:
            rect.topleft = pos
        surface.blit(surf, rect)
        return rect

    def measure(self, name, size):
        """Return the (width, height) of an icon at the given size."""
        surf = self.render(name, size)
        if surf is None:
            return (0, 0)
        return surf.get_size()


# Global icon set
icons = IconSet()
