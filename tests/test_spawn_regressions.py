"""Regression tests for the bug-hunt fixes:

* coins/enemies spawned so rarely (and at random unreachable spots) that most
  screens were empty — density must be several times higher and coins must
  float over platforms, ground enemies must stand on them;
* authored levels (story/custom/editor) leaked procedural spawns — chapter 1
  (designed enemy-free) gained random monsters, powerups and coins;
* height score stayed 0 in deep custom levels (measured from a fixed y=800);
* moving platforms double-counted landings in the statistics;
* kill bonuses were eaten when the height score overtook them;
* pause -> restart in a custom level silently became an endless game;
* stomping a multi-HP enemy at high fall speed could skip the stomp band
  and/or damage the player for the bounce;
* story generator floated ground enemies in mid-air and made "moving"
  platforms move 3-4 px; localization had duplicate keys; ESC could not
  cancel a control rebind; a free booster would equip as the player's skin;
  the editor imported pixel-format levels with exploded coordinates.
"""

import json
import os
import random

import pygame
import pytest

from camera import Camera
from coins import CoinManager
from enemies import EnemyManager, create_enemy, Enemy
from game import GameState
from platforms import MovingPlatform, NormalPlatform
from player import Player


def _climb_with_ladder(difficulty="normal", climb_px=20000):
    """Run both spawners against a platform ladder while the camera climbs.

    Returns (coins_seen, enemies_seen, ladder) with every spawned object kept
    alive in a dict keyed by id(), so the counts are cumulative spawns.
    """
    from settings import save_manager

    save_manager.data["settings"]["difficulty"] = difficulty
    random.seed(20261226)

    ladder = [NormalPlatform(200 + (i % 3) * 40, 800 - i * 70)
              for i in range(climb_px // 70 + 60)]
    cam = Camera(480, 800)
    player = Player(240, 700, 480)
    coin_manager = CoinManager(480, 800)
    enemy_manager = EnemyManager(480, 800)
    assert coin_manager.spawn_chance > 0.1  # sanity: new difficulty table

    seen_coins = {}
    seen_enemies = {}
    for step in range(climb_px + 1):
        cam.y_offset = -step
        cam._target_y = cam.y_offset
        player.x, player.y = 240, cam.y_offset + 700
        coin_manager.update(1 / 60, player, cam, ladder)
        enemy_manager.update(1 / 60, player, cam, ladder)
        for coin in coin_manager.coins:
            seen_coins.setdefault(id(coin), coin)
        for enemy in enemy_manager.enemies:
            seen_enemies.setdefault(id(enemy), enemy)

    return list(seen_coins.values()), list(seen_enemies.values()), ladder


# ------------------------------------------------------------------- density

def test_coin_density_and_platform_placement(isolated_save):
    coins, _, ladder = _climb_with_ladder("normal", climb_px=20000)
    # Old rate was ~2 coins/1000px at unreachable random x; new table targets
    # ~7/1000px including clusters.
    assert len(coins) >= 100, f"only {len(coins)} coins spawned per 20000px"

    on_platform = 0
    for coin in coins:
        for plat in ladder:
            if (abs(coin.y - (plat.y - 36)) <= 30
                    and plat.x - 40 <= coin.x <= plat.x + plat.width + 40):
                on_platform += 1
                break
    assert on_platform >= 0.9 * len(coins), (
        f"coins must float over platforms, only {on_platform}/{len(coins)} did")


def test_enemy_density_and_ground_enemies_stand_on_platforms(isolated_save):
    coins, enemies, ladder = _climb_with_ladder("normal", climb_px=20000)
    # Old rate: ~0.6 enemies/1000px (~12 per 20000px, half the screens empty).
    assert len(enemies) >= 18, f"only {len(enemies)} enemies spawned per 20000px"

    for enemy in enemies:
        if enemy.enemy_type not in (Enemy.SLUG, Enemy.SNAKE):
            continue
        standing = any(
            abs((enemy.y + enemy.height) - plat.y) <= 2
            and plat.x - 2 <= enemy.x <= plat.x + plat.width
            for plat in ladder)
        assert standing, f"{enemy.enemy_type} spawned floating in mid-air"


def test_spawn_rates_scale_with_difficulty(isolated_save):
    from settings import DIFFICULTY_SETTINGS

    for name, diff in DIFFICULTY_SETTINGS.items():
        # Every difficulty must be far denser than the old 0.03-0.15 table.
        assert diff["coin_spawn_chance"] >= 0.24, name
        assert diff["enemy_spawn_chance"] >= 0.08, name
    assert (DIFFICULTY_SETTINGS["hard"]["enemy_spawn_chance"]
            > DIFFICULTY_SETTINGS["easy"]["enemy_spawn_chance"])
    assert (DIFFICULTY_SETTINGS["easy"]["coin_spawn_chance"]
            > DIFFICULTY_SETTINGS["hard"]["coin_spawn_chance"])


def test_spawners_still_work_without_platform_data(isolated_save):
    """Backwards compatibility: update() without platforms falls back to the
    old random-x spawning instead of stalling forever."""
    random.seed(3)
    cam = Camera(480, 800)
    player = Player(240, 700, 480)
    coins = CoinManager(480, 800)
    coins.spawn_chance = 1.0
    for step in range(120):
        cam.y_offset = -step * 10
        coins.update(1 / 60, player, cam)
    assert len(coins.coins) >= 5


# ------------------------------------------------- authored (finite) levels

def test_story_chapter_1_gains_no_procedural_spawns(game):
    assert game.start_story_level(1)
    designed = (len(game.enemy_manager.enemies), len(game.coin_manager.coins),
                len(game.powerup_manager.powerups))
    assert designed[0] == 0  # chapter 1 is designed enemy-free

    # Even with every spawn chance forced to 1.0 nothing new may appear.
    game.enemy_manager.spawn_chance = 1.0
    game.coin_manager.spawn_chance = 1.0
    game.powerup_manager.spawn_chances = {
        k: 1.0 for k in game.powerup_manager.spawn_chances}
    for _ in range(60):
        game.update(1 / 60)

    now = (len(game.enemy_manager.enemies), len(game.coin_manager.coins),
           len(game.powerup_manager.powerups))
    assert now == designed


def _write_minimal_level(tmp_path):
    level = {
        "name": "T", "grid_size": 32,
        "platforms": [
            {"x": 8, "y": 197, "width": 4, "type": "normal", "is_start": True},
            {"x": 8, "y": 5, "width": 4, "type": "normal", "is_finish": True},
        ],
        "finish_y": 5,
        # no enemies / coins / powerups at all
    }
    path = tmp_path / "level.json"
    path.write_text(json.dumps(level), encoding="utf-8")
    return str(path)


@pytest.mark.parametrize("kind", ["custom", "editor"])
def test_authored_levels_without_content_stay_empty(game, tmp_path, kind):
    """An authored level with no placed monsters/coins must not grow any
    (the procedural cursor used to sit at y=800 and fill the level)."""
    if kind == "custom":
        assert game.start_custom_level(
            {"name": "T", "filepath": _write_minimal_level(tmp_path)})
    else:
        from level_editor import LevelEditor
        editor = LevelEditor(480, 800)
        editor.reset()
        game.start_editor_test(editor.export_level_data())

    game.enemy_manager.spawn_chance = 1.0
    game.coin_manager.spawn_chance = 1.0
    game.powerup_manager.spawn_chances = {
        k: 1.0 for k in game.powerup_manager.spawn_chances}
    for _ in range(60):
        game.update(1 / 60)

    assert game.enemy_manager.enemies == []
    assert game.coin_manager.coins == []
    assert game.powerup_manager.powerups == []


# --------------------------------------------------------------------- score

def test_camera_height_score_for_deep_start_levels():
    cam = Camera(480, 800)
    cam.reset()
    cam.jump_to(6304)  # editor/custom levels start near the grid bottom
    assert cam.get_height_climbed() == 0
    assert cam.get_score_from_height() == 0

    cam.update(6304 - 500, 1 / 60)  # climbed 500 px
    assert cam.get_height_climbed() == pytest.approx(500)
    assert cam.get_score_from_height() == 50


def test_camera_height_score_endless_origin():
    cam = Camera(480, 800)
    cam.reset()
    cam.update(700, 1 / 60)
    assert cam.get_height_climbed() == pytest.approx(100)
    cam.update(400, 1 / 60)
    assert cam.get_height_climbed() == pytest.approx(400)


def test_kill_bonuses_are_not_eaten_by_height_score(game):
    game.start_new_game("classic")
    game.camera.origin_y = 800
    game.camera.highest_y = 800 - 10000  # 10000 px climbed -> 1000 points
    game.update(1 / 60)
    assert game.score == 1000

    from enemies import Slug
    slug = Slug(100, 100)  # worth 50, first kill => x1.0 multiplier
    game._on_enemy_killed(slug)
    assert game.score == 1050

    game.camera.highest_y -= 6000  # height alone is now 1600...
    game.update(1 / 60)
    assert game.score == 1650  # ...and the kill bonus must survive


def test_moving_platform_landing_counted_once(game, isolated_save):
    before = isolated_save.statistics["total_platforms_landed"]
    MovingPlatform(100, 400).on_land(game.player)
    assert isolated_save.statistics["total_platforms_landed"] - before == 1


# ------------------------------------------------------------- pause / stomp

def test_pause_restart_custom_level_stays_custom(game, tmp_path):
    assert game.start_custom_level(
        {"name": "T", "filepath": _write_minimal_level(tmp_path)})
    game._handle_pause_action("restart")
    assert game.state == GameState.PLAYING
    assert game.level_has_finish is True
    assert game.custom_level_data is not None


def _player_at(game, x, y, vy=15, last_dy=0.0):
    player = game.player
    player.alive = True
    player.invincible = False
    player.has_shield = False
    player.shield_hits = 0
    player.shield_booster_active = False
    player.x, player.y = x, y
    player.vy = vy
    player.last_dy = last_dy
    return player


def test_stomp_multi_hp_enemy_does_not_damage_player(game):
    game.start_new_game("classic")
    # Feet just inside the UFO's stomp band, body already overlapping its
    # damage rect (happens on the first contact frame at high fall speed).
    player = _player_at(game, 200, 312, vy=15)
    ufo = create_enemy(Enemy.UFO, 200, 338)  # 3 HP
    game.enemy_manager.enemies = [ufo]

    killed = game.enemy_manager.check_stomp_collision(player)
    assert killed == []          # survived the hit...
    assert ufo.health == 2       # ...but took it
    assert player.vy < 0         # bounced off
    assert game.enemy_manager.check_damage_collision(player) is False


def test_stomp_swept_at_lag_spike_step(game):
    game.start_new_game("classic")
    # One huge frame step (45px at a hitch): the feet end up fully *below*
    # the thin stomp band, but the swept path crosses it.
    player = _player_at(game, 200, 342, vy=15, last_dy=45.0)
    game.enemy_manager.enemies = [create_enemy(Enemy.SLUG, 200, 338)]

    killed = game.enemy_manager.check_stomp_collision(player)
    assert len(killed) == 1
    assert game.enemy_manager.check_damage_collision(player) is False


# ------------------------------------------------------------ story content

def test_story_ground_enemies_sit_on_platforms():
    from story_mode import _build_level

    heights = {"slug": 20, "snake": 15}
    for chapter in (2, 3, 4, 5):
        level = _build_level(chapter)
        for enemy in level["enemies"]:
            if enemy["type"] not in heights:
                continue
            bottom = enemy["y"] + heights[enemy["type"]]
            standing = any(
                plat["y"] == bottom and plat["type"] != "moving"
                and plat["x"] - 2 <= enemy["x"] <= plat["x"] + plat["width"]
                for plat in level["platforms"])
            assert standing, f"ch{chapter} {enemy['type']} floats at {enemy}"


def test_no_ground_enemies_on_moving_platforms(isolated_save):
    """With only moving platforms around, ground types must fall back to
    flying ones instead of being stranded in mid-air."""
    from platforms import MovingPlatform

    random.seed(11)
    manager = EnemyManager(480, 800)
    platforms = [MovingPlatform(200, 400 - i * 100, screen_width=480)
                 for i in range(5)]
    for _ in range(200):
        enemy = manager._spawn_random_enemy(300, platforms)
        assert enemy.enemy_type not in (Enemy.SLUG, Enemy.SNAKE)


def test_story_moving_platforms_actually_move():
    from story_mode import _build_level

    for chapter in (1, 2, 3, 4, 5):
        level = _build_level(chapter)
        for plat in level["platforms"]:
            if plat["type"] == "moving":
                # Pixels (grid_size=1); the old 3-4 meant ~no movement.
                assert plat["range"] >= 64


# ------------------------------------------------------------------ settings

def test_localization_has_no_duplicate_keys():
    path = os.path.join(os.path.dirname(__file__), "..", "localization.py")
    with open(path, encoding="utf-8") as f:
        source = f.read()
    assert source.count('"settings_sound":') == 1
    assert source.count('"settings_resolution":') == 1


def test_controls_rebind_escape_cancels(game, isolated_save):
    ui = game.ui
    before = list(isolated_save.get_controls()["left"])
    ui._rebinding = True
    ui._rebind_action = "left"
    ui._rebind_slot = 0
    ui.handle_controls(pygame.event.Event(
        pygame.KEYDOWN, {"key": pygame.K_ESCAPE, "mod": 0, "unicode": ""}))
    assert ui._rebinding is False
    assert isolated_save.get_controls()["left"] == before


def test_shop_free_booster_does_not_equip_as_skin(isolated_save):
    from localization import get_text
    from shop import Shop, ShopTab

    shop = Shop(480, 800)
    shop.active_tab = ShopTab.BOOSTERS
    isolated_save.data["coins"] = 1000

    # A (hypothetical) free booster must go to a booster slot, not "skin".
    shop._handle_item_click("shield", {"price": 0})
    assert isolated_save.equipped.get("skin") == "default"
    assert "shield" in isolated_save.equipped.get("boosters", [])
    assert isolated_save.is_unlocked("boosters", "shield")

    # Buying does not equip, and the message must not claim it did.
    shop._handle_item_click("bomb", {"price": 100})
    assert isolated_save.is_unlocked("boosters", "bomb")
    assert "bomb" not in isolated_save.equipped.get("boosters", [])
    assert shop.message == get_text("shop_purchased")


# -------------------------------------------------------------------- editor

def test_editor_import_pixel_format_level():
    from level_editor import LevelEditor

    editor = LevelEditor(480, 800)
    editor.reset()
    pixel_level = {
        "name": "Pixel", "grid_size": 1,
        "platforms": [
            {"type": "normal", "x": 192, "y": 750, "width": 96, "is_start": True},
            {"type": "moving", "x": 100, "y": -1000, "width": 64,
             "range": 128, "speed": 2.0},
            {"type": "normal", "x": 200, "y": -3000, "width": 96,
             "is_finish": True},
        ],
        "enemies": [{"type": "slug", "x": 220, "y": -3020}],
        "coins": [{"x": 240, "y": -3100}],
        "powerups": [{"type": "shield", "x": 240, "y": 600}],
        "start": {"x": 240, "y": 750},
        "finish": {"x": 240, "y": -3000},
        "finish_y": -3000,
    }
    editor._import_level_data(pixel_level)

    assert len(editor.objects) == 6
    for obj in editor.objects:
        assert 0 <= obj.grid_x < editor.grid_width
        assert 0 <= obj.grid_y < editor.grid_height
    # Start below finish (larger grid row = lower), both inside the grid.
    assert editor.start_pos[1] > editor.finish_pos[1] >= 0

    exported = editor.export_level_data()
    assert len(exported["platforms"]) == 3
    moving = [p for p in exported["platforms"] if p["type"] == "moving"][0]
    assert moving["range"] == 4  # 128px back to 4 grid cells
    assert exported["finish_y"] == editor.finish_pos[1]
