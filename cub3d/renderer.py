"""Отрисовка сцены raycasting на pygame для cub3D."""

from __future__ import annotations

from pathlib import Path

import pygame

from cub3d.errors import CubError
from cub3d.raycast import RayHit, cast_ray, compute_camera_x
from cub3d.scene import Scene


class Renderer:
    """Рендерер потолка, пола и текстурированных стен."""

    def __init__(
        self,
        screen: pygame.Surface,
        textures: dict[str, pygame.Surface],
        shade_horizontal_walls: bool = True,
    ) -> None:
        """Инициализирует рендерер с окном и загруженными текстурами стен."""
        self._screen = screen
        self._textures = textures
        self._shade_horizontal_walls = shade_horizontal_walls

    @classmethod
    def from_scene(
        cls,
        screen: pygame.Surface,
        scene: Scene,
        shade_horizontal_walls: bool = True,
    ) -> Renderer:
        """Загружает текстуры из конфигурации сцены и создаёт Renderer."""
        loaded: dict[str, pygame.Surface] = {}
        for key in ("NO", "SO", "WE", "EA"):
            tex_path = scene.config.textures.get(key)
            if tex_path is None:
                raise CubError(f"отсутствует текстура для стороны '{key}'")
            loaded[key] = _load_texture(tex_path, key)
        return cls(
            screen=screen,
            textures=loaded,
            shade_horizontal_walls=shade_horizontal_walls,
        )

    def render(self, scene: Scene) -> None:
        """Отрисовывает полный кадр текущей сцены."""
        width, height = self._screen.get_size()
        if width <= 0 or height <= 0:
            return

        half_height = height // 2
        self._screen.fill(
            scene.config.ceiling_color,
            rect=pygame.Rect(0, 0, width, half_height),
        )
        self._screen.fill(
            scene.config.floor_color,
            rect=pygame.Rect(0, half_height, width, height - half_height),
        )

        for col in range(width):
            camera_x = compute_camera_x(col, width)
            hit = cast_ray(scene.player, scene.game_map, camera_x)
            self._draw_wall_column(col, height, hit)

    def _draw_wall_column(self, col: int, screen_height: int, hit: RayHit) -> None:
        """Отрисовывает одну вертикальную текстурированную полосу стены."""
        texture = self._textures.get(hit.facing)
        if texture is None:
            raise CubError(f"не загружена текстура для направления '{hit.facing}'")

        tex_w, tex_h = texture.get_size()
        if tex_w <= 0 or tex_h <= 0:
            raise CubError(f"некорректный размер текстуры для '{hit.facing}'")

        line_height = int(screen_height / max(hit.perp_dist, 1e-6))
        line_height = max(1, line_height)

        draw_start = -line_height // 2 + screen_height // 2
        draw_end = line_height // 2 + screen_height // 2

        clamped_start = max(0, draw_start)
        clamped_end = min(screen_height - 1, draw_end)
        if clamped_end < clamped_start:
            return

        tex_x = int(hit.wall_x * tex_w)
        tex_x = max(0, min(tex_w - 1, tex_x))

        # Корректируем ориентацию горизонтальной развёртки на противоположных гранях
        ray_x = hit.wall_x
        if hit.facing in ("WE", "SO"):
            tex_x = tex_w - 1 - tex_x
            _ = ray_x

        src_top = ((clamped_start - draw_start) / line_height) * tex_h
        src_bottom = ((clamped_end - draw_start + 1) / line_height) * tex_h
        src_y = max(0, min(tex_h - 1, int(src_top)))
        src_h = max(1, min(tex_h - src_y, int(src_bottom - src_top)))

        column_slice = texture.subsurface(pygame.Rect(tex_x, src_y, 1, src_h))
        dest_h = clamped_end - clamped_start + 1
        scaled_slice = pygame.transform.scale(column_slice, (1, dest_h))

        if self._shade_horizontal_walls and hit.side == 1:
            shaded = scaled_slice.copy()
            shaded.fill((180, 180, 180), special_flags=pygame.BLEND_RGB_MULT)
            self._screen.blit(shaded, (col, clamped_start))
        else:
            self._screen.blit(scaled_slice, (col, clamped_start))


def _load_texture(path: Path, facing: str) -> pygame.Surface:
    """Загружает поверхность текстуры и проверяет её валидность."""
    try:
        surface = pygame.image.load(str(path)).convert()
    except (pygame.error, OSError) as exc:
        raise CubError(f"не удалось загрузить текстуру '{facing}' из '{path}': {exc}") from exc

    if surface.get_width() <= 0 or surface.get_height() <= 0:
        raise CubError(f"пустая текстура '{facing}' по пути '{path}'")
    return surface
