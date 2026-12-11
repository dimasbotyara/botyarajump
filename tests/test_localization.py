"""Localization: every string exists in both languages and every used key exists."""

import glob
import os
import re

import localization
from localization import TEXTS, get_text

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_every_string_has_en_and_ru():
    missing = []
    for key, value in TEXTS.items():
        for lang in ("en", "ru"):
            if not value.get(lang, "").strip():
                missing.append(f"{key}.{lang}")
    assert missing == [], f"missing translations: {missing}"


def test_get_text_switches_language():
    assert get_text("menu_play", "en") != get_text("menu_play", "ru")
    assert get_text("menu_play", "ru") == TEXTS["menu_play"]["ru"]


def test_unknown_key_falls_back_to_key():
    assert get_text("definitely_not_a_key", "en") == "definitely_not_a_key"


def test_every_key_used_in_code_exists():
    used = set()
    pattern = re.compile(r"get_text\(\s*[\"']([A-Za-z0-9_]+)[\"']")
    for path in glob.glob(os.path.join(ROOT, "*.py")):
        with open(path, encoding="utf-8") as f:
            used |= set(pattern.findall(f.read()))

    missing = sorted(k for k in used if k not in TEXTS)
    assert missing == [], f"keys used in code but missing in TEXTS: {missing}"
    assert len(used) > 50  # sanity: we actually scanned the source


def test_mode_keys_exist_for_every_mode():
    for mode in ("classic", "lava", "dark", "gravity", "time_attack",
                 "hardcore", "mirror", "boss", "ice"):
        assert f"mode_{mode}_title" in TEXTS
        assert f"mode_{mode}_desc" in TEXTS
