// Calendar and list share the same history snapshot. Browsing a month never
// reads a journal file or moves the editor until a day is selected.
let monthShown = "";
let calendarSelection = "";
let calendarEnabled = true;
let calendarKey = "";

function setReaderFocus(enabled) {
  if ($("history").hidden === enabled) return;
  const top = els.entries.getBoundingClientRect().top;
  const anchor = [...els.entries.children].find(el => el.getBoundingClientRect().bottom > top);
  const offset = anchor?.getBoundingClientRect().top;
  $("history").hidden = enabled;
  const control = $("focus-reader");
  control.setAttribute("aria-pressed", String(enabled));
  control.title = enabled ? "Show journal history" : "Hide history for focused reading";
  if (anchor) els.entries.scrollTop += anchor.getBoundingClientRect().top - offset;
}

function initCalendar() {
  // Update date labels after midnight or sleep without replacing an active editor.
  let lastDay = today();
  function checkDay() {
    const day = today();
    if (day === lastDay) return;
    lastDay = day;
    updateDayHeading();
    loadDays();
  }
  window.addEventListener("focus", checkDay);
  setInterval(checkDay, 60_000);

  const week = $("weekdays");
  const formatter = new Intl.DateTimeFormat(undefined, { weekday: "narrow" });
  for (let n = 0; n < 7; n++) {
    const label = document.createElement("span");
    label.textContent = formatter.format(new Date(2023, 0, 1 + n));
    week.append(label);
  }
  $("focus-reader").onclick = () => setReaderFocus(!$("history").hidden);
  $("toggle-calendar").onclick = () => {
    calendarEnabled = !calendarEnabled;
    monthShown = "";
    renderCalendar();
    if (!calendarEnabled) els.days.querySelector('[aria-current="date"]')?.scrollIntoView({ block: "nearest" });
  };
  $("month-days").onkeydown = event => {
    if (event.altKey || event.ctrlKey || event.metaKey) return;
    const grid = $("month-days");
    const options = [...grid.querySelectorAll("button")];
    const index = options.indexOf(event.target);
    const step = { ArrowLeft: -1, ArrowRight: 1, Home: -index, End: options.length - index - 1 }[event.key];
    if (step === undefined || index < 0) return;
    event.preventDefault();
    const next = options[index + step];
    if (!next) return;
    event.target.tabIndex = -1;
    next.tabIndex = 0;
    next.focus();
  };
  document.addEventListener("keydown", event => {
    if (event.key !== "Escape" || event.isComposing || !$("history").hidden ||
        $("journal-view").hidden || document.querySelector("dialog[open]")) return;
    setReaderFocus(false);
  });
}

function renderCalendar() {
  const searching = !!els.search.value.trim();
  const toggle = $("toggle-calendar");
  const panel = $("calendar");
  panel.hidden = searching || !calendarEnabled;
  toggle.hidden = searching;
  toggle.setAttribute("aria-expanded", String(!panel.hidden));
  toggle.title = calendarEnabled ? "Show list only" : "Show calendar";
  toggle.setAttribute("aria-label", toggle.title);
  const icon = calendarEnabled ? "list" : "calendar";
  if (toggle.dataset.icon !== icon) {
    toggle.dataset.icon = icon;
    toggle.replaceChildren(glyph(icon));
  }
  if (panel.hidden) return;

  const months = [...new Set(days.map(day => day.date.slice(0, 7)))];
  const selected = current || today();
  if (selected !== calendarSelection || !months.includes(monthShown)) {
    monthShown = selected.slice(0, 7);
    calendarSelection = selected;
  }
  const month = new Date(monthShown + "-01T12:00");
  const prev = months.find(key => key < monthShown);
  const next = months.findLast(key => key > monthShown);
  const available = new Map(days.filter(day => day.date.startsWith(monthShown)).map(day => [day.date, day]));
  const localToday = today();
  // Saving on blur refreshes the day list. Keep the button under the pointer
  // intact when the visible month hasn't changed.
  const snapshot = JSON.stringify([monthShown, current, localToday, prev, next, [...available.values()]]);
  if (snapshot === calendarKey) return;
  calendarKey = snapshot;
  for (const [id, target] of [["month-prev", prev], ["month-next", next]]) {
    const control = $(id);
    control.disabled = !target;
    control.onclick = target ? () => {
      monthShown = target;
      renderCalendar();
      if (control.disabled) $("month-days").querySelector('[tabindex="0"]')?.focus();
    } : null;
  }
  $("month-label").textContent = month.toLocaleDateString(undefined, { month: "long", year: "numeric" });
  const grid = $("month-days");
  const restore = grid.contains(document.activeElement) ? document.activeElement.dataset.date : null;
  const tabDate = [restore, selected, ...available.keys()].find(key => available.has(key));
  const fragment = document.createDocumentFragment();
  const length = new Date(month.getFullYear(), month.getMonth() + 1, 0).getDate();
  for (let n = 1; n <= length; n++) {
    const key = monthShown + "-" + String(n).padStart(2, "0");
    const day = available.get(key);
    const cell = document.createElement(day ? "button" : "span");
    cell.textContent = n;
    if (n === 1) cell.style.gridColumnStart = month.getDay() + 1;
    if (day) {
      cell.dataset.date = key;
      cell.tabIndex = key === tabDate ? 0 : -1;
      cell.classList.toggle("has-entry", !day.empty);
      cell.setAttribute("aria-pressed", String(key === current));
      if (key === localToday) cell.setAttribute("aria-current", "date");
      cell.title = (key === localToday ? "Today, " : "") + dayTitle(key);
      cell.setAttribute("aria-label", cell.title);
      cell.onclick = () => openDay(key);
    } else {
      cell.setAttribute("aria-hidden", "true");
    }
    fragment.append(cell);
  }
  grid.replaceChildren(fragment);
  if (restore) grid.querySelector('[tabindex="0"]')?.focus({ preventScroll: true });
}
