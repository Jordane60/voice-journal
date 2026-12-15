const { invoke } = window.__TAURI__.core;
const { listen } = window.__TAURI__.event;
const $ = (id) => document.getElementById(id);
const title = $("reminder-title");
const detail = $("reminder-detail");
const dismiss = $("dismiss-reminders");
const complete = $("complete-reminder");
const snooze = $("snooze-reminder");
const error = $("reminder-error");
let reminders = [];
let request = 0;
let busy = false;

function render() {
  const current = reminders[0];
  document.querySelector(".reminder-card").classList.toggle("testing", current?.id === 0);
  title.textContent = current?.title || "";
  title.title = current?.title || "";
  const due = current?.due && new Date(current.due);
  $("reminder-time").textContent = due ? due.toLocaleString(undefined, {
    ...(due.toDateString() === new Date().toDateString() ? {} : {month: "short", day: "numeric"}),
    hour: "numeric", minute: "2-digit"
  }) : "";
  const info = [];
  if (current?.deadline) {
    const date = new Date(current.deadline + "T12:00");
    const today = new Date();
    info.push(date.toDateString() === today.toDateString() ? "Due today" :
      "Due " + date.toLocaleDateString(undefined, {
        month: "short", day: "numeric", ...(date.getFullYear() === today.getFullYear() ? {} : { year: "numeric" }),
      }));
  }
  if (current?.repeat) info.push(current.repeat === "daily" ? "Repeats daily" : "Repeats weekly");
  if (reminders.length > 1) info.push(`${reminders.length - 1} more due`);
  detail.textContent = current?.id === 0 ? "Test only" : info.join(" · ") || "Reminder due";
  dismiss.title = current?.id === 0 ? "Dismiss test" : "Dismiss this reminder";
  dismiss.setAttribute("aria-label", dismiss.title);
  snooze.hidden = $("open-tasks").hidden = current?.id === 0;
  for (const button of [dismiss, complete, snooze]) button.disabled = busy || !current;
}

async function refreshReminders() {
  const version = ++request;
  try {
    const tasks = await invoke("due_reminders");
    if (version !== request) return;
    const previous = reminders[0]?.id;
    reminders = tasks.sort((a, b) => Number(b.id === 0) - Number(a.id === 0) || Date.parse(a.due) - Date.parse(b.due) || a.id - b.id);
    render();
    if (reminders.length && previous !== reminders[0].id && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
      document.querySelector(".bell-mark .glyph").animate([0, -15, 12, -8, 4, 0].map(deg => ({ transform: "rotate(" + deg + "deg)" })), { duration: 520 });
    }
  } catch (message) {
    if (version === request) showError(message);
  }
}

function showError(message) {
  error.hidden = !message;
  error.textContent = message ? String(message) : "";
}

async function act(command, args) {
  if (busy) return;
  const focused = document.activeElement;
  busy = true;
  showError();
  render();
  try {
    await invoke(command, args);
    await refreshReminders();
  } catch (message) {
    showError(message);
  } finally {
    busy = false;
    render();
    if (reminders.length && [dismiss, complete, snooze].includes(focused) &&
        (document.activeElement === document.body || document.activeElement === focused)) {
      (focused.hidden ? dismiss : focused).focus();
    }
  }
}

dismiss.onclick = () => {
  const { id, due } = reminders[0];
  return act("dismiss_reminder", { id, due });
};
complete.onclick = () => reminders[0].id === 0 ? dismiss.onclick()
  : act("complete_task", { id: reminders[0].id, completed: true });
snooze.onclick = () => act("snooze_task", { id: reminders[0].id });
$("open-tasks").onclick = () => invoke("open_tasks_view").catch(showError);

(async () => {
  await listen("reminders-changed", refreshReminders);
  await refreshReminders();
})();
