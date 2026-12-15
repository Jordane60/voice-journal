const taskDialog = $("task-dialog");
const taskForm = $("task-form");
const taskName = $("task-name");
const taskDue = $("task-due");
const taskRepeat = $("task-repeat");
const taskList = $("task-list");

let tasks = [];
let changes = [];
let taskRequest = 0;
let recentRequest = 0;
let recentEntries = [];
let activeView = "today";
let showCompleted = false;
let editingTask = null;
let initialDue = "";

function setView(view) {
  if (activeView === "settings" && view !== "settings") leaveSettings();
  if (view !== "review") pauseRecording();
  activeView = view;
  $("open-backup-review").hidden = view === "review";
  for (const name of ["today", "journal", "tasks", "review", "settings"]) {
    $(`${name === "tasks" ? "task" : name}-view`).hidden = name !== view;
    const button = $(`${name}-nav`);
    if (name === view) button.setAttribute("aria-current", "page");
    else button.removeAttribute("aria-current");
  }
  taskError();
  if (view === "today") refreshRecent();
  if (view === "settings") return loadSettings();
  if (view !== "journal") return refreshTasks();
}

function taskError(message = "") {
  $("task-error").hidden = !message;
  $("task-error").textContent = message;
}

async function refreshTasks() {
  const request = ++taskRequest;
  try {
    const [workspace] = await Promise.all([invoke("task_workspace"), refreshRecoveries(), refreshFailedBackups()]);
    if (request === taskRequest) {
      tasks = workspace.tasks;
      changes = workspace.changes;
      renderTasks();
      renderToday(true);
      renderRecent();
      renderReview();
    }
  } catch (error) {
    if (request === taskRequest) taskError(String(error));
  }
}

async function openSource(entry, date = entry?.date) {
  setView("journal");
  if (!await openDay(date)) return;
  if (!entry) return;
  if (entry.pinned && (!doc.entries[entry.index]?.pinned ||
      doc.entries[entry.index].heading !== entry.heading || !doc.entries[entry.index].body.startsWith(entry.excerpt))) {
    journalStatus("This entry changed. Reopen Pinned entries to refresh.", "error");
    return;
  }
  const indexed = Number.isInteger(entry.index) && doc.entries[entry.index]?.heading === entry.heading ? entry.index : -1;
  const exactIndex = indexed >= 0 && doc.entries[indexed].body.trim() === entry.transcript?.trim();
  const i = entry.transcript === undefined || exactIndex ? indexed
    : doc.entries.findIndex((item) => item.heading === entry.heading && item.body.trim() === entry.transcript.trim());
  const fallback = doc.entries.findIndex((item) => item.heading === entry.heading);
  const card = els.entries.querySelectorAll(".entry")[i >= 0 ? i : fallback];
  if (card) {
    card.tabIndex = -1;
    card.focus({ preventScroll: true });
    card.scrollIntoView({ block: "center" });
  }
}

async function openTask(id) {
  await setView("tasks");
  const task = tasks.find((item) => item.id === id);
  if (!task) {
    taskError("That task is no longer available.");
    return;
  }
  showCompleted = task.completed;
  renderTasks();
  const row = taskList.querySelector(`[data-task-id="${id}"]`);
  row?.focus({ preventScroll: true });
  row?.scrollIntoView({ block: "center" });
}

function makeButton(text, action, className = "") {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = text;
  button.onclick = action;
  button.className = className;
  return button;
}

async function changeTask(button, command, args) {
  const returnFocus = document.activeElement === button &&
    (command === "dismiss_reminder" || command === "snooze_task");
  const view = activeView;
  button.disabled = true;
  taskError();
  try {
    await invoke(command, args);
    // The task row can disappear on tasks-changed before the command resolves.
    // Use the persistent Tasks icon for confirmation.
    if (command === "complete_task" && args.completed) {
      const icon = $("tasks-nav").querySelector(".glyph");
      icon.classList.add("task-saved");
      setTimeout(() => icon.classList.remove("task-saved"), 430);
    }
    await refreshTasks();
    if (returnFocus && view === activeView &&
        (document.activeElement === document.body || document.activeElement === button)) {
      const row = document.querySelector(`.view:not([hidden]) [data-task-id="${args.id}"]`);
      (row || $("see-tasks")).focus();
    }
  } catch (error) {
    taskError(String(error));
    button.disabled = false;
  }
}

function taskAction(label, icon, click) {
  const button = makeButton("", click, "text-button task-action");
  button.title = label;
  button.setAttribute("aria-label", label);
  button.append(glyph(icon));
  return button;
}

function taskRow(task, fromToday = false) {
  const row = document.createElement("li");
  row.className = task.completed ? "task-row completed" : "task-row";
  row.dataset.taskId = task.id;
  row.tabIndex = -1;
  const check = makeButton(task.completed ? "✓" : "", () =>
    changeTask(check, "complete_task", { id: task.id, completed: !task.completed }), "task-check");
  check.setAttribute("role", "checkbox");
  check.setAttribute("aria-checked", String(task.completed));
  check.setAttribute("aria-label", `${task.completed ? "Reopen" : "Complete"} ${task.title}`);

  const content = document.createElement("div");
  content.className = "task-copy";
  const title = document.createElement("div");
  title.className = "task-name";
  title.textContent = task.title;
  content.append(title);
  const meta = document.createElement("div");
  meta.className = "task-meta";
  if (task.due) {
    const due = new Date(task.due);
    const time = document.createElement("time");
    time.dateTime = task.due;
    const sameDay = due.toDateString() === new Date().toDateString();
    time.textContent = due.toLocaleString(undefined, {
      ...(sameDay ? {} : {month: "short", day: "numeric"}), hour: "numeric", minute: "2-digit"
    });
    time.prepend(glyph("clock"));
    const label = missedReminder(task) ? "Reminder passed" : passedReminder(task) ? "Reminder dismissed" : "Reminder";
    time.prepend(label + " ");
    meta.append(time);
  }
  if (task.deadline) {
    const date = document.createElement("time");
    date.dateTime = task.deadline;
    date.textContent = (missedDeadline(task) ? "Deadline missed " : "Due ") +
      (task.deadline === today() ? "today" : shortDate(task.deadline));
    if (missedDeadline(task)) date.className = "overdue";
    meta.append(date);
  }
  if (task.repeat) {
    const repeat = document.createElement("span");
    repeat.textContent = task.repeat === "daily" ? "Repeats daily" : "Repeats weekly";
    repeat.prepend(glyph("repeat"));
    meta.append(repeat);
  }
  if (task.source || task.entry) {
    meta.append(makeButton(task.entry ? "View capture ↗" : "View entry day ↗",
      () => openSource(task.entry, task.entry?.date || task.source), "text-button"));
  }
  const planned = task.planned === today();
  if (!task.completed && (!fromToday || planned)) {
    const plan = makeButton(planned ? "Remove from Today" : "Add to Today", () =>
      changeTask(plan, "plan_task", { id: task.id, add: !planned }), "text-button");
    plan.setAttribute("aria-pressed", String(planned));
    meta.append(plan);
  }
  if (meta.childNodes.length) content.append(meta);

  const actions = document.createElement("div");
  actions.className = "task-actions";
  const remove = taskAction("Delete", "trash", () => {
    if (remove.dataset.confirm) {
      changeTask(remove, "remove_task", { id: task.id });
      return;
    }
    remove.dataset.confirm = "true";
    remove.textContent = "Delete?";
    remove.setAttribute("aria-label", "Confirm delete");
    setTimeout(() => {
      remove.replaceChildren(glyph("trash"));
      remove.setAttribute("aria-label", "Delete");
      delete remove.dataset.confirm;
    }, 3000);
  });
  if (missedReminder(task)) {
    const snooze = makeButton("Snooze", () => changeTask(snooze, "snooze_task", { id: task.id }), "text-button");
    snooze.title = "Delay the reminder 10 minutes. Deadline stays the same.";
    const dismiss = makeButton("Dismiss alert", () =>
      changeTask(dismiss, "dismiss_reminder", { id: task.id, due: task.due }), "text-button");
    meta.append(snooze, dismiss);
  }
  actions.append(taskAction("Edit", "edit", () => editTask(task)));
  if (!fromToday) actions.append(remove);
  row.append(check, content, actions);
  return row;
}

function renderTasks() {
  const openCount = tasks.filter((task) => !task.completed).length;
  const scheduled = tasks.filter((task) => !task.completed && task.due).length;
  $("tasks-count").hidden = openCount === 0;
  $("tasks-count").textContent = openCount;
  $("tasks-count").classList.toggle("large", openCount > 9);
  $("tasks-nav").title = openCount ? `Tasks · ${openCount} open` : "Tasks";
  $("tasks-nav").setAttribute("aria-label", $("tasks-nav").title);
  $("task-summary").textContent = `${openCount} open · ${scheduled} with reminders`;
  $("completed-filter").setAttribute("aria-pressed", String(showCompleted));
  $("open-filter").setAttribute("aria-pressed", String(!showCompleted));

  const groups = ["Overdue deadlines", "Missed reminders", "Today", "Upcoming", "Past reminders", "Unscheduled"];
  const day = today();
  const now = Date.now();
  const visible = tasks.filter((task) => task.completed === showCompleted).sort(byDue);
  const rows = [];
  if (showCompleted) rows.push(...visible.map(task => taskRow(task)));
  else {
    const groupFor = task => {
      if (missedDeadline(task, day)) return "Overdue deadlines";
      if (missedReminder(task, now)) return "Missed reminders";
      if (scheduledToday(task, day, now) || task.planned === day) return "Today";
      if (task.deadline || Date.parse(task.due) > now) return "Upcoming";
      return task.due ? "Past reminders" : "Unscheduled";
    };
    const byGroup = new Map(groups.map(group => [group, []]));
    for (const task of visible) byGroup.get(groupFor(task)).push(task);
    for (const group of groups) {
      if (!byGroup.get(group).length) continue;
      const label = document.createElement("li");
      label.className = "task-section";
      const heading = document.createElement("h2");
      heading.textContent = group;
      if (group === "Overdue deadlines") heading.className = "overdue";
      label.append(heading);
      if (group === "Overdue deadlines" || group === "Missed reminders") {
        label.append(makeButton("Reschedule", () => showMove(group === "Missed reminders"), "text-button"));
      }
      rows.push(label, ...byGroup.get(group).map(task => taskRow(task)));
    }
  }
  taskList.replaceChildren(...rows);
  $("task-empty").hidden = visible.length > 0;
  $("task-empty-title").textContent = showCompleted ? "No completed tasks" : "No open tasks";
  $("task-examples").hidden = showCompleted;
}

const shortDate = day => new Date(day + "T12:00").toLocaleDateString(undefined, { month: "short", day: "numeric" });
const dueTime = task => Math.min(task.due && (!task.reminded || task.completed) ? Date.parse(task.due) : Infinity,
  task.deadline ? Date.parse(task.deadline + "T23:59:59.999") : Infinity);
const byDue = (a, b) => dueTime(a) - dueTime(b) || b.id - a.id;
const missedDeadline = (task, day = today()) => !task.completed && task.deadline && task.deadline < day;
const passedReminder = (task, now = Date.now()) => !task.completed && Date.parse(task.due) <= now;
const missedReminder = (task, now) => !task.reminded && passedReminder(task, now);
const scheduledToday = (task, day, now) => task.deadline === day ||
  (Date.parse(task.due) > now && new Date(task.due).toDateString() === new Date(now).toDateString());

let todayKey = "";
let expandOverdue = false;
let expandMissed = false;

function renderToday(force = false) {
  const now = Date.now();
  const open = tasks.filter((task) => !task.completed).sort(byDue);
  const day = today();
  const overdue = [], missed = [], todayTasks = [], planned = [];
  for (const task of open) {
    if (missedDeadline(task, day)) overdue.push(task);
    else if (missedReminder(task, now)) missed.push(task);
    else if (scheduledToday(task, day, now)) todayTasks.push(task);
    else if (task.planned === day) planned.push(task);
  }
  const key = JSON.stringify([day, ...[planned, overdue, missed, todayTasks].map(items =>
    items.map(task => [task.id, passedReminder(task, now)]))]);
  if (!force && todayKey === key) return;
  todayKey = key;
  $("today-date").textContent = dayTitle(day);
  $("upcoming-panel").hidden = !todayTasks.length;
  $("schedule-empty").hidden = !!(todayTasks.length || planned.length || overdue.length || missed.length);
  expandOverdue = renderAlertPanel("overdue", overdue, expandOverdue, "overdue deadlines");
  expandMissed = renderAlertPanel("missed", missed, expandMissed, "missed reminders");
  $("today-list").replaceChildren(...todayTasks.map((task) => taskRow(task, true)));
  $("planned-panel").hidden = !planned.length;
  $("planned-list").replaceChildren(...planned.map(task => taskRow(task, true)));
  $("upcoming-count").textContent = todayTasks.length;
}

function renderAlertPanel(id, items, expanded, label) {
  $(id + "-panel").hidden = !items.length;
  $(id + "-count").textContent = items.length;
  const more = $("expand-" + id);
  more.hidden = items.length <= 2;
  expanded = expanded && !more.hidden;
  more.setAttribute("aria-expanded", String(expanded));
  more.textContent = expanded ? "Show fewer" : "Show all " + items.length + " " + label;
  const visible = expanded ? items : items.slice(0, 2);
  $(id + "-list").replaceChildren(...visible.map(task => taskRow(task, true)));
  return expanded;
}

$("expand-overdue").onclick = () => {
  expandOverdue = !expandOverdue;
  renderToday(true);
};
$("expand-missed").onclick = () => {
  expandMissed = !expandMissed;
  renderToday(true);
};

async function refreshRecent() {
  const request = ++recentRequest;
  try {
    const recent = await invoke("recent_days");
    if (request !== recentRequest) return;
    recentEntries = recent.flatMap(day => parse(day.text).entries.map((entry, index) => ({
      date: day.date, heading: entry.heading, transcript: entry.body, index
    })).reverse()).filter(entry => entry.transcript).slice(0, 6);
    renderRecent();
  } catch (error) {
    if (request === recentRequest && activeView === "today") taskError(String(error));
  }
}

function renderRecent() {
  const day = today();
  const yesterday = new Date(day + "T12:00");
  yesterday.setDate(yesterday.getDate() - 1);
  const previousDay = dateTimeInput(yesterday).slice(0, 10);
  $("recent-list").replaceChildren(...recentEntries.flatMap((entry, i) => {
    const row = document.createElement("li");
    row.className = "recent-row";
    const button = makeButton(entry.transcript, () => openSource(entry), "recent-capture");
    const meta = document.createElement("div");
    meta.className = "task-meta";
    const linked = tasks.filter((task) => task.entry?.date === entry.date &&
      task.entry.heading === entry.heading && task.entry.transcript === entry.transcript);
    const pendingChange = changes.some((change) => change.entry.date === entry.date &&
      change.entry.heading === entry.heading && change.entry.transcript === entry.transcript);
    const statuses = [];
    if (linked.length) statuses.push(`${linked.length} task${linked.length === 1 ? "" : "s"}`);
    if (linked.some((task) => task.needs_review) || pendingChange) statuses.push("Needs review");
    const [time, ...details] = entry.heading.split(" · ");
    const stamp = document.createElement("time");
    stamp.textContent = time;
    button.setAttribute("aria-label", dayTitle(entry.date) + ", " + time + ". " + entry.transcript);
    meta.append(stamp);
    if (details.length) meta.append(" · " + details.join(" · "));
    for (const status of statuses) {
      const chip = document.createElement("span");
      chip.className = "capture-chip";
      chip.textContent = status;
      meta.append(chip);
    }
    row.append(meta, button);
    if (entry.date === day || entry.date === recentEntries[i - 1]?.date) return [row];
    const divider = document.createElement("li");
    divider.className = "recent-day";
    divider.textContent = entry.date === previousDay ? "Yesterday" : dayTitle(entry.date);
    return [divider, row];
  }));
  $("recent-empty").hidden = recentEntries.length > 0;
}

function reviewCard(title, transcript, entry) {
  const row = document.createElement("li");
  row.className = "review-row";
  const heading = document.createElement("h2");
  heading.textContent = title;
  const quote = document.createElement("blockquote");
  quote.textContent = transcript;
  row.append(heading, quote);
  if (entry) row.append(makeButton("View capture ↗", () => openSource(entry), "text-button"));
  return row;
}

function changeReviewRow(change) {
  const row = reviewCard(`Reschedule: ${change.query}`, change.entry.transcript, change.entry);
  const fields = document.createElement("div");
  fields.className = "review-fields";
  const field = (label, input) => {
    const element = document.createElement("label");
    element.append(label, input);
    return element;
  };
  const select = document.createElement("select");
  select.add(new Option("Choose a task", ""));
  for (const task of tasks.filter((item) => !item.completed)) {
    select.add(new Option(task.title, task.id));
  }
  select.value = change.target ?? "";
  const due = document.createElement("input");
  due.type = "datetime-local";
  const proposed = dateTimeInput(change.due);
  due.value = proposed;
  fields.append(field("Task", select), field("New reminder time", due));
  const actions = document.createElement("div");
  actions.className = "review-actions";
  const confirm = makeButton("Confirm change", () => changeTask(confirm, "resolve_change", {
    id: change.id, target: Number(select.value),
    due: due.value === proposed ? change.due : due.value
  }), "primary");
  const sync = () => { confirm.disabled = !select.value || !due.value; };
  select.onchange = () => { due.value = Number(select.value) === change.target ? proposed : ""; sync(); };
  due.oninput = sync;
  const dismiss = makeButton("Discard request", () => changeTask(dismiss, "resolve_change", {
    id: change.id, target: null, due: null
  }), "text-button");
  sync();
  actions.append(dismiss, confirm);
  row.append(fields, actions);
  return row;
}

function renderReview() {
  const needsTime = tasks.filter((task) => !task.completed && task.needs_review);
  const reviewItems = needsTime.length + changes.length + recoveryCount();
  const count = reviewItems + failedBackupCount();
  $("review-count").hidden = count === 0;
  $("review-count").textContent = count;
  $("review-count").classList.toggle("large", count > 9);
  $("review-nav").title = count ? `Review · ${count} pending` : "Review";
  $("review-nav").setAttribute("aria-label", $("review-nav").title);
  $("today-review").hidden = reviewItems === 0;
  $("today-review-label").textContent = `${reviewItems} ${reviewItems === 1 ? "capture needs" : "items need"} review`;
  $("review-empty").hidden = count > 0;
  const rows = needsTime.map((task) => {
    const row = reviewCard(task.title, task.entry?.transcript || task.title, task.entry);
    const actions = document.createElement("div");
    actions.className = "review-actions";
    const keep = makeButton("Keep without reminder", () => changeTask(keep, "save_task", {
      id: task.id, title: task.title, deadline: task.deadline || null, due: null, repeat: null
    }), "text-button");
    actions.append(keep, makeButton("Set reminder time", () => editTask(task), "primary"));
    row.append(actions);
    return row;
  });
  $("review-list").replaceChildren(...rows, ...changes.map(changeReviewRow));
}

function dateTimeInput(due) {
  if (!due) return "";
  const date = new Date(due);
  const pad = (value) => String(value).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

function editTask(task = null) {
  editingTask = task;
  $("task-dialog-title").textContent = task ? "Edit task" : "New task";
  $("task-form-error").hidden = true;
  $("task-deadline").value = task?.deadline || "";
  $("task-planned").checked = task ? task.planned === today() : activeView === "today";
  taskName.value = task?.title || "";
  initialDue = dateTimeInput(task?.due);
  taskDue.value = initialDue;
  taskRepeat.value = task?.repeat || "";
  taskRepeat.disabled = !initialDue;
  taskDialog.showModal();
}

taskForm.onsubmit = async (event) => {
  event.preventDefault();
  const save = $("save-task");
  save.disabled = true;
  $("cancel-task").disabled = true;
  const due = taskDue.value === initialDue ? editingTask?.due : taskDue.value;
  try {
    await invoke("save_task", {
      deadline: $("task-deadline").value || null, planned: $("task-planned").checked,
      id: editingTask?.id ?? null, title: taskName.value, due: due || null, repeat: due ? taskRepeat.value || null : null
    });
    if (!editingTask) showCompleted = false;
    taskDialog.close();
    taskError();
    await refreshTasks();
  } catch (error) {
    $("task-form-error").textContent = String(error);
    $("task-form-error").hidden = false;
  } finally {
    save.disabled = false;
    $("cancel-task").disabled = false;
  }
};

$("see-journal").onclick = () => setView("journal");
$("see-tasks").onclick = () => {
  showCompleted = false;
  setView("tasks");
};
$("journal-nav").onclick = () => setView("journal");
$("tasks-nav").onclick = () => setView("tasks");
$("today-nav").onclick = () => setView("today");
$("review-today").onclick = () => setView("today");
$("review-nav").onclick = () => setView("review");
$("settings-nav").onclick = () => setView("settings");
$("today-open-review").onclick = () => setView("review");
$("today-task").onclick = () => editTask();
$("new-task").onclick = () => editTask();
$("clear-reminder").onclick = () => { taskDue.value = ""; taskRepeat.disabled = true; taskRepeat.value = ""; };
taskDue.oninput = () => { taskRepeat.disabled = !taskDue.value; };
$("cancel-task").onclick = () => taskDialog.close();
$("open-filter").onclick = () => { showCompleted = false; renderTasks(); };
$("completed-filter").onclick = () => { showCompleted = true; renderTasks(); };
taskDialog.oncancel = (event) => {
  if ($("save-task").disabled) event.preventDefault();
};

async function checkTasksRequest() {
  const destination = await invoke("take_workspace_view");
  if (!destination) return;
  if (destination.kind === "entry") await openSource(destination.value);
  else if (destination.kind === "task") await openTask(destination.value);
  else {
    if (destination.value === "journal" && $("workspace-search").open) $("workspace-search").close();
    await setView(destination.value);
  }
}

(async () => {
  await listen("tasks-changed", refreshTasks);
  await listen("workspace-view", checkTasksRequest);
  await listen("journal-changed", () => { if (activeView === "today") refreshRecent(); });
  await checkTasksRequest();
  await refreshTasks();
  await refreshRecent();
  // Clock-based sections need to roll over even if no data changed.
  setInterval(() => {
    const previous = todayKey;
    renderToday();
    if (previous !== todayKey) { renderTasks(); renderRecent(); }
  }, 30_000);
})();

const moveDialog = $("move-dialog");
$("move-open").onclick = () => showMove(false);
$("move-missed").onclick = () => showMove(true);
$("move-cancel").onclick = () => moveDialog.close();
moveDialog.oncancel = event => {
  if ($("move-cancel").disabled) event.preventDefault();
};

function showMove(reminders) {
  const target = $("move-date");
  const tomorrow = new Date();
  tomorrow.setDate(tomorrow.getDate() + 1);
  target.min = today();
  target.value = dateTimeInput(tomorrow).slice(0, 10);
  $("move-error").textContent = "";
  const previewTime = Date.now();
  const previewDay = today();
  $("move-title").textContent = reminders ? "Reschedule missed reminders" : "Reschedule overdue tasks";
  const rows = tasks.filter(task => reminders ? !missedDeadline(task, previewDay) && missedReminder(task, previewTime)
    : missedDeadline(task, previewDay)).sort(byDue).map(task => {
    const label = document.createElement("label");
    const check = document.createElement("input");
    check.type = "checkbox";
    check.checked = true;
    check.onchange = preview;
    const title = document.createElement("span");
    const detail = document.createElement("small");
    title.textContent = task.title;
    title.append(detail);
    label.append(check, title);
    return { task, check, label, detail };
  });
  const selected = () => rows.filter(row => row.check.checked);
  function preview() {
    for (const { task, check, detail } of rows) {
      const dates = [];
      const arrow = check.checked && target.value ? " → " + shortDate(target.value) : "";
      if (task.deadline && task.deadline < previewDay) dates.push("Deadline " + shortDate(task.deadline) + arrow);
      if (missedReminder(task, previewTime)) {
        const due = new Date(task.due);
        dates.push("Reminder " + shortDate(dateTimeInput(due).slice(0, 10)) + arrow +
          " at " + due.toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" }));
      }
      detail.textContent = dates.join(" · ");
    }
    $("move-submit").textContent = "Reschedule (" + selected().length + ")";
    $("move-submit").disabled = !selected().length;
  }
  $("move-list").replaceChildren(...rows.map(row => row.label));
  target.oninput = preview;
  preview();
  $("move-form").onsubmit = async event => {
    event.preventDefault();
    if (previewDay !== today() || selected().some(({ task }) =>
      !missedReminder(task, previewTime) && missedReminder(task))) {
      $("move-error").textContent = "The schedule changed. Reopen the preview.";
      return;
    }
    const items = selected().map(({ task: { id, due, deadline, reminded } }) => ({ id, due, deadline, reminded: !!reminded }));
    const controls = [...event.target.elements];
    controls.forEach(el => el.disabled = true);
    try {
      await invoke("move_overdue", { items, date: target.value });
      moveDialog.close();
      await refreshTasks();
    } catch (error) {
      $("move-error").textContent = String(error);
    } finally {
      controls.forEach(el => el.disabled = false);
    }
  };
  moveDialog.showModal();
}
