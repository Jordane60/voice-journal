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
  title.textContent = current?.title || "";
  title.title = current?.title || "";
  detail.textContent = current?.id === 0 ? "Test only" : reminders.length > 1 ? `${reminders.length - 1} more due` : "Reminder due";
  snooze.hidden = current?.id === 0;
  for (const button of [dismiss, complete, snooze]) button.disabled = busy || !current;
}

async function refreshReminders() {
  const version = ++request;
  try {
    const tasks = await invoke("due_reminders");
    if (version !== request) return;
    reminders = tasks.sort((a, b) => Number(b.id === 0) - Number(a.id === 0) || Date.parse(a.due) - Date.parse(b.due) || a.id - b.id);
    render();
  } catch (message) {
    if (version === request) showError(message);
  }
}

function showError(message) {
  error.hidden = !message;
  error.textContent = message ? String(message) : "";
}

async function act(command, args) {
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
  }
}

dismiss.onclick = () => act("dismiss_reminders", { ids: reminders[0]?.id === 0 ? [0] : reminders.map((task) => task.id) });
complete.onclick = () => act("complete_task", { id: reminders[0].id, completed: true });
snooze.onclick = () => act("snooze_task", { id: reminders[0].id });
$("open-tasks").onclick = () => invoke("open_tasks_view").catch(showError);

(async () => {
  await listen("reminders-changed", refreshReminders);
  await refreshReminders();
})();
