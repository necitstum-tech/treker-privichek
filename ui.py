"""Терминальный интерфейс трекера привычек."""

from __future__ import annotations

import os
import sys
from datetime import date

from habits import Habit

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
GREEN = "\033[32m"
RED = "\033[31m"
YELLOW = "\033[33m"
CYAN = "\033[36m"

NAME_WIDTH = 24


def _enable_ansi() -> None:
    # Включает escape-последовательности в классическом cmd.exe.
    if os.name == "nt":
        os.system("")


_enable_ansi()


def clear_screen() -> None:
    if not sys.stdout.isatty():
        return
    os.system("cls" if os.name == "nt" else "clear")


def _fit(text: str, width: int) -> str:
    if len(text) <= width:
        return text
    return text[: width - 1] + "…"


def print_header(title: str, subtitle: str = "") -> None:
    line = "=" * 61
    print(f"{CYAN}{line}{RESET}")
    print(f"{BOLD}{title}{RESET}")
    if subtitle:
        print(f"{DIM}{subtitle}{RESET}")
    print(f"{CYAN}{line}{RESET}")


def print_habits(habits: list[Habit], today: date | None = None) -> None:
    today = today or date.today()

    if not habits:
        print(f"{DIM}Пока нет ни одной привычки. Добавьте первую — пункт 2.{RESET}")
        return

    header = (
        f"{'№':>3}  {'Привычка':<{NAME_WIDTH}}  {'Сегодня':<7}  "
        f"{'Серия':>6}  {'Рекорд':>6}  {'Всего':>5}"
    )
    print(f"{BOLD}{header}{RESET}")
    print(DIM + "-" * 61 + RESET)

    done_today = 0
    for number, habit in enumerate(habits, start=1):
        done = habit.is_done(today)
        done_today += int(done)

        name = _fit(habit.name, NAME_WIDTH)
        mark = "[x]" if done else "[ ]"
        mark_cell = (GREEN if done else DIM) + mark.ljust(7) + RESET

        print(
            f"{number:>3}  {name:<{NAME_WIDTH}}  {mark_cell}"
            f"{habit.current_streak(today):>6}  "
            f"{habit.best_streak():>6}  {habit.total_done():>5}"
        )

    best = max(habit.best_streak() for habit in habits)
    print(DIM + "-" * 61 + RESET)
    print(
        f"Всего привычек: {BOLD}{len(habits)}{RESET} · "
        f"Выполнено сегодня: {BOLD}{done_today}/{len(habits)}{RESET} · "
        f"Лучшая серия: {BOLD}{best}{RESET} дн."
    )


def print_menu(items: list[tuple[str, str]]) -> None:
    print()
    for key, label in items:
        print(f"  {CYAN}{key}{RESET}. {label}")


def ask(prompt: str) -> str:
    return input(f"{BOLD}{prompt}{RESET}").strip()


def ask_number(prompt: str, low: int, high: int) -> int | None:
    """Спрашивает номер в диапазоне. None — пустой ввод или ошибка."""
    raw = ask(prompt)
    if not raw:
        return None
    if not raw.isdigit():
        error("Нужно ввести число.")
        return None
    value = int(raw)
    if not low <= value <= high:
        error(f"Номер должен быть от {low} до {high}.")
        return None
    return value


def info(message: str) -> None:
    print(f"{CYAN}{message}{RESET}")


def success(message: str) -> None:
    print(f"{GREEN}{message}{RESET}")


def error(message: str) -> None:
    print(f"{RED}{message}{RESET}")


def warning(message: str) -> None:
    print(f"{YELLOW}{message}{RESET}")


def pause() -> None:
    try:
        input(f"{DIM}Нажмите Enter, чтобы продолжить…{RESET}")
    except EOFError:
        pass
