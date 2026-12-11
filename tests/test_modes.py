"""Game modes must actually do what their cards promise."""

import pytest

from game import Game, GameState


def run_frames(game, frames=120, dt=1 / 60):
    for _ in range(frames):
        game.update(dt)
        game.draw()
        if game.state != GameState.PLAYING:
            game.start_new_game(game.current_mode)


def test_hardcore_disables_powerups_and_shields(game):
    import settings

    settings.save_manager.data["equipped"]["skin"] = "ghost"
    game.start_new_game("hardcore")

    assert game.player.shields_disabled is True
    # Ghost skin must not grant its passive shield
    assert game.player.has_shield is False
    assert game.player.shield_hits == 0
    # Powerups must not spawn
    assert game.powerup_manager.enabled is False
    for _ in range(600):
        game.powerup_manager.highest_spawn_y -= 200
        game.powerup_manager._try_spawn(game.camera)
    assert game.powerup_manager.powerups == []
    # Springs and portals are gone, gaps are wider
    assert game.platform_manager.spring_chance == 0
    assert game.platform_manager.portal_chance == 0
    assert game.platform_manager.platform_gap_mult > 1.0


def test_leaving_hardcore_restores_normal_rules(game):
    game.start_new_game("hardcore")
    game.start_new_game("classic")

    assert game.player.shields_disabled is False
    assert game.powerup_manager.enabled is True
    assert game.platform_manager.spring_chance > 0
    assert game.platform_manager.platform_gap_mult == pytest.approx(1.0)


def test_hardcore_gap_stays_within_jump_height(game):
    game.start_new_game("hardcore")
    gaps = [game.platform_manager._get_platform_gap(y) for y in range(800, 4000, 40)]
    assert max(gaps) <= game.platform_manager.max_jump_height - 10 + 1e-6


def test_gravity_mode_presets_are_distinct_and_applied(game):
    presets = Game.GRAVITY_MODE_PRESETS
    assert presets["low"][0] < presets["normal"][0] < presets["heavy"][0]
    assert presets["hyper"][1] > 1.0

    game.start_new_game("gravity")
    for mode, (gravity, speed) in presets.items():
        game.gravity_mode = mode
        game._apply_gravity_mode()
        assert game.player.gravity_scale == pytest.approx(gravity)
        assert game.player.speed_scale == pytest.approx(speed)


def test_gravity_mode_shifts_during_play(game):
    game.start_new_game("gravity")
    game.player.gravity_scale = 1.0
    game.gravity_timer = 0.0
    game.update(1 / 60)
    expected = Game.GRAVITY_MODE_PRESETS[game.gravity_mode]
    assert (game.player.gravity_scale, game.player.speed_scale) == expected


def test_boss_mode_is_denser_than_classic(game):
    game.start_new_game("classic")
    classic = game.enemy_manager.spawn_chance
    game.start_new_game("boss")
    assert game.enemy_manager.spawn_chance > classic


def test_ice_mode_makes_almost_everything_icy(game):
    game.start_new_game("ice")
    pm = game.platform_manager
    assert pm.ice_chance == 1.0
    assert pm.moving_chance == 0.0
    assert pm.sand_chance == 0.0
    assert pm.conveyor_chance == 0.0


@pytest.mark.parametrize(
    "mode",
    ["classic", "lava", "dark", "gravity", "time_attack",
     "hardcore", "mirror", "boss", "ice"],
)
def test_every_mode_runs_without_crashing(game, mode):
    """Regression: Gravity Chaos and Ice Avalanche raised NameError(:random)."""
    game.start_new_game(mode)
    run_frames(game, frames=180)


def test_gravity_and_ice_survive_their_timers(game):
    for mode in ("gravity", "ice"):
        game.start_new_game(mode)
        game.gravity_timer = 0.2
        game.icicle_timer = 0.0
        run_frames(game, frames=600)


def test_story_level_resets_hardcore_rules(game):
    import settings

    settings.save_manager.data["equipped"]["skin"] = "ghost"
    game.start_new_game("hardcore")
    game.player.gravity_scale = 1.75
    assert game.start_story_level(1) is True

    assert game.player.shields_disabled is False
    assert game.player.gravity_scale == 1.0
    assert game.player.has_shield is True
