"""Sound effects: assets, volume handling and graceful headless behaviour."""

import os

import pygame
import pytest

import audio
from audio import SOUND_GROUPS, SoundManager, sound_manager


AUDIO_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                         "assets", "audio", "kenney_digital-audio", "Audio")


def test_all_sound_files_exist():
    missing = []
    for event, (gain, names) in SOUND_GROUPS.items():
        for name in names:
            if not os.path.exists(os.path.join(AUDIO_DIR, f"{name}.ogg")):
                missing.append(name)
    assert missing == []


def test_license_is_bundled():
    license_path = os.path.join(os.path.dirname(AUDIO_DIR), "License.txt")
    assert os.path.exists(license_path)


def test_manager_loads_every_group():
    manager = SoundManager()
    manager.init(0.3)
    if not manager.enabled:
        pytest.skip("no audio device available")
    assert set(manager._sounds) == set(SOUND_GROUPS)
    for variants in manager._sounds.values():
        assert variants, "every group needs at least one playable sound"


def test_volume_is_quiet_by_default():
    assert audio.DEFAULT_VOLUME <= 0.4


def test_set_volume_clamps():
    manager = SoundManager()
    manager.set_volume(5)
    assert manager.master_volume == 1.0
    manager.set_volume(-1)
    assert manager.master_volume == 0.0


def test_play_without_init_is_silent():
    manager = SoundManager()
    manager.enabled = False
    assert manager.play("coin") is False


def test_cooldown_limits_repeats():
    manager = SoundManager()
    manager.enabled = True
    manager._sounds["coin"] = [FakeSound()]
    assert manager.play("coin", now=10.0) is True
    assert manager.play("coin", now=10.001) is False
    assert manager.play("coin", now=10.5) is True


def test_mute_blocks_playback():
    manager = SoundManager()
    manager.enabled = True
    manager._sounds["coin"] = [FakeSound()]
    manager.set_muted(True)
    assert manager.play("coin", now=1.0) is False


class FakeChannel:
    def set_volume(self, value):
        self.volume = value


class FakeSound:
    def __init__(self):
        self.volume = 1.0

    def set_volume(self, value):
        self.volume = value

    def play(self):
        return FakeChannel()


def test_game_initialises_sound_system(game):
    assert game is not None


def test_settings_volume_roundtrip(isolated_save):
    assert 0 <= isolated_save.get_sound_volume() <= 100

    isolated_save.set_sound_volume(15)
    assert isolated_save.get_sound_volume() == 15

    isolated_save.set_sound_volume(500)
    assert isolated_save.get_sound_volume() == 100


def test_sound_slider_row_exists(game):
    game.ui.state = "settings"
    game.draw()
    assert "sound_volume" in game.ui._settings_rects


def test_dragging_the_sound_slider_changes_volume(game, isolated_save):
    game.ui.state = "settings"
    game.draw()

    row = game.ui._settings_rects["sound_volume_row"]
    game.handle_event(pygame.event.Event(
        pygame.MOUSEBUTTONDOWN, {"pos": (row.x + 5, row.centery), "button": 1}))
    assert game.ui._dragging_slider == "sound_volume"

    game.handle_event(pygame.event.Event(
        pygame.MOUSEMOTION, {"pos": (row.right - 5, row.centery),
                             "rel": (0, 0), "buttons": (1, 0, 0)}))
    assert isolated_save.get_sound_volume() >= 95

    game.handle_event(pygame.event.Event(
        pygame.MOUSEBUTTONUP, {"pos": (row.right - 5, row.centery),
                               "button": 1}))
    assert game.ui._dragging_slider is None
