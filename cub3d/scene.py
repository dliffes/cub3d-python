"""Модель карты и игрока для cub3D."""

from __future__ import annotations

import math
from dataclasses import dataclass

from cub3d.parser import SceneConfig

FOV_DEGREES = 66.0
PLANE_LENGTH = math.tan(math.radians(FOV_DEGREES / 2.0))
COLLISION_MARGIN = 0.2


@dataclass
class Player:
    """Состояние и ориентация игрока на карте."""

    x: float
    y: float
    dir_x: float
    dir_y: float
    plane_x: float
    plane_y: float

    @classmethod
    def from_spawn(cls, x: float, y: float, facing: str) -> Player:
        """Создаёт игрока по координатам спавна и направлению N/S/E/W."""
        vectors: dict[str, tuple[float, float, float, float]] = {
            "N": (0.0, -1.0, PLANE_LENGTH, 0.0),
            "S": (0.0, 1.0, -PLANE_LENGTH, 0.0),
            "E": (1.0, 0.0, 0.0, PLANE_LENGTH),
            "W": (-1.0, 0.0, 0.0, -PLANE_LENGTH),
        }
        dx, dy, px, py = vectors[facing]
        return cls(x=x, y=y, dir_x=dx, dir_y=dy, plane_x=px, plane_y=py)

    def rotate(self, angle_rad: float) -> None:
        """Поворачивает векторы направления взгляда и плоскости камеры на угол angle_rad."""
        cos_a = math.cos(angle_rad)
        sin_a = math.sin(angle_rad)

        new_dir_x = self.dir_x * cos_a - self.dir_y * sin_a
        new_dir_y = self.dir_x * sin_a + self.dir_y * cos_a
        self.dir_x = new_dir_x
        self.dir_y = new_dir_y

        new_plane_x = self.plane_x * cos_a - self.plane_y * sin_a
        new_plane_y = self.plane_x * sin_a + self.plane_y * cos_a
        self.plane_x = new_plane_x
        self.plane_y = new_plane_y


@dataclass
class GameMap:
    """Сетка клеток сцены."""

    grid: list[list[str]]

    @property
    def height(self) -> int:
        """Высота карты в клетках."""
        return len(self.grid)

    @property
    def width(self) -> int:
        """Ширина карты в клетках."""
        return len(self.grid[0]) if self.grid else 0

    def is_blocking(self, map_x: int, map_y: int) -> bool:
        """Возвращает True, если клетка непроходима или выходит за пределы карты."""
        if map_y < 0 or map_y >= self.height or map_x < 0 or map_x >= self.width:
            return True
        return self.grid[map_y][map_x] != "0"

    def is_walkable(self, map_x: int, map_y: int) -> bool:
        """Возвращает True, если клетка проходима."""
        return not self.is_blocking(map_x, map_y)


@dataclass
class Scene:
    """Модель сцены: конфигурация, карта и игрок."""

    config: SceneConfig
    game_map: GameMap
    player: Player

    @classmethod
    def from_config(cls, config: SceneConfig) -> Scene:
        """Строит модель сцены из проверенной конфигурации."""
        game_map = GameMap(grid=[row[:] for row in config.grid])
        player = Player.from_spawn(config.spawn_x, config.spawn_y, config.spawn_dir)
        return cls(config=config, game_map=game_map, player=player)

    def move(self, forward: float, strafe: float, speed: float, dt: float) -> None:
        """Перемещает игрока с раздельной проверкой осей X и Y и отступом от стен."""
        if dt <= 0.0:
            return
        step = speed * dt
        right_x = -self.player.dir_y
        right_y = self.player.dir_x

        dx = (self.player.dir_x * forward + right_x * strafe) * step
        dy = (self.player.dir_y * forward + right_y * strafe) * step

        if dx != 0.0:
            margin_x = COLLISION_MARGIN if dx > 0.0 else -COLLISION_MARGIN
            target_x = self.player.x + dx
            check_x = int(target_x + margin_x)
            check_y = int(self.player.y)
            if self.game_map.is_walkable(check_x, check_y):
                self.player.x = target_x

        if dy != 0.0:
            margin_y = COLLISION_MARGIN if dy > 0.0 else -COLLISION_MARGIN
            target_y = self.player.y + dy
            check_x = int(self.player.x)
            check_y = int(target_y + margin_y)
            if self.game_map.is_walkable(check_x, check_y):
                self.player.y = target_y
