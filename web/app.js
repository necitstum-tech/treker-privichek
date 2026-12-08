"use strict";

const els = {
  today: document.getElementById("today"),
  statHabits: document.getElementById("stat-habits"),
  statDone: document.getElementById("stat-done"),
  statBest: document.getElementById("stat-best"),
  form: document.getElementById("add-form"),
  input: document.getElementById("habit-name"),
  submit: document.getElementById("add-submit"),
  list: document.getElementById("habits"),
  empty: document.getElementById("empty"),
  template: document.getElementById("habit-template"),
  toast: document.getElementById("toast"),
  sync: document.getElementById("sync-status"),
};

const state = {
  habits: [],
  today: "",
};

const dayFormatter = new Intl.DateTimeFormat("ru-RU", {
  weekday: "long",
  day: "numeric",
  month: "long",
});

const shortDayFormatter = new Intl.DateTimeFormat("ru-RU", {
  weekday: "short",
  day: "numeric",
  month: "short",
});

function parseDay(iso) {
  return new Date(`${iso}T00:00:00`);
}

function capitalize(text) {
  return text.charAt(0).toUpperCase() + text.slice(1);
}

function formatToday(iso) {
  if (!iso) return "";
  return capitalize(dayFormatter.format(parseDay(iso)));
}

function formatShortDay(iso) {
  return shortDayFormatter.format(parseDay(iso));
}

let toastTimer = null;

function showToast(message, isError = false) {
  els.toast.textContent = message;
  els.toast.classList.toggle("is-error", isError);
  els.toast.classList.add("is-visible");

  window.clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => {
    els.toast.classList.remove("is-visible");
  }, 2800);
}

function reportError(error) {
  const message =
    error instanceof TypeError
      ? "Нет связи с сервером. Запустите python server.py."
      : error.message;
  showToast(message, true);
  console.error(error);
  els.sync.textContent = "Не удалось сохранить";
}

function setSynced(prefix) {
  const time = new Date().toLocaleTimeString("ru-RU", {
    hour: "2-digit",
    minute: "2-digit",
  });
  els.sync.textContent = `${prefix} в ${time}`;
}

async function request(url, options = {}) {
  const response = await fetch(url, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
  });

  const contentType = response.headers.get("Content-Type") || "";
  const data = contentType.includes("application/json")
    ? await response.json()
    : null;

  if (!response.ok) {
    throw new Error(data?.error || `Запрос не удался (${response.status})`);
  }
  return data;
}

function applyState(data, note = "Обновлено") {
  state.habits = Array.isArray(data?.habits) ? data.habits : [];
  state.today = data?.today || "";
  render();
  setSynced(note);
}

async function loadState() {
  try {
    applyState(await request("/api/state"), "Обновлено");
  } catch (error) {
    reportError(error);
    render();
  }
}

async function sendMutation(url, options) {
  try {
    const data = await request(url, options);
    applyState(data, "Сохранено");
    return data;
  } catch (error) {
    reportError(error);
    return null;
  }
}

function renderHabit(habit) {
  const node = els.template.content.firstElementChild.cloneNode(true);
  node.dataset.name = habit.name;
  node.classList.toggle("is-done", habit.done_today);

  const check = node.querySelector(".habit__check");
  check.setAttribute("aria-pressed", String(habit.done_today));
  check.setAttribute(
    "aria-label",
    habit.done_today
      ? `Снять отметку с «${habit.name}» за сегодня`
      : `Отметить «${habit.name}» выполненной сегодня`,
  );

  const remove = node.querySelector(".habit__delete");
  remove.setAttribute("aria-label", `Удалить «${habit.name}»`);

  node.querySelector(".habit__name").textContent = habit.name;
  node.querySelector('[data-field="streak"]').textContent = habit.current_streak;
  node.querySelector('[data-field="best"]').textContent = habit.best_streak;
  node.querySelector('[data-field="total"]').textContent = habit.total_done;

  const week = node.querySelector(".habit__week");
  week.replaceChildren(
    ...habit.last7.map((day) => {
      const dot = document.createElement("span");
      dot.className = "day";
      dot.classList.toggle("is-done", day.done);
      dot.classList.toggle("is-today", day.date === state.today);
      dot.setAttribute("role", "img");
      dot.setAttribute(
        "aria-label",
        `${formatShortDay(day.date)}: ${day.done ? "выполнено" : "нет отметки"}`,
      );
      dot.title = `${formatShortDay(day.date)} — ${day.done ? "выполнено" : "нет отметки"}`;
      return dot;
    }),
  );

  return node;
}

function render() {
  const habits = state.habits;
  const doneToday = habits.filter((habit) => habit.done_today).length;
  const best = habits.reduce(
    (maximum, habit) => Math.max(maximum, habit.best_streak),
    0,
  );

  els.statHabits.textContent = String(habits.length);
  els.statDone.textContent = `${doneToday}/${habits.length}`;
  els.statBest.textContent = `${best} дн.`;
  els.today.textContent = formatToday(state.today);
  els.empty.hidden = habits.length > 0;
  els.list.replaceChildren(...habits.map(renderHabit));
}

els.form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const name = els.input.value.trim();
  if (!name) {
    els.input.focus();
    return;
  }

  els.submit.disabled = true;
  const data = await sendMutation("/api/habits", {
    method: "POST",
    body: JSON.stringify({ name }),
  });
  els.submit.disabled = false;

  if (data) {
    els.input.value = "";
    els.input.focus();
    showToast(`«${name}» добавлена`);
  }
});

els.list.addEventListener("click", async (event) => {
  const button = event.target.closest("button[data-action]");
  if (!button) return;

  const item = button.closest(".habit");
  const name = item?.dataset.name;
  if (!name) return;

  if (button.dataset.action === "toggle") {
    button.disabled = true;
    const data = await sendMutation("/api/habits/toggle", {
      method: "POST",
      body: JSON.stringify({ name }),
    });
    button.disabled = false;

    if (data) {
      const habit = data.habits.find((entry) => entry.name === name);
      if (habit?.done_today) {
        showToast(`«${name}» отмечена · серия ${habit.current_streak} дн.`);
      } else {
        showToast(`Отметка с «${name}» снята`);
      }
    }
  }

  if (button.dataset.action === "delete") {
    const confirmed = window.confirm(
      `Удалить «${name}»? Прогресс по этой привычке будет потерян.`,
    );
    if (!confirmed) return;

    const data = await sendMutation(
      `/api/habits?name=${encodeURIComponent(name)}`,
      { method: "DELETE" },
    );
    if (data) showToast(`«${name}» удалена`);
  }
});

loadState();

if (window.matchMedia("(pointer: fine)").matches) {
  els.input.focus();
}
