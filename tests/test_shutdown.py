"""Quitting the game: the loop always saves and closes pygame exactly once."""

import pygame
import pytest

import game as game_module


def _spy(monkeypatch, game):
    events = []
    monkeypatch.setattr(game_module.save_manager, "save",
                        lambda: events.append("save"))
    monkeypatch.setattr(game_module.sound_manager, "stop_all",
                        lambda: events.append("sound"))
    monkeypatch.setattr(pygame, "quit", lambda: events.append("quit"))
    return events


def test_shutdown_saves_sound_and_pygame(game, monkeypatch):
    events = _spy(monkeypatch, game)

    game.shutdown()

    assert events == ["save", "sound", "quit"]
    assert game.running is False


def test_shutdown_is_idempotent(game, monkeypatch):
    events = _spy(monkeypatch, game)

    game.shutdown()
    game.shutdown()

    assert events.count("quit") == 1


def test_run_loop_leaves_cleanly_when_running_is_cleared(game, monkeypatch):
    """What the Ctrl+C handler does: flip ``running`` and let the loop finish."""
    events = _spy(monkeypatch, game)

    def _stop():
        game.running = False

    monkeypatch.setattr(game, "update", lambda dt: _stop())
    game.running = True
    game.run()

    assert events[-1] == "quit"
    assert "save" in events


def test_run_loop_still_shuts_down_on_keyboard_interrupt(game, monkeypatch):
    events = _spy(monkeypatch, game)

    def _boom(dt):
        raise KeyboardInterrupt

    monkeypatch.setattr(game, "update", _boom)
    game.running = True

    with pytest.raises(KeyboardInterrupt):
        game.run()

    assert events == ["save", "sound", "quit"]


def test_main_installs_a_silent_sigint_handler():
    """main.py must not let Ctrl+C reach the default traceback handler."""
    src = open(game_module.__file__.replace("game.py", "main.py"),
               encoding="utf-8").read()
    assert "signal.SIGINT" in src
    assert "KeyboardInterrupt" in src
