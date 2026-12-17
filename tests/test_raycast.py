from __future__ import annotations

import pytest

from cub3d.raycast import RayHit, cast_ray, compute_camera_x
from cub3d.scene import GameMap, Player


def test_compute_camera_x_bounds() -> None:
    assert compute_camera_x(0, 960) == pytest.approx(-1.0)
    assert compute_camera_x(960, 960) == pytest.approx(1.0)
    assert compute_camera_x(0, 1) == 0.0


def test_cast_ray_hits_north_wall_and_valid_wall_x() -> None:
    grid = (
        "11111",
        "10001",
        "10N01",
        "10001",
        "11111",
    )
    game_map = GameMap(grid)
    player = Player.from_spawn(2.5, 2.5, "N")

    hit: RayHit = cast_ray(player, game_map, 0.0)

    assert hit.perp_dist == pytest.approx(1.5)
    assert hit.facing == "NO"
    assert 0.0 <= hit.wall_x < 1.0
