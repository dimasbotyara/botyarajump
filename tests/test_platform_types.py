"""Platform generation: every advertised platform type must actually appear."""

import collections

import pytest

from platforms import PlatformManager


def sample_types(pm, samples=600, step=55):
    counts = collections.Counter()
    for i, y in enumerate(range(800, 800 + samples * step, step)):
        counts[pm._create_reachable_platform(y).platform_type] += 1
    return counts


def fresh(mode="classic"):
    pm = PlatformManager(480, 800)
    pm.set_mode(mode)
    pm._update_difficulty()
    pm._apply_mode_overrides()
    return pm


def test_all_nine_platform_types_appear_in_classic():
    """Regression: duplicated methods silently disabled ice/sand/conveyor/portal."""
    import random

    random.seed(5)
    counts = sample_types(fresh("classic"))

    for ptype in ("normal", "moving", "breakable", "disappearing", "spring",
                  "ice", "sand", "conveyor", "portal"):
        assert counts[ptype] > 0, f"{ptype} never generated: {dict(counts)}"


def test_ice_mode_is_dominated_by_ice_and_drops_other_surface_types():
    import random

    random.seed(5)
    pm = fresh("ice")
    counts = sample_types(pm)

    total = sum(counts.values())
    assert counts["ice"] / total > 0.8
    for ptype in ("moving", "sand", "conveyor", "breakable", "disappearing"):
        assert counts[ptype] == 0, f"{ptype} should not spawn in Ice Avalanche"


def test_hardcore_never_spawns_springs_or_portals():
    import random

    random.seed(5)
    counts = sample_types(fresh("hardcore"))
    assert counts["spring"] == 0
    assert counts["portal"] == 0


@pytest.mark.parametrize("mode", ["classic", "hardcore", "ice"])
def test_generation_respects_screen_bounds(mode):
    pm = fresh(mode)
    for y in range(800, 4000, 55):
        platform = pm._create_reachable_platform(y)
        assert 0 <= platform.x <= pm.screen_width - 40
