"""Модель привычки и операции над списком привычек."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta


def _parse_day(value: str) -> date:
    return date.fromisoformat(value)


@dataclass
class Habit:
    """Одна привычка и даты её выполнения."""

    name: str
    created_at: date = field(default_factory=date.today)
    done_dates: set[date] = field(default_factory=set)

    def is_done(self, day: date | None = None) -> bool:
        return (day or date.today()) in self.done_dates

    def mark_done(self, day: date | None = None) -> bool:
        """Отмечает день выполненным. True — если отметка появилась впервые."""
        day = day or date.today()
        if day in self.done_dates:
            return False
        self.done_dates.add(day)
        return True

    def unmark_done(self, day: date | None = None) -> bool:
        """Снимает отметку. True — если отметка действительно была."""
        day = day or date.today()
        if day not in self.done_dates:
            return False
        self.done_dates.discard(day)
        return True

    def current_streak(self, today: date | None = None) -> int:
        """Длина ещё не прерванной серии.

        Если сегодня ещё не отмечено, серия считается по вчерашний день,
        чтобы она не обнулялась до конца текущего дня.
        """
        cursor = today or date.today()
        if cursor not in self.done_dates:
            cursor -= timedelta(days=1)
        length = 0
        while cursor in self.done_dates:
            length += 1
            cursor -= timedelta(days=1)
        return length

    def best_streak(self) -> int:
        """Самая длинная серия за всё время."""
        if not self.done_dates:
            return 0
        ordered = sorted(self.done_dates)
        best = run = 1
        for previous, current in zip(ordered, ordered[1:]):
            run = run + 1 if (current - previous).days == 1 else 1
            best = max(best, run)
        return best

    def total_done(self) -> int:
        return len(self.done_dates)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "created_at": self.created_at.isoformat(),
            "done_dates": [day.isoformat() for day in sorted(self.done_dates)],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Habit":
        if not isinstance(data, dict):
            raise ValueError("Запись привычки должна быть объектом.")

        name = str(data["name"]).strip()
        if not name:
            raise ValueError("Пустое название привычки.")

        created_raw = data.get("created_at")
        created_at = _parse_day(created_raw) if created_raw else date.today()

        raw_dates = data.get("done_dates", [])
        if not isinstance(raw_dates, list):
            raise ValueError("Поле done_dates должно быть списком.")
        done_dates = {_parse_day(item) for item in raw_dates}

        return cls(name=name, created_at=created_at, done_dates=done_dates)


def add_habit(habits: list[Habit], name: str) -> Habit:
    """Добавляет привычку с уникальным именем."""
    clean = " ".join(name.split())
    if not clean:
        raise ValueError("Название не может быть пустым.")
    if any(habit.name.casefold() == clean.casefold() for habit in habits):
        raise ValueError(f"Привычка «{clean}» уже есть в списке.")

    habit = Habit(name=clean)
    habits.append(habit)
    return habit


def get_habit(habits: list[Habit], number: int) -> Habit:
    """Возвращает привычку по номеру в списке (нумерация с единицы)."""
    if not 1 <= number <= len(habits):
        raise IndexError(f"Нет привычки с номером {number}.")
    return habits[number - 1]


def remove_habit(habits: list[Habit], number: int) -> Habit:
    """Удаляет привычку по номеру и возвращает её."""
    habit = get_habit(habits, number)
    habits.remove(habit)
    return habit
