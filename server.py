"""Веб-интерфейс трекера привычек: статика и JSON API поверх habits.json."""

from __future__ import annotations

import argparse
import json
import threading
import webbrowser
from datetime import date, timedelta
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import storage
from habits import Habit, add_habit, remove_habit

ROOT = Path(__file__).resolve().parent
WEB_DIR = ROOT / "web"
DATA_PATH = storage.default_path()
LOCK = threading.Lock()


def build_state(habits: list[Habit]) -> dict:
    """Готовит данные для интерфейса: серии, отметки и последние 7 дней."""
    today = date.today()
    last_week = [today - timedelta(days=offset) for offset in range(6, -1, -1)]

    return {
        "today": today.isoformat(),
        "habits": [
            {
                **habit.to_dict(),
                "done_today": habit.is_done(today),
                "current_streak": habit.current_streak(today),
                "best_streak": habit.best_streak(),
                "total_done": habit.total_done(),
                "last7": [
                    {"date": day.isoformat(), "done": habit.is_done(day)}
                    for day in last_week
                ],
            }
            for habit in habits
        ],
    }


class HabitRequestHandler(SimpleHTTPRequestHandler):
    """Раздаёт файлы из web/ и обрабатывает /api/*."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WEB_DIR), **kwargs)

    def end_headers(self) -> None:
        # Чтобы правки CSS/JS подхватывались без ручной очистки кэша.
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self) -> None:
        route = urlparse(self.path).path
        if route == "/api/state":
            with LOCK:
                habits = self._load_or_fail()
                if habits is not None:
                    self._send_json(build_state(habits))
            return

        if route == "/":
            self.path = "/index.html"
        super().do_GET()

    def do_POST(self) -> None:
        route = urlparse(self.path).path
        if route not in ("/api/habits", "/api/habits/toggle"):
            self._fail(HTTPStatus.NOT_FOUND, "Неизвестный маршрут.")
            return

        payload = self._read_json()
        if payload is None:
            return

        raw_name = payload.get("name")
        if not isinstance(raw_name, str):
            self._fail(HTTPStatus.BAD_REQUEST, "Поле name обязательно.")
            return
        name = raw_name.strip()
        if not name:
            self._fail(HTTPStatus.BAD_REQUEST, "Название не может быть пустым.")
            return
        if len(name) > 80:
            self._fail(HTTPStatus.BAD_REQUEST, "Название длиннее 80 символов.")
            return

        with LOCK:
            habits = self._load_or_fail()
            if habits is None:
                return

            if route == "/api/habits":
                try:
                    add_habit(habits, name)
                except ValueError as exc:
                    self._fail(HTTPStatus.BAD_REQUEST, str(exc))
                    return
            else:
                habit = next((item for item in habits if item.name == name), None)
                if habit is None:
                    self._fail(HTTPStatus.NOT_FOUND, "Привычка не найдена.")
                    return
                if not habit.mark_done():
                    habit.unmark_done()

            self._save_and_respond(habits)

    def do_DELETE(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path != "/api/habits":
            self._fail(HTTPStatus.NOT_FOUND, "Неизвестный маршрут.")
            return

        name = (parse_qs(parsed.query).get("name") or [""])[0].strip()
        if not name:
            self._fail(HTTPStatus.BAD_REQUEST, "Не указано название привычки.")
            return

        with LOCK:
            habits = self._load_or_fail()
            if habits is None:
                return

            habit = next((item for item in habits if item.name == name), None)
            if habit is None:
                self._fail(HTTPStatus.NOT_FOUND, "Привычка не найдена.")
                return

            remove_habit(habits, habits.index(habit) + 1)
            self._save_and_respond(habits)

    def _load_or_fail(self) -> list[Habit] | None:
        try:
            return storage.load_habits(DATA_PATH)
        except storage.StorageError as exc:
            self._fail(HTTPStatus.INTERNAL_SERVER_ERROR, str(exc))
            return None

    def _save_and_respond(self, habits: list[Habit]) -> None:
        try:
            storage.save_habits(habits, DATA_PATH)
        except storage.StorageError as exc:
            self._fail(HTTPStatus.INTERNAL_SERVER_ERROR, str(exc))
            return
        self._send_json(build_state(habits))

    def _read_json(self) -> dict | None:
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        if length <= 0 or length > 10_000:
            self._fail(HTTPStatus.BAD_REQUEST, "Некорректная длина запроса.")
            return None

        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._fail(HTTPStatus.BAD_REQUEST, "Некорректный JSON.")
            return None
        if not isinstance(payload, dict):
            self._fail(HTTPStatus.BAD_REQUEST, "Ожидался JSON-объект.")
            return None
        return payload

    def _send_json(self, payload: dict, status: int = HTTPStatus.OK) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _fail(self, status: int, message: str) -> None:
        self._send_json({"error": message}, status)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Веб-интерфейс трекера привычек.")
    parser.add_argument("--port", type=int, default=8000, help="порт сервера (по умолчанию 8000)")
    parser.add_argument("--no-browser", action="store_true", help="не открывать браузер")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not WEB_DIR.is_dir():
        print(f"Не найдена папка с интерфейсом: {WEB_DIR}")
        return 1

    try:
        server = ThreadingHTTPServer(("127.0.0.1", args.port), HabitRequestHandler)
    except OSError as exc:
        print(f"Не удалось запустить сервер на порту {args.port}: {exc}")
        print("Попробуйте другой порт: python server.py --port 8001")
        return 1

    url = f"http://127.0.0.1:{args.port}/"
    print(f"Трекер привычек: {url}")
    print(f"Данные: {DATA_PATH}")
    print("Остановка: Ctrl+C")

    if not args.no_browser:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nСервер остановлен.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
