"""Разбор и проверка файлов сцены формата .cub."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from cub3d.errors import SceneFormatError

RGB = tuple[int, int, int]
TEXTURE_KEYS = ("NO", "SO", "WE", "EA")
COLOR_KEYS = ("F", "C")
PLAYER_DIRS = ("N", "S", "E", "W")
MAP_CHARS = frozenset({"1", "0", "N", "S", "E", "W", " "})
WALKABLE_CHARS = frozenset({"0", "N", "S", "E", "W"})
NEIGHBOR_DELTAS = (
    (-1, -1),
    (0, -1),
    (1, -1),
    (-1, 0),
    (1, 0),
    (-1, 1),
    (0, 1),
    (1, 1),
)


@dataclass(frozen=True)
class SceneConfig:
    """Разобранная и проверенная конфигурация сцены."""

    textures: dict[str, Path]
    floor_color: RGB
    ceiling_color: RGB
    grid: list[list[str]]
    spawn_x: float
    spawn_y: float
    spawn_dir: str


def resolve_texture_path(raw_path: str, scene_dir: Path, line_no: int, col_no: int) -> Path:
    """Ищет файл текстуры от текущего каталога или каталога сцены и проверяет наличие."""
    cleaned = raw_path.strip()
    if not cleaned:
        raise SceneFormatError(f"строка {line_no}, колонка {col_no}: пустой путь к текстуре")

    candidate_cwd = Path(cleaned)
    if candidate_cwd.is_file():
        return candidate_cwd.resolve()

    candidate_scene = scene_dir / cleaned
    if candidate_scene.is_file():
        return candidate_scene.resolve()

    raise SceneFormatError(
        f"строка {line_no}, колонка {col_no}: текстура не найдена: {cleaned}"
    )


def parse_rgb(raw_value: str, line_no: int, col_no: int) -> RGB:
    """Разбирает строку вида 'R,G,B' в кортеж трёх целых чисел 0..255."""
    parts = raw_value.split(",")
    if len(parts) != 3:
        raise SceneFormatError(
            f"строка {line_no}, колонка {col_no}: цвет должен содержать три числа через запятую"
        )

    channels: list[int] = []
    for idx, part in enumerate(parts):
        token = part.strip()
        if not token:
            raise SceneFormatError(
                f"строка {line_no}, колонка {col_no}: пустое значение канала цвета #{idx + 1}"
            )
        try:
            value = int(token)
        except ValueError as exc:
            raise SceneFormatError(
                f"строка {line_no}, колонка {col_no}: некорректное число цвета '{token}'"
            ) from exc
        if not (0 <= value <= 255):
            raise SceneFormatError(
                f"строка {line_no}, колонка {col_no}: значение цвета вне диапазона 0..255: {value}"
            )
        channels.append(value)

    return (channels[0], channels[1], channels[2])


def _validate_closed_map(grid: list[list[str]], map_start_line: int) -> None:
    """Проверяет, что ни одна проходимая клетка не граничит с пустотой или краем карты."""
    height = len(grid)
    if height == 0:
        raise SceneFormatError(f"строка {map_start_line}, колонка 1: карта пуста")

    width = len(grid[0])
    for y, row in enumerate(grid):
        for x, cell in enumerate(row):
            if cell not in WALKABLE_CHARS:
                continue
            file_line = map_start_line + y
            file_col = x + 1
            if y == 0 or y == height - 1 or x == 0 or x == width - 1:
                raise SceneFormatError(
                    f"карта не замкнута: клетка в строке {file_line}, "
                    f"колонке {file_col} лежит на краю карты"
                )
            for dx, dy in NEIGHBOR_DELTAS:
                nx, ny = x + dx, y + dy
                if ny < 0 or ny >= height or nx < 0 or nx >= len(grid[ny]):
                    raise SceneFormatError(
                        f"карта не замкнута: клетка в строке {file_line}, "
                        f"колонке {file_col} граничит с пустотой"
                    )
                if grid[ny][nx] == " ":
                    raise SceneFormatError(
                        f"карта не замкнута: клетка в строке {file_line}, "
                        f"колонке {file_col} граничит с пустотой"
                    )


def parse_scene(scene_path: str | Path) -> SceneConfig:
    """Читает и проверяет файл сцены .cub. При отсутствии файла возбуждает OSError."""
    path = Path(scene_path)
    content = path.read_text(encoding="utf-8")
    raw_lines = content.splitlines()
    scene_dir = path.parent.resolve()

    textures: dict[str, Path] = {}
    colors: dict[str, RGB] = {}
    raw_map_lines: list[tuple[int, str]] = []
    map_start_line: int | None = None
    in_map = False
    ended_map_trailing_blank = False

    for line_idx, raw_line in enumerate(raw_lines, start=1):
        line = raw_line.rstrip("\r\n")
        stripped = line.strip()

        if not in_map:
            if not stripped:
                continue

            parts = line.lstrip().split(maxsplit=1)
            ident = parts[0]

            if ident in TEXTURE_KEYS or ident in COLOR_KEYS:
                if (
                    len(textures) + len(colors) == 6
                    and ident not in textures
                    and ident not in colors
                ):
                    raise SceneFormatError(
                        f"строка {line_idx}, "
                        f"колонка 1: лишний элемент '{ident}'"
                    )
                if ident in textures or ident in colors:
                    raise SceneFormatError(
                        f"строка {line_idx}, колонка 1: дублирующийся элемент '{ident}'"
                    )
                if len(parts) < 2 or not parts[1].strip():
                    raise SceneFormatError(
                        f"строка {line_idx}, "
                        f"колонка {len(ident) + 1}: отсутствует значение для '{ident}'"
                    )
                value_col = line.find(parts[1].lstrip()) + 1
                if ident in TEXTURE_KEYS:
                    textures[ident] = resolve_texture_path(parts[1], scene_dir, line_idx, value_col)
                else:
                    colors[ident] = parse_rgb(parts[1], line_idx, value_col)
                continue

            if len(textures) < 4 or len(colors) < 2:
                raise SceneFormatError(
                    f"строка {line_idx},"
                    f" колонка 1: неизвестный или преждевременный элемент '{ident}'"
                )

            for col_idx, ch in enumerate(line, start=1):
                if ch not in MAP_CHARS:
                    raise SceneFormatError(
                        f"строка {line_idx}, колонка {col_idx}: недопустимый символ '{ch}' в карте"
                    )
            in_map = True
            map_start_line = line_idx
            raw_map_lines.append((line_idx, line))
        else:
            if not stripped:
                ended_map_trailing_blank = True
                continue
            if ended_map_trailing_blank:
                raise SceneFormatError(
                    f"строка {line_idx}, колонка 1: пустая строка внутри карты"
                )
            for col_idx, ch in enumerate(line, start=1):
                if ch not in MAP_CHARS:
                    raise SceneFormatError(
                        f"строка {line_idx}, колонка {col_idx}: недопустимый символ '{ch}' в карте"
                    )
            raw_map_lines.append((line_idx, line))

    if len(textures) < 4 or len(colors) < 2:
        missing = [k for k in (*TEXTURE_KEYS, *COLOR_KEYS) if k not in textures and k not in colors]
        raise SceneFormatError(
            f"строка {max(1, len(raw_lines))},"
             f" колонка 1: отсутствуют обязательные элементы: {', '.join(missing)}"
        )

    if not raw_map_lines or map_start_line is None:
        raise SceneFormatError(
            f"строка {max(1, len(raw_lines))}, колонка 1: в файле сцены отсутствует карта"
        )

    max_width = max(len(line) for _, line in raw_map_lines)
    grid: list[list[str]] = []
    players: list[tuple[int, int, str]] = []

    for y, (_, line) in enumerate(raw_map_lines):
        padded = line.ljust(max_width, " ")
        row: list[str] = []
        for x, ch in enumerate(padded):
            if ch in PLAYER_DIRS:
                players.append((x, y, ch))
                row.append("0")
            else:
                row.append(ch)
        grid.append(row)

    if len(players) == 0:
        raise SceneFormatError(
            f"строка {map_start_line}, "
            f" колонка 1: не задана стартовая позиция игрока (N, S, E или W)"
        )
    if len(players) > 1:
        px, py, _ = players[1]
        raise SceneFormatError(
            f"строка {map_start_line + py}, колонка {px + 1}: игрок задан более одного раза"
        )

    _validate_closed_map(grid, map_start_line)

    spawn_x_cell, spawn_y_cell, spawn_dir = players[0]
    return SceneConfig(
        textures=textures,
        floor_color=colors["F"],
        ceiling_color=colors["C"],
        grid=grid,
        spawn_x=spawn_x_cell + 0.5,
        spawn_y=spawn_y_cell + 0.5,
        spawn_dir=spawn_dir,
    )