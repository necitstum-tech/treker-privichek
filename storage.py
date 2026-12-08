"""Сохранение и загрузка привычек в JSON."""

from __future__ import annotations

import json
import os
from pathlib import Path

from habits import Habit

FILE_VERSION = 1


class StorageError(Exception):
    """Ошибка чтения или записи файла данных."""


def default_path() -> Path:
    """Путь к habits.json рядом с проектом.

    Переменная окружения HABITS_FILE позволяет подменить файл,
    например для тестов или нескольких профилей.
    """
    override = os.environ.get("HABITS_FILE")
    if override:
        return Path(override).expanduser()
    return Path(__file__).resolve().with_name("habits.json")


def load_habits(path: Path | None = None) -> list[Habit]:
    path = path or default_path()
    if not path.exists():
        return []

    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise StorageError(f"Не удалось прочитать {path.name}: {exc}") from exc

    if isinstance(raw, dict):
        items = raw.get("habits", [])
    else:
        items = raw
    if not isinstance(items, list):
        raise StorageError(f"Файл {path.name} имеет неверный формат.")

    habits: list[Habit] = []
    for item in items:
        try:
            habits.append(Habit.from_dict(item))
        except (KeyError, TypeError, ValueError):
            # Повреждённую запись пропускаем, остальные данные сохраняем.
            continue
    return habits


def save_habits(habits: list[Habit], path: Path | None = None) -> None:
    """Атомарно записывает привычки в JSON."""
    path = path or default_path()
    payload = {
        "version": FILE_VERSION,
        "habits": [habit.to_dict() for habit in habits],
    }
    text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    temp_path = path.with_name(path.name + ".tmp")

    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temp_path.write_text(text, encoding="utf-8")
        temp_path.replace(path)
    except OSError as exc:
        raise StorageError(f"Не удалось сохранить {path.name}: {exc}") from exc
