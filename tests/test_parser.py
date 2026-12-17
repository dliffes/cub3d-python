"""Модульные тесты парсера сцен формата .cub."""

from pathlib import Path

import pytest

from cub3d.errors import CubError, SceneFormatError
from cub3d.parser import parse_rgb, parse_scene

MAPS_DIR = Path(__file__).resolve().parent.parent / "maps"


def test_parse_simple_scene() -> None:
    """Проверяет разбор эталонной карты maps/simple.cub."""
    scene = parse_scene(MAPS_DIR / "simple.cub")

    assert len(scene.grid) == 8
    assert len(scene.grid[0]) == 10
    assert scene.spawn_x == pytest.approx(4.5)
    assert scene.spawn_y == pytest.approx(3.5)
    assert scene.spawn_dir == "N"
    assert scene.grid[3][4] == "0"
    assert scene.floor_color == (60, 60, 70)
    assert scene.ceiling_color == (150, 190, 230)
    assert set(scene.textures.keys()) == {"NO", "SO", "WE", "EA"}
    for tex_path in scene.textures.values():
        assert tex_path.is_file()


def test_parse_irregular_scene() -> None:
    """Проверяет корректный разбор непрямоугольной замкнутой карты."""
    scene = parse_scene(MAPS_DIR / "irregular.cub")

    assert scene.spawn_dir == "E"
    assert scene.spawn_x == pytest.approx(5.5)
    assert scene.spawn_y == pytest.approx(3.5)


def test_parse_reordered_elements_and_blank_lines(tmp_path: Path) -> None:
    """Проверяет произвольный порядок элементов и пустые строки между ними."""
    tex = tmp_path / "wall.png"
    tex.write_bytes(b"fake-png")

    cub_file = tmp_path / "custom.cub"
    cub_file.write_text(
        "\n"
        "C   10 , 20 , 30 \n\n"
        f"EA {tex.name}\n"
        f"NO {tex.name}\n\n"
        "F 0, 128, 255\n"
        f"SO {tex.name}\n"
        f"WE {tex.name}\n\n"
        "11111\n"
        "10S01\n"
        "11111\n\n",
        encoding="utf-8",
    )

    scene = parse_scene(cub_file)
    assert scene.floor_color == (0, 128, 255)
    assert scene.ceiling_color == (10, 20, 30)
    assert scene.spawn_dir == "S"
    assert scene.spawn_x == pytest.approx(2.5)
    assert scene.spawn_y == pytest.approx(1.5)


@pytest.mark.parametrize(
    ("bad_map", "expected_fragment"),
    [
        ("open_edge.cub", "строке 10, колонке 7"),
        ("open_space.cub", "строке 10, колонке 3"),
    ],
)
def test_bad_maps_raise_scene_format_error(bad_map: str, expected_fragment: str) -> None:
    """Проверяет ошибку формата с координатами для карт из maps/bad/."""
    with pytest.raises(SceneFormatError) as exc_info:
        parse_scene(MAPS_DIR / "bad" / bad_map)

    assert isinstance(exc_info.value, CubError)
    assert expected_fragment in str(exc_info.value)


def test_diagonal_leak_raises_scene_format_error(tmp_path: Path) -> None:
    """Проверяет, что утечка по диагонали к пустоте считается незамкнутой картой."""
    tex = tmp_path / "wall.png"
    tex.write_bytes(b"fake-png")

    cub_file = tmp_path / "diag.cub"
    cub_file.write_text(
        f"NO {tex.name}\nSO {tex.name}\nWE {tex.name}\nEA {tex.name}\n"
        "F 1,2,3\nC 4,5,6\n"
        "1111\n"
        "1001\n"
        "1N01 \n"
        "111 \n",
        encoding="utf-8",
    )

    with pytest.raises(SceneFormatError, match="граничит с пустотой"):
        parse_scene(cub_file)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("0,0,0", (0, 0, 0)),
        ("255, 128, 64", (255, 128, 64)),
        ("  10 ,  20 ,  30  ", (10, 20, 30)),
    ],
)
def test_parse_rgb_valid(raw: str, expected: tuple[int, int, int]) -> None:
    """Проверяет корректный разбор RGB-цветов."""
    assert parse_rgb(raw, line_no=1, col_no=3) == expected


@pytest.mark.parametrize(
    "raw",
    [
        "10,20",
        "10,20,30,40",
        "10,,30",
        "-1,20,30",
        "10,256,30",
        "10,abc,30",
    ],
)
def test_parse_rgb_invalid(raw: str) -> None:
    """Проверяет отклонение некорректных RGB-цветов."""
    with pytest.raises(SceneFormatError):
        parse_rgb(raw, line_no=2, col_no=3)


def test_missing_file_raises_oserror(tmp_path: Path) -> None:
    """Проверяет, что отсутствие .cub-файла пробрасывает OSError."""
    with pytest.raises(OSError):
        parse_scene(tmp_path / "missing.cub")
