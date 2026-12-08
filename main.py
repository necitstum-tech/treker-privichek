"""Трекер привычек — точка входа приложения."""

from __future__ import annotations

from pathlib import Path

import storage
import ui
from habits import Habit, add_habit, get_habit, remove_habit

MENU = [
    ("1", "Показать привычки"),
    ("2", "Добавить привычку"),
    ("3", "Отметить выполнение сегодня"),
    ("4", "Снять отметку за сегодня"),
    ("5", "Удалить привычку"),
    ("0", "Выход"),
]

YES = {"y", "yes", "д", "да"}


def save(habits: list[Habit], path: Path) -> None:
    try:
        storage.save_habits(habits, path)
    except storage.StorageError as exc:
        ui.error(str(exc))


def action_add(habits: list[Habit], path: Path) -> None:
    name = ui.ask("Название новой привычки: ")
    if not name:
        ui.info("Добавление отменено.")
        return
    try:
        habit = add_habit(habits, name)
    except ValueError as exc:
        ui.error(str(exc))
        return
    save(habits, path)
    ui.success(f"Привычка «{habit.name}» добавлена. Удачного старта!")


def action_mark(habits: list[Habit], path: Path) -> None:
    if not habits:
        ui.info("Сначала добавьте хотя бы одну привычку.")
        return
    number = ui.ask_number("Номер привычки (Enter — отмена): ", 1, len(habits))
    if number is None:
        return

    habit = get_habit(habits, number)
    if not habit.mark_done():
        ui.info(f"«{habit.name}» уже отмечена сегодня.")
        return

    save(habits, path)
    streak = habit.current_streak()
    ui.success(f"«{habit.name}» выполнена. Текущая серия: {streak} дн.")


def action_unmark(habits: list[Habit], path: Path) -> None:
    if not habits:
        ui.info("Сначала добавьте хотя бы одну привычку.")
        return
    number = ui.ask_number("Номер привычки (Enter — отмена): ", 1, len(habits))
    if number is None:
        return

    habit = get_habit(habits, number)
    if not habit.unmark_done():
        ui.info(f"У «{habit.name}» нет отметки за сегодня.")
        return

    save(habits, path)
    ui.success(f"Отметка «{habit.name}» за сегодня снята.")


def action_remove(habits: list[Habit], path: Path) -> None:
    if not habits:
        ui.info("Список и так пуст.")
        return
    number = ui.ask_number("Номер привычки (Enter — отмена): ", 1, len(habits))
    if number is None:
        return

    habit = get_habit(habits, number)
    answer = ui.ask(f"Удалить «{habit.name}»? (y/N): ").casefold()
    if answer not in YES:
        ui.info("Удаление отменено.")
        return

    remove_habit(habits, number)
    save(habits, path)
    ui.success(f"Привычка «{habit.name}» удалена.")


def main() -> int:
    path = storage.default_path()
    try:
        habits = storage.load_habits(path)
    except storage.StorageError as exc:
        ui.error(str(exc))
        ui.info("Файл будет создан заново при первом сохранении.")
        habits = []

    while True:
        ui.clear_screen()
        ui.print_header(
            "ТРЕКЕР ПРИВЫЧЕК",
            "Отмечайте выполнение каждый день и собирайте серию",
        )
        ui.print_habits(habits)
        ui.print_menu(MENU)

        try:
            choice = ui.ask("\nВаш выбор: ")
        except (EOFError, KeyboardInterrupt):
            print()
            choice = "0"

        if choice in ("0", "q", "й", "выход"):
            print("До встречи! Возвращайтесь завтра за новой отметкой.")
            return 0
        if choice == "1":
            ui.pause()
        elif choice == "2":
            action_add(habits, path)
            ui.pause()
        elif choice == "3":
            action_mark(habits, path)
            ui.pause()
        elif choice == "4":
            action_unmark(habits, path)
            ui.pause()
        elif choice == "5":
            action_remove(habits, path)
            ui.pause()
        else:
            ui.error("Нет такого пункта меню.")
            ui.pause()


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (KeyboardInterrupt, EOFError):
        print("\nВыход.")
