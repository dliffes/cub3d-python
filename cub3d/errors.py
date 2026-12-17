"""Исключения проекта cub3D."""


class CubError(Exception):
    """Базовое исключение приложения cub3D."""


class SceneFormatError(CubError):
    """Ошибка формата или содержимого файла сцены .cub."""
