"""Sound effects.

All sounds come from Kenney's "Digital Audio" pack (CC0, see
``assets/audio/kenney_digital-audio/License.txt``). Every event picks a random
variant from a small group, so repeated actions (coins, jumps, shots) do not
turn into a metronome.

The mixer is optional: without an audio device (CI, headless tests) every call
is a silent no-op. Volume is kept low by default — the whole point is that the
sounds sit *under* the game, not on top of it.
"""

import os
import random

import pygame

AUDIO_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "assets", "audio", "kenney_digital-audio", "Audio")

# Default master volume (0..1) — deliberately quiet
DEFAULT_VOLUME = 0.32

# event -> (gain, [file names]) ; gain is multiplied by the master volume
SOUND_GROUPS = {
    # Soft bounce blip for normal jumps — deliberately quiet so it never nags
    "jump": (0.22, ["phaseJump1", "phaseJump3", "phaseJump5"]),
    "spring": (0.42, ["phaserUp5", "phaserUp7", "phaseJump4"]),
    "coin": (0.45, ["highUp", "highDown", "pepSound2"]),
    "powerup": (0.38, ["powerUp3", "powerUp6", "powerUp9", "powerUp11"]),
    "stomp": (0.40, ["spaceTrash1", "spaceTrash3", "spaceTrash5"]),
    "hurt": (0.45, ["phaserDown1", "phaserDown2", "phaserDown3"]),
    # A wooden board snapping: crisp crackle topped with a short low "collapse"
    "break": (0.34, ["spaceTrash5", "spaceTrash3", "lowDown"]),
    "shoot": (0.18, ["laser2", "laser4", "laser7"]),
    "click": (0.22, ["tone1"]),
    "achieve": (0.45, ["twoTone1", "threeTone1"]),
    "combo": (0.25, ["pepSound3", "pepSound5"]),
    "booster": (0.35, ["powerUp1", "powerUp5", "powerUp8"]),
    "complete": (0.50, ["threeTone2"]),
    "record": (0.45, ["zapThreeToneUp"]),
}

# Minimum time between two plays of the same event (seconds)
COOLDOWNS = {
    "coin": 0.045,
    "shoot": 0.09,
    "jump": 0.12,
    "stomp": 0.06,
    "combo": 0.15,
    "click": 0.06,
    "break": 0.07,
    "hurt": 0.2,
}


class SoundManager:
    """Lazy-loading, rate-limited sound player with graceful degradation."""

    def __init__(self, audio_dir=AUDIO_DIR):
        self.audio_dir = audio_dir
        self.enabled = False
        self.master_volume = DEFAULT_VOLUME
        self._sounds = {}
        self._last_played = {}
        self._init_done = False
        self._channel_count = 16
        self._muted = False

    # ------------------------------------------------------------------
    # setup
    # ------------------------------------------------------------------
    def init(self, volume=None):
        """Initialise the mixer once. Safe to call repeatedly."""
        if self._init_done:
            if volume is not None:
                self.set_volume(volume)
            return self.enabled
        self._init_done = True

        if volume is not None:
            self.master_volume = max(0.0, min(1.0, float(volume)))

        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=44100, size=-16, channels=2,
                                  buffer=512)
            pygame.mixer.set_num_channels(self._channel_count)
        except (pygame.error, AttributeError):
            self.enabled = False
            return False

        if not os.path.isdir(self.audio_dir):
            self.enabled = False
            return False

        for event, (gain, names) in SOUND_GROUPS.items():
            variants = []
            for name in names:
                path = os.path.join(self.audio_dir, f"{name}.ogg")
                try:
                    sound = pygame.mixer.Sound(path)
                except (pygame.error, FileNotFoundError, OSError):
                    continue
                sound.set_volume(max(0.0, min(1.0, gain * self.master_volume)))
                variants.append(sound)
            if variants:
                self._sounds[event] = variants

        self.enabled = bool(self._sounds)
        return self.enabled

    # ------------------------------------------------------------------
    # playback
    # ------------------------------------------------------------------
    def set_volume(self, volume):
        """Set the master volume (0..1) and rescale loaded sounds."""
        self.master_volume = max(0.0, min(1.0, float(volume)))
        for event, variants in self._sounds.items():
            gain = SOUND_GROUPS[event][0]
            for sound in variants:
                sound.set_volume(max(0.0, min(1.0, gain * self.master_volume)))

    def set_muted(self, muted):
        self._muted = bool(muted)

    def is_muted(self):
        return self._muted

    def stop_all(self):
        """Silence everything (used on shutdown)."""
        if not self.enabled:
            return
        try:
            pygame.mixer.stop()
        except Exception:
            pass

    def play(self, event, now=None, volume_scale=1.0):
        """Play a random variant of ``event`` (rate limited)."""
        if self._muted or not self.enabled:
            return False
        variants = self._sounds.get(event)
        if not variants:
            return False

        if now is None:
            now = pygame.time.get_ticks() / 1000.0

        last = self._last_played.get(event, -999.0)
        if now - last < COOLDOWNS.get(event, 0.0):
            return False
        self._last_played[event] = now

        try:
            sound = random.choice(variants)
            channel = sound.play()
            if channel is not None and volume_scale != 1.0:
                gain = SOUND_GROUPS[event][0]
                channel.set_volume(max(0.0, min(1.0,
                                                 gain * self.master_volume * volume_scale)))
            return channel is not None
        except (pygame.error, AttributeError):
            return False


sound_manager = SoundManager()
