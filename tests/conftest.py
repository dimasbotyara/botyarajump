"""Shared test setup.

All tests run headless (dummy SDL drivers) and never touch the player's real
save file: ``settings.SAVE_FILE`` is redirected to a temp directory for every
test, and the global ``save_manager`` is reset to defaults each time.
"""

import os

# Must be set before pygame is imported anywhere
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pytest


@pytest.fixture(scope="session", autouse=True)
def _pygame():
    import pygame

    pygame.init()
    yield
    pygame.quit()


@pytest.fixture(autouse=True)
def isolated_save(tmp_path, monkeypatch):
    """Keep every test away from the real save file and from each other."""
    import settings

    monkeypatch.setattr(settings, "SAVE_FILE", str(tmp_path / "save_data.json"))
    monkeypatch.setattr(settings.save_manager, "data", settings.get_default_save_data())
    monkeypatch.setattr(settings.save_manager, "_last_save_error", None, raising=False)
    yield settings.save_manager


@pytest.fixture
def game():
    """A real Game instance on a dummy display (window surface is faked)."""
    import pygame
    from game import Game

    g = Game()
    g.window = pygame.Surface((g.virtual_w, g.virtual_h))
    yield g
    pygame.event.clear()
