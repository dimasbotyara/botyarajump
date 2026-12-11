"""Kenney input prompts — key-cap graphics for control bindings.

The project bundles the "Keyboard & Mouse" set of the Kenney Input Prompts
pack (CC0, see ``assets/prompts/LICENSE-Kenney-InputPrompts.txt``). Its font
maps every key name to a coloured key-cap glyph, so the UI can draw a real
keyboard prompt at any size instead of writing "K_LEFT" or a tofu arrow.

Usage::

    keyprompts.draw(surface, "keyboard_arrow_left", (10, 10), 26)
    keyprompts.for_key("K_ESCAPE")        # -> "keyboard_escape"
    keyprompts.draw_key(surface, "K_LSHIFT", rect, 24)

Missing names simply render nothing, so the UI can fall back to plain text.
"""

import os

import pygame

BASE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "assets", "prompts", "keyboard", "Fonts")
FONT_PATH = os.path.join(BASE_DIR, "kenney_input_keyboard_&_mouse.ttf")
MAP_PATH = os.path.join(BASE_DIR, "kenney_input_keyboard_&_mouse_map.txt")

# How tall the glyph box is compared to the wanted cap height. The font packs
# the cap into roughly a third of its em box.
_RENDER_SIZE = 120

# Kenney's font draws "4" in an open-top style that reads like a "Ч" in the
# UI, so the digits are rendered as hand-made caps with a real font instead.
TEXT_FONT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "assets", "fonts", "Nunito-ExtraBold.ttf")
_TEXT_CAPS = {f"keyboard_{digit}": digit for digit in "0123456789"}
_CAP_COLOR = (250, 250, 252)

# pygame key constant (without the "K_" prefix) -> prompt name
_KEY_TO_PROMPT = {
    "LEFT": "keyboard_arrow_left",
    "RIGHT": "keyboard_arrow_right",
    "UP": "keyboard_arrow_up",
    "DOWN": "keyboard_arrow_down",
    "SPACE": "keyboard_space",
    "RETURN": "keyboard_enter",
    "KP_ENTER": "keyboard_enter",
    "ESCAPE": "keyboard_escape",
    "TAB": "keyboard_tab",
    "BACKSPACE": "keyboard_backspace",
    "DELETE": "keyboard_delete",
    "INSERT": "keyboard_insert",
    "HOME": "keyboard_home",
    "END": "keyboard_end",
    "PAGEUP": "keyboard_page_up",
    "PAGEDOWN": "keyboard_page_down",
    "LSHIFT": "keyboard_shift",
    "RSHIFT": "keyboard_shift",
    "LCTRL": "keyboard_ctrl",
    "RCTRL": "keyboard_ctrl",
    "LALT": "keyboard_alt",
    "RALT": "keyboard_alt",
    "CAPSLOCK": "keyboard_capslock",
    "NUMLOCK": "keyboard_numlock",
    "PRINTSCREEN": "keyboard_printscreen",
    "SCROLLLOCK": "keyboard_scroll_lock",
    "PAUSE": "keyboard_pause_break",
    "MINUS": "keyboard_minus",
    "EQUALS": "keyboard_equals",
    "COMMA": "keyboard_comma",
    "PERIOD": "keyboard_period",
    "SLASH": "keyboard_slash_forward",
    "BACKSLASH": "keyboard_slash_back",
    "SEMICOLON": "keyboard_semicolon",
    "QUOTE": "keyboard_apostrophe",
    "BACKQUOTE": "keyboard_tilde",
    "LEFTBRACKET": "keyboard_bracket_open",
    "RIGHTBRACKET": "keyboard_bracket_close",
    "KP_PLUS": "keyboard_numpad_plus",
}

for _index in range(1, 13):
    _KEY_TO_PROMPT[f"F{_index}"] = f"keyboard_f{_index}"

for _digit in "0123456789":
    _KEY_TO_PROMPT[_digit] = f"keyboard_{_digit}"
for _letter in "abcdefghijklmnopqrstuvwxyz":
    _KEY_TO_PROMPT[_letter.upper()] = f"keyboard_{_letter}"


class KeyPromptSet:
    """Loads the Kenney prompt font and draws cropped, scaled key caps."""

    def __init__(self, font_path=FONT_PATH, map_path=MAP_PATH):
        self._map = {}
        self._font = None
        self._font_path = font_path
        self._font_failed = False
        self._text_font = None
        self._cache = {}
        self._load_map(map_path)

    # -- loading ---------------------------------------------------------
    def _ensure_font(self):
        """Load the font on first use (pygame.font may not be ready at import)."""
        if self._font is not None or self._font_failed:
            return self._font
        try:
            if not pygame.font.get_init():
                pygame.font.init()
            self._font = pygame.font.Font(self._font_path, _RENDER_SIZE)
        except Exception:
            self._font = None
            self._font_failed = True
        return self._font

    def _ensure_text_font(self):
        """Font used for hand-drawn digit caps (lazy, silent on failure)."""
        if self._text_font is not None:
            return self._text_font
        try:
            if not pygame.font.get_init():
                pygame.font.init()
            self._text_font = pygame.font.Font(TEXT_FONT_PATH, 64)
        except Exception:
            self._text_font = None
        return self._text_font

    def _render_text_cap(self, label, height):
        """Draw a square key cap with ``label`` punched out of it."""
        h = max(8, int(height))
        cached = self._cache.get(("text", label, h))
        if cached is not None:
            return cached

        surf = pygame.Surface((h, h), pygame.SRCALPHA)
        pygame.draw.rect(surf, _CAP_COLOR, surf.get_rect(),
                         border_radius=max(2, int(round(h * 0.2))))

        font = self._ensure_text_font()
        if font is not None:
            glyph = font.render(label, True, (255, 255, 255))
            bounds = glyph.get_bounding_rect()
            if bounds.width > 0 and bounds.height > 0:
                glyph = glyph.subsurface(bounds).copy()
                scale = (h * 0.58) / glyph.get_height()
                glyph = pygame.transform.smoothscale(
                    glyph, (max(1, int(round(glyph.get_width() * scale))),
                            max(1, int(round(glyph.get_height() * scale)))))
                mask = pygame.mask.from_surface(glyph)
                if mask.count():
                    cut = mask.to_surface(setcolor=(0, 0, 0, 0),
                                          unsetcolor=(255, 255, 255, 255))
                    surf.blit(cut, glyph.get_rect(center=(h // 2, h // 2)),
                              special_flags=pygame.BLEND_RGBA_MULT)

        self._cache[("text", label, h)] = surf
        return surf

    def _load_map(self, path):
        try:
            with open(path, "r", encoding="utf-8-sig") as f:
                for line in f:
                    line = line.strip().replace("\r", "")
                    if not line or ":" not in line:
                        continue
                    name, code = line.split(":", 1)
                    code = code.strip().replace("U+", "")
                    try:
                        self._map[name.strip()] = chr(int(code, 16))
                    except ValueError:
                        continue
        except OSError:
            self._map = {}

    # -- queries ---------------------------------------------------------
    def available(self):
        return self._ensure_font() is not None and bool(self._map)

    def has(self, name):
        return self._ensure_font() is not None and name in self._map

    def char(self, name):
        return self._map.get(name)

    def for_key(self, key_name):
        """Map a pygame key name ("K_LEFT", "K_a") to a prompt name."""
        if not key_name:
            return None
        name = key_name[2:] if key_name.startswith("K_") else key_name
        return _KEY_TO_PROMPT.get(name.upper()) or _KEY_TO_PROMPT.get(name)

    # -- rendering -------------------------------------------------------
    def render(self, name, height):
        """Return a key-cap surface scaled to ``height`` px (or None)."""
        if name in _TEXT_CAPS:
            return self._render_text_cap(_TEXT_CAPS[name], height)
        if self._ensure_font() is None:
            return None
        char = self._map.get(name)
        if not char:
            return None

        height = max(8, int(height))
        cached = self._cache.get((name, height))
        if cached is not None:
            return cached

        raw = self._ensure_font().render(char, True, (255, 255, 255))
        bounds = raw.get_bounding_rect()
        if bounds.width <= 0 or bounds.height <= 0:
            return None

        cropped = raw.subsurface(bounds).copy()
        # Keep the key cap's aspect ratio, scale by the requested height
        scale = height / cropped.get_height()
        size = (max(1, int(round(cropped.get_width() * scale))), height)
        scaled = pygame.transform.smoothscale(cropped, size)

        self._cache[(name, height)] = scaled
        return scaled

    def draw(self, surface, name, pos, height, center=False):
        """Draw a key cap. Returns its rect, or None when unknown."""
        surf = self.render(name, height)
        if surf is None:
            return None
        rect = surf.get_rect()
        if center:
            rect.center = pos
        else:
            rect.topleft = pos
        surface.blit(surf, rect)
        return rect

    def draw_key(self, surface, key_name, pos, height, center=False):
        """Draw the prompt for a pygame key name, if we have one."""
        prompt = self.for_key(key_name)
        if not prompt:
            return None
        return self.draw(surface, prompt, pos, height, center=center)


keyprompts = KeyPromptSet()
