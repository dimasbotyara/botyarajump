"""Screen wrapping: the player leaves one wall completely, then appears."""

import pygame

import settings
from player import Player


def _player(screen_width=480):
    p = Player(100, 300, screen_width)
    p.screen_width = screen_width
    return p


def test_still_on_screen_is_not_wrapped():
    p = _player()
    p.x = -p.width + 1  # one pixel still visible at the left edge
    p.vx = 0
    p.update(1 / 60)
    assert p.x < 0


def test_fully_off_the_left_edge_wraps_to_the_right():
    p = _player()
    p.x = -p.width - 1
    p.vx = 0
    p.update(1 / 60)
    assert p.x >= p.screen_width - p.width - 1


def test_fully_off_the_right_edge_wraps_to_the_left():
    p = _player()
    p.x = p.screen_width + 1
    p.vx = 0
    p.update(1 / 60)
    assert p.x <= 0


def test_player_is_not_drawn_twice_at_the_edges():
    """A player half inside the left wall must not be mirrored on the right."""
    from renderer import sprite_renderer

    surface = pygame.Surface((480, 800))
    surface.fill((0, 0, 0))

    p = _player()
    p.x = -p.width // 2       # half of the body is inside the left wall
    p.y = 400
    p.invincible = False
    p.draw(surface, _Camera(), sprite_renderer)

    # Nothing should appear on the right half of the screen
    right_half = surface.subsurface((300, 350, 180, 100))
    colours = {right_half.get_at((x, y))[:3]
               for x in range(0, 180, 5) for y in range(0, 100, 5)}
    assert colours == {(0, 0, 0)}


class _Camera:
    """Minimal camera stub (world == screen)."""

    def world_to_screen(self, x, y):
        return x, y
