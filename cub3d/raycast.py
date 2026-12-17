"""Алгоритм рейкастинга DDA для cub3D."""

from __future__ import annotations

import math
from dataclasses import dataclass

from cub3d.errors import CubError
from cub3d.scene import GameMap, Player


@dataclass(frozen=True)
class RayHit:
    """Результат трассировки одного луча до стены."""

    perp_dist: float
    side: int
    facing: str
    wall_x: float
    map_x: int
    map_y: int


def compute_camera_x(col: int, screen_width: int) -> float:
    """Переводит индекс столбца экрана [0..screen_width) в координату [-1..+1]."""
    if screen_width <= 1:
        return 0.0
    return 2.0 * col / screen_width - 1.0


def _resolve_facing(side: int, ray_x: float, ray_y: float) -> str:
    """Определяет сторону света ('NO', 'SO', 'WE', 'EA') по стороне границы и знаку луча."""
    if side == 0:
        return "EA" if ray_x > 0.0 else "WE"
    return "SO" if ray_y > 0.0 else "NO"


def cast_ray(player: Player, game_map: GameMap, camera_x: float) -> RayHit:
    """Пускает луч через сетку карты алгоритмом DDA и возвращает данные о попадании."""
    ray_x = player.dir_x + player.plane_x * camera_x
    ray_y = player.dir_y + player.plane_y * camera_x

    map_x = int(math.floor(player.x))
    map_y = int(math.floor(player.y))

    delta_x = math.inf if ray_x == 0.0 else abs(1.0 / ray_x)
    delta_y = math.inf if ray_y == 0.0 else abs(1.0 / ray_y)

    if ray_x < 0.0:
        step_x = -1
        side_dist_x = (player.x - map_x) * delta_x
    else:
        step_x = 1
        side_dist_x = (map_x + 1.0 - player.x) * delta_x

    if ray_y < 0.0:
        step_y = -1
        side_dist_y = (player.y - map_y) * delta_y
    else:
        step_y = 1
        side_dist_y = (map_y + 1.0 - player.y) * delta_y

    side = 0
    max_steps = max(1, 2 * (game_map.width + game_map.height))
    steps = 0

    while True:
        if steps >= max_steps:
            raise CubError("превышено число шагов DDA: карта не замкнута или луч вышел за пределы")
        steps += 1

        if side_dist_x < side_dist_y:
            side_dist_x += delta_x
            map_x += step_x
            side = 0
        else:
            side_dist_y += delta_y
            map_y += step_y
            side = 1

        if game_map.is_blocking(map_x, map_y):
            break

    if side == 0:
        perp_dist = side_dist_x - delta_x
        hit_coord = player.y + perp_dist * ray_y
    else:
        perp_dist = side_dist_y - delta_y
        hit_coord = player.x + perp_dist * ray_x

    perp_dist = max(perp_dist, 1e-6)
    wall_x = hit_coord - math.floor(hit_coord)
    facing = _resolve_facing(side, ray_x, ray_y)

    return RayHit(
        perp_dist=perp_dist,
        side=side,
        facing=facing,
        wall_x=wall_x,
        map_x=map_x,
        map_y=map_y,
    )
