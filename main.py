"""Точка входа для проекта cub3D."""

from __future__ import annotations

import sys
from pathlib import Path

import pygame

from cub3d.errors import CubError
from cub3d.parser import parse_scene
from cub3d.renderer import Renderer
from cub3d.scene import Scene

WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 720
TARGET_FPS = 60
MOVE_SPEED = 4.0
ROTATE_SPEED = 2.4


def _handle_events() -> bool:
    """Обрабатывает события окна. Возвращает False, если нужно выйти."""
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            return False
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return False
    return True


def _update_player(scene: Scene, dt: float) -> None:
    """Обновляет позицию и угол обзора игрока по нажатым клавишам."""
    keys = pygame.key.get_pressed()

    forward = 0.0
    if keys[pygame.K_w]:
        forward += 1.0
    if keys[pygame.K_s]:
        forward -= 1.0

    strafe = 0.0
    if keys[pygame.K_d]:
        strafe += 1.0
    if keys[pygame.K_a]:
        strafe -= 1.0

    if forward != 0.0 or strafe != 0.0:
        scene.move(forward=forward, strafe=strafe, speed=MOVE_SPEED, dt=dt)

    turn = 0.0
    if keys[pygame.K_RIGHT]:
        turn += 1.0
    if keys[pygame.K_LEFT]:
        turn -= 1.0

    if turn != 0.0:
        scene.player.rotate(turn * ROTATE_SPEED * dt)


def run_game(map_path: Path) -> int:
    """Запускает главный цикл игры для указанного .cub-файла."""
    config = parse_scene(map_path)
    scene = Scene.from_config(config)

    pygame.init()
    try:
        pygame.display.set_caption(f"cub3D — {map_path.name}")
        screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        renderer = Renderer.from_scene(screen, scene)
        clock = pygame.time.Clock()

        running = True
        while running:
            dt = clock.tick(TARGET_FPS) / 1000.0
            running = _handle_events()
            if not running:
                break

            _update_player(scene, dt)
            renderer.render(scene)
            pygame.display.flip()
    finally:
        pygame.quit()

    return 0


def main(argv: list[str] | None = None) -> int:
    """Точка входа из командной строки."""
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("Использование: python main.py <путь_к_карте.cub>", file=sys.stderr)
        return 1

    map_path = Path(args[0])
    try:
        return run_game(map_path)
    except (CubError, OSError) as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
