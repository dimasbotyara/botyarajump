"""Player physics: gravity scaling and frame-rate independence."""

import pytest

from player import Player
from utils import frame_rate_factor, decay_factor


def make_player():
    return Player(100, 100, 480)


def simulate(player, seconds, dt):
    steps = max(1, int(round(seconds / dt)))
    for _ in range(steps):
        player.update(dt)


def test_gravity_scale_changes_fall_acceleration():
    normal = make_player()
    light = make_player()
    heavy = make_player()
    light.gravity_scale = 0.5
    heavy.gravity_scale = 2.0

    # Short window: the base fall speed cap (15) must not mask the difference
    simulate(normal, 0.2, 1 / 60)
    simulate(light, 0.2, 1 / 60)
    simulate(heavy, 0.2, 1 / 60)

    assert light.vy < normal.vy < heavy.vy
    # Roughly proportional to the scale
    assert light.vy == pytest.approx(normal.vy * 0.5, rel=0.1)
    assert heavy.vy == pytest.approx(normal.vy * 2.0, rel=0.1)


def test_speed_scale_changes_travel():
    normal = make_player()
    fast = make_player()
    fast.speed_scale = 1.25
    for p in (normal, fast):
        p.vy = 6.0

    y0_normal, y0_fast = normal.y, fast.y
    simulate(normal, 0.2, 1 / 60)
    simulate(fast, 0.2, 1 / 60)

    assert (fast.y - y0_fast) > (normal.y - y0_normal)


def test_frame_rate_independent_factor_matches_reference():
    # The dt-correct helper must reproduce the old 60 FPS value exactly
    assert frame_rate_factor(0.3, 1 / 60) == pytest.approx(0.3, rel=1e-6)
    assert decay_factor(0.8, 1 / 60) == pytest.approx(0.8, rel=1e-6)
    # At half the frame rate the per-frame weight must be larger, never > 1
    assert 0.3 < frame_rate_factor(0.3, 1 / 30) < 1.0
    # And it must stay sane for absurd dt values
    assert 0 <= frame_rate_factor(0.3, 5.0) <= 1.0
    assert 0 <= decay_factor(0.8, 5.0) <= 1.0


def test_horizontal_movement_is_frame_rate_independent():
    """Same input, same elapsed time -> same distance at 60 and 144 FPS."""
    slow = make_player()
    fast = make_player()
    for p in (slow, fast):
        p._move_right = True

    simulate(slow, 1.0, 1 / 60)
    simulate(fast, 1.0, 1 / 144)

    # Allow a few pixels of stepping error, but not a 2x handling difference
    assert abs(slow.x - fast.x) < 4.0, (slow.x, fast.x)


def test_squash_and_stretch_settles_same_at_any_fps():
    slow = make_player()
    fast = make_player()
    for p in (slow, fast):
        p.scale_x, p.scale_y = 0.55, 1.6

    simulate(slow, 0.5, 1 / 60)
    simulate(fast, 0.5, 1 / 144)

    assert slow.scale_y == pytest.approx(fast.scale_y, abs=0.02)
    assert slow.scale_y == pytest.approx(1.0, abs=0.02)


def test_reset_restores_physics_modifiers_and_shield():
    p = make_player()
    p.gravity_scale = 1.7
    p.speed_scale = 1.3
    p.has_shield = False
    p.shield_hits = 0
    p.reset(100, 100)

    assert p.gravity_scale == 1.0
    assert p.speed_scale == 1.0

    # Ghost skin must get its passive shield on every new run, not just the first
    import settings

    settings.save_manager.data["equipped"]["skin"] = "ghost"
    p.reset(100, 100)
    assert p.has_shield is True and p.shield_hits == 1

    # ...unless shields are disabled (Hardcore)
    p.shields_disabled = True
    p.reset(100, 100)
    assert p.has_shield is False


def jump_apex(dt):
    p = make_player()
    p.y = 600
    p.jump()
    start = p.y
    apex = start
    for i in range(1000):
        p.update(dt)
        apex = min(apex, p.y)
        if i > 2 and p.vy > 0:
            break
    return start - apex


@pytest.mark.parametrize("dt", [1 / 144, 1 / 60, 1 / 30])
def test_jump_height_is_frame_rate_independent(dt):
    """Regression: Euler integration made 30 FPS jumps ~7% shorter."""
    expected = (12 ** 2) / (2 * 0.5)  # v^2 / 2g
    assert jump_apex(dt) == pytest.approx(expected, abs=1.5)
