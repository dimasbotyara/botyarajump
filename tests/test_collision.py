"""Platform landing: swept collision must work at any frame rate."""

import pytest

from platforms import (
    BreakablePlatform,
    NormalPlatform,
    PlatformManager,
    SpringPlatform,
)
from player import Player


def falling_player(x=210, y=400, vy=6.0):
    p = Player(x, y, 480)
    p.vy = vy
    p.alive = True
    return p


def fall_until_landed(player, pm, dt, max_frames=400):
    for frame in range(max_frames):
        player.update(dt)
        if player.alive and player.is_falling():
            hit = pm.check_collision(player, dt)
            if hit:
                return hit, frame
        if player.y > 1200:
            break
    return None, max_frames


@pytest.mark.parametrize("dt", [1 / 144, 1 / 60, 1 / 45, 1 / 30, 0.05, 0.1])
@pytest.mark.parametrize("vy", [4, 10, 15])
def test_lands_on_platform_at_any_frame_rate(dt, vy):
    """Regression: at 30 FPS or on a lag spike the player fell through."""
    pm = PlatformManager(480, 800)
    pm.platforms.clear()
    platform = NormalPlatform(200, 500)
    pm.platforms.append(platform)

    player = falling_player(vy=vy)
    hit, _ = fall_until_landed(player, pm, dt)

    assert hit is platform, f"tunneled through at dt={dt}, vy={vy}"
    assert player.y == pytest.approx(500 - player.height)
    # It also bounces back up (NormalPlatform returns jump velocity)
    assert player.vy < 0


def test_lands_while_slow_motion_is_active():
    pm = PlatformManager(480, 800)
    pm.platforms.clear()
    pm.platforms.append(NormalPlatform(200, 500))

    player = falling_player(vy=15)
    player.slowmo_active = True
    player.slowmo_timer = 5
    hit, _ = fall_until_landed(player, pm, 1 / 60)
    assert hit is not None


def test_does_not_land_while_moving_up():
    pm = PlatformManager(480, 800)
    pm.platforms.clear()
    pm.platforms.append(NormalPlatform(200, 500))

    player = falling_player()
    player.vy = -12  # jumping up through the platform
    for _ in range(10):
        player.update(1 / 60)
        assert pm.check_collision(player, 1 / 60) is None


def test_does_not_land_when_horizontally_beside_platform():
    pm = PlatformManager(480, 800)
    pm.platforms.clear()
    pm.platforms.append(NormalPlatform(20, 500))  # far to the left

    player = falling_player(x=300)
    hit, _ = fall_until_landed(player, pm, 1 / 60)
    assert hit is None


def test_does_not_land_from_far_below():
    """Standing under a platform and sinking must not snap the player onto it."""
    pm = PlatformManager(480, 800)
    pm.platforms.clear()
    pm.platforms.append(NormalPlatform(200, 300))

    player = falling_player()
    player.y = 500  # already way below the platform
    player.vy = 10
    assert pm.check_collision(player, 1 / 60) is None


def test_lands_on_highest_platform_when_several_are_crossed():
    pm = PlatformManager(480, 800)
    pm.platforms.clear()
    low = NormalPlatform(200, 520)
    high = NormalPlatform(200, 500)
    pm.platforms.extend([low, high])

    player = falling_player(vy=15)
    hit, _ = fall_until_landed(player, pm, 0.1)
    assert hit is high


def test_spring_platform_launches_player_higher():
    pm = PlatformManager(480, 800)
    pm.platforms.clear()
    pm.platforms.append(SpringPlatform(200, 500))

    player = falling_player()
    hit, _ = fall_until_landed(player, pm, 1 / 60)
    assert isinstance(hit, SpringPlatform)
    assert player.vy == pytest.approx(-12 * 1.8)


def test_breakable_platform_breaks_after_landing():
    pm = PlatformManager(480, 800)
    pm.platforms.clear()
    platform = BreakablePlatform(200, 500)
    pm.platforms.append(platform)

    player = falling_player()
    fall_until_landed(player, pm, 1 / 60)
    for _ in range(60 * 3):
        platform.update(1 / 60)
    assert platform.alive is False
