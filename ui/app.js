// Journal window: day list, entry cards you can edit in place, search, record button.
// The files stay plain Markdown: "# Day title", then "## 12:22 AM · quick note · 8s" + text.

const { invoke } = window.__TAURI__.core;
const { listen } = window.__TAURI__.event;

const $ = (id) => document.getElementById(id);
function glyph(name) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  const use = document.createElementNS(svg.namespaceURI, "use");
  use.setAttribute("href", "icons.svg#" + name);
  svg.setAttribute("class", "glyph");
  svg.setAttribute("aria-hidden", "true");
  svg.append(use);
  return svg;
}

const els = {
  search: $("search"), count: $("count"), days: $("days"), title: $("day-title"),
  status: $("status"), entries: $("entries"), empty: $("empty"),
  record: $("record"), folder: $("folder"), write: $("write"),
};

let days = [];          // [{date, label}]
let current = null;     // "YYYY-MM-DD"
let base = "";          // file text as last loaded/saved
let doc = null;         // {preamble, entries:[{heading, body}]}
let saveTimer = null;
let pendingSave = null;
let saveFailure = "";
let editVersion = 0;
let dayRequest = 0;
let historyRequest = 0;
const pinSuffix = " <!-- vj:pin -->";
let reloadWanted = false;
let staleFrom = -1;     // entries from this index arrived but aren't drawn yet
let dirty = false;      // true only after you actually change something
let deleted = 0;        // entries you deleted on purpose since the last save
let lastStatus = { recording: false, pending: 0, model: "" };

// ---------------------------------------------------------------- markdown

function parse(md) {
  const parts = md.split(/^## /m);
  const preamble = parts.shift();
  const entries = parts.map((p) => {
    const nl = p.indexOf("\n");
    const heading = (nl < 0 ? p : p.slice(0, nl)).trim();
    const body = nl < 0 ? "" : p.slice(nl + 1).trim();
    const pinned = heading.endsWith(pinSuffix);
    const raw = pinned ? heading.slice(0, -pinSuffix.length) : heading;
    const audioMarker = raw.match(/ <!-- vj:audio:\d{15} -->$/)?.[0] || "";
    return { heading: raw.slice(0, raw.length - audioMarker.length), audioMarker, pinned, body };
  });
  return { preamble, entries };
}

function serialize(d) {
  let out = d.preamble;
  if (out && !out.endsWith("\n\n")) out = out.replace(/\n*$/, "\n\n");
  for (const e of d.entries) {
    if (!e.draft || e.body.trim()) out += `## ${e.heading}${e.audioMarker || ""}${e.pinned ? pinSuffix : ""}\n\n${e.body.trim()}\n\n`;
  }
  return out.replace(/\r\n?/g, "\n");
}

function dayTitle(date) {
  const d = new Date(date + "T12:00:00");
  return d.toLocaleDateString("en-US", { weekday: "long", month: "long", day: "numeric", year: "numeric" });
}

function today() {
  const d = new Date();
  const p = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

function clockNow() {
  return new Date().toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit" });
}

// ---------------------------------------------------------------- days

async function loadDays() {
  const q = els.search.value;
  const request = ++historyRequest;
  let results;
  try {
    results = await invoke("list_days", { query: q });
  } catch (error) {
    if (request === historyRequest) journalStatus(String(error), "error");
    return false;
  }
  if (request !== historyRequest || q !== els.search.value) return false;
  const searching = q.trim().length > 0;
  days = results;
  if (!searching && !days.some((day) => day.date === today())) {
    days = [{ date: today(), label: "Today", empty: true }, ...days].sort((a, b) => b.date.localeCompare(a.date));
  }
  const scroll = els.days.scrollTop;
  const focusDate = els.days.contains(document.activeElement) && document.activeElement.dataset.date;
  const fragment = document.createDocumentFragment();
  let month = "";
  let group;
  for (const day of days) {
    if (day.date.slice(0, 7) !== month) {
      month = day.date.slice(0, 7);
      const heading = document.createElement("h3");
      heading.textContent = new Date(day.date + "T12:00:00").toLocaleDateString(undefined, { month: "long", year: "numeric" });
      group = document.createElement("div");
      group.className = "history-month";
      group.append(heading);
      fragment.append(group);
    }
    const a = document.createElement("button");
    const date = new Date(day.date + "T12:00:00");
    const number = document.createElement("span");
    number.className = "history-date";
    number.textContent = date.getDate();
    const name = document.createElement("span");
    name.textContent = ["Today", "Yesterday"].includes(day.label)
      ? day.label : date.toLocaleDateString(undefined, { weekday: "long" });
    a.append(number, name);
    a.dataset.date = day.date;
    a.setAttribute("aria-label", day.date === today() ? `Today, ${dayTitle(day.date)}` : dayTitle(day.date));
    a.onclick = () => openDay(day.date);
    group.append(a);
  }
  els.days.replaceChildren(fragment);
  els.days.scrollTop = scroll;
  if (focusDate) els.days.querySelector(`[data-date="${focusDate}"]`)?.focus({ preventScroll: true });
  const n = results.length;
  els.count.hidden = !searching;
  els.count.textContent = n ? `${n} matching day${n === 1 ? "" : "s"}` : "No matching days";
  markActive();
  return true;
}

function markActive() {
  renderCalendar();
  for (const a of els.days.querySelectorAll("button[data-date]")) {
    if (a.dataset.date === current) a.setAttribute("aria-current", "date");
    else a.removeAttribute("aria-current");
  }
  const older = days.find((day) => day.date < current);
  const newer = days.findLast((day) => day.date > current);
  $("older-day").disabled = !older;
  $("newer-day").disabled = !newer;
  $("older-day").onclick = older ? () => openDay(older.date) : null;
  $("newer-day").onclick = newer ? () => openDay(newer.date) : null;
}

// ---------------------------------------------------------------- entries

async function openDay(date, { scrollEnd = false } = {}) {
  const request = ++dayRequest;
  if (!await flushSave() || request !== dayRequest) return false;
  try {
    const r = await invoke("read_day", { date });
    if (request !== dayRequest || !await flushSave() || request !== dayRequest) return false;
    current = date;
    base = r.text;
    doc = parse(base);
    dirty = false;
    deleted = 0;
    reloadWanted = false;
    journalStatus();
    render({ scrollEnd });
    if (!scrollEnd) els.entries.scrollTop = 0;
    markActive();
    return true;
  } catch (error) {
    if (request === dayRequest) journalStatus(String(error), "error");
    return false;
  }
}

function updateDayHeading() {
  if (current) {
    const date = new Date(current + "T12:00:00");
    $("day-context").textContent = current === today() ? "Today" : date.toLocaleDateString(undefined, { weekday: "long" });
    els.title.textContent = date.toLocaleDateString(undefined, {
      month: "long", day: "numeric", ...(date.getFullYear() !== new Date().getFullYear() ? { year: "numeric" } : {})
    });
  }
  els.write.querySelector("span").textContent = current && current !== today() ? "Write today" : "Write entry";
}

function render({ scrollEnd = false, freshFrom = -1 } = {}) {
  staleFrom = -1;
  updateDayHeading();
  const frag = document.createDocumentFragment();
  const pre = (doc?.preamble || "").replace(/^# .*\n?/, "").trim();
  updateEntryCount();
  if (pre) {
    const p = document.createElement("div");
    p.className = "preamble";
    p.textContent = pre;
    frag.append(p);
  }
  (doc?.entries || []).forEach((e, i) => frag.append(card(e, i >= freshFrom && freshFrom >= 0)));
  els.entries.replaceChildren(frag);
  els.empty.hidden = !!(doc && doc.entries.length) || !!pre;
  highlight();
  if (scrollEnd) els.entries.scrollTop = els.entries.scrollHeight;
}

function updateEntryCount() {
  const count = doc?.entries.filter((entry) => !entry.draft).length || 0;
  $("entry-count").textContent = `${count} ${count === 1 ? "entry" : "entries"}`;
}

function card(e, fresh) {
  const div = document.createElement("article");
  div.className = "entry" + (fresh ? " fresh" : "");
  const meta = document.createElement("div");
  meta.className = "meta";
  const h = document.createElement("div");
  h.className = "entry-details";
  const [time, ...metadata] = e.heading.split(" · ");
  const stamp = document.createElement("span");
  stamp.className = "entry-time";
  const source = metadata[0] === "typed" ? "edit" : metadata.length ? "wave" : "journal";
  stamp.append(glyph(source), time);
  h.append(stamp);
  for (const item of metadata) {
    const label = document.createElement("span");
    label.className = "entry-chip";
    label.textContent = item;
    h.append(label);
  }
  const actions = document.createElement("div");
  actions.className = "entry-actions";
  const copy = document.createElement("button");
  copy.title = "Copy entry";
  copy.append(glyph("copy"));
  copy.disabled = !e.body.trim();
  copy.setAttribute("aria-label", `Copy entry at ${time}`);
  copy.onclick = async () => {
    try {
      await navigator.clipboard.writeText(e.body);
      journalStatus("Entry copied", "saved");
    } catch (error) {
      journalStatus(String(error), "error");
    }
  };
  const del = document.createElement("button");
  del.className = "del";
  function resetDelete() {
    del.classList.remove("confirm");
    del.replaceChildren(glyph("trash"));
    del.title = "Delete entry";
    del.setAttribute("aria-label", "Delete entry at " + time);
  }
  resetDelete();
  del.onclick = () => {
    if (!del.classList.contains("confirm")) {
      del.classList.add("confirm");
      del.textContent = "Delete?";
      del.title = "Click again to delete";
      del.setAttribute("aria-label", "Confirm delete entry at " + time);
      setTimeout(resetDelete, 3000);
      return;
    }
    const index = doc.entries.indexOf(e);
    if (index < 0) return;
    doc.entries.splice(index, 1);
    if (!e.draft) {
      deleted += 1;
      setDirty();
      scheduleSave(0);
    }
    render();
  };
  const pin = document.createElement("button");
  function updatePin() {
    pin.replaceChildren(glyph("pin"));
    pin.setAttribute("aria-label", "Pin entry at " + time);
    pin.setAttribute("aria-pressed", String(!!e.pinned));
    pin.title = e.pinned ? "Unpin entry" : "Pin entry";
    pin.disabled = !!e.draft;
  }
  updatePin();
  pin.onclick = () => {
    e.pinned = !e.pinned;
    updatePin();
    setDirty();
    scheduleSave(0);
  };
  actions.append(pin, copy, del);
  meta.append(h, actions);
  const body = document.createElement("div");
  body.className = "body";
  body.contentEditable = "plaintext-only";
  body.setAttribute("role", "textbox");
  body.setAttribute("aria-label", `Journal entry at ${e.heading}`);
  body.setAttribute("aria-multiline", "true");
  body.spellcheck = true;
  body.dataset.placeholder = "Write something…";
  body.textContent = e.body;
  body.oninput = () => {
    const text = body.innerText;
    if (text.trim() === e.body.trim()) return;
    if (!doc.entries.includes(e)) return;
    e.body = text;
    if (text.trim()) e.draft = false;
    updatePin();
    copy.disabled = !text.trim();
    updateEntryCount();
    setDirty();
    scheduleSave();
  };
  body.onblur = async () => {
    if (e.draft && !e.body.trim() && doc.entries.includes(e)) {
      doc.entries.splice(doc.entries.indexOf(e), 1);
      div.remove();
      if (!doc.entries.length && !doc.preamble.replace(/^# .*\n?/, "").trim()) els.empty.hidden = false;
    }
    if (!await flushSave()) return;
    if (staleFrom >= 0 && !editing()) {
      const from = staleFrom;
      staleFrom = -1;
      render({ freshFrom: from });
    }
    if (reloadWanted) reloadFromDisk();
  };
  div.append(meta, body);
  return div;
}

function editing() {
  return document.activeElement && document.activeElement.classList.contains("body");
}

// ---------------------------------------------------------------- saving

function journalStatus(message = "", state = "normal", detail = "") {
  const failed = dirty && !!saveFailure;
  $("journal-feedback").hidden = !message && !failed;
  $("journal-feedback").dataset.state = failed ? "error" : state;
  $("journal-status").textContent = failed ? (detail || saveFailure) : message;
  $("journal-save-actions").hidden = !failed;
}

function setDirty() {
  dirty = true;
  editVersion++;
}

function scheduleSave(delay = 800) {
  clearTimeout(saveTimer);
  if (!saveFailure && !shutdownLocked) saveTimer = setTimeout(flushSave, delay);
  journalStatus("Unsaved changes");
}

async function flushSave(explicit = false) {
  for (;;) {
    clearTimeout(saveTimer);
    saveTimer = null;
    if (!dirty && !pendingSave) return true;
    if (!explicit && (shutdownLocked || saveFailure)) return false;
    if (!pendingSave) pendingSave = save().finally(() => { pendingSave = null; });
    if (!await pendingSave) return false;
  }
}

async function save() {
  const text = serialize(doc);
  const version = editVersion;
  const removed = deleted;
  const sentCount = parse(text).entries.length;
  saveFailure = "";
  journalStatus("Saving…");
  try {
    const r = await invoke("save_day", { date: current, text, base, deleted });
    dirty = editVersion !== version;
    deleted -= removed;
    base = r.text;
    if (r.text !== text) {
      const before = doc.entries.length;
      // The backend returns the saved snapshot plus captures appended while we were editing.
      doc.entries.push(...parse(r.text).entries.slice(sentCount));
      updateEntryCount();
      if (editing()) staleFrom = staleFrom < 0 ? before : Math.min(staleFrom, before);
      else render({ freshFrom: before });
    }
    journalStatus(dirty ? "Unsaved changes" : "Saved", dirty ? "normal" : "saved");
    loadDays();
    return true;
  } catch (err) {
    saveFailure = "Could not save edits. " + String(err);
    journalStatus();
    return false;
  }
}

$("retry-day").onclick = () => flushSave(true);
$("copy-unsaved").onclick = async () => {
  const text = serialize(doc);
  try {
    await navigator.clipboard.writeText(text);
    if (saveFailure) journalStatus("", "error", "Unsaved day copied. " + saveFailure);
  } catch {
    const dialog = $("copy-unsaved-dialog");
    const copy = dialog.querySelector("textarea");
    copy.value = text;
    dialog.showModal();
    copy.select();
  }
};
$("copy-unsaved-dialog").onclose = () => {
  $("copy-unsaved-dialog").querySelector("textarea").value = "";
};

$("reload-day").onclick = async () => {
  if (pendingSave || !saveFailure || !window.confirm("Reload this day and discard unsaved changes?")) return;
  const date = current;
  const version = editVersion;
  const failure = saveFailure;
  try {
    const r = await invoke("read_day", { date });
    if (date !== current || version !== editVersion || failure !== saveFailure || pendingSave || shutdownLocked) return;
    clearTimeout(saveTimer);
    saveTimer = null;
    dirty = false;
    saveFailure = "";
    deleted = 0;
    base = r.text;
    doc = parse(base);
    reloadWanted = false;
    journalStatus("Reloaded", "saved");
    render();
  } catch (error) {
    journalStatus("", "error", "Could not reload this day. " + String(error));
  }
};

async function reloadFromDisk() {
  reloadWanted = false;
  if (!current) return;
  const date = current;
  const before = doc ? doc.entries.length : 0;
  try {
    const r = await invoke("read_day", { date });
    if (current !== date || r.text === base || dirty || pendingSave) return;
    if (editing()) { reloadWanted = true; return; }
    base = r.text;
    doc = parse(base);
    render({ scrollEnd: true, freshFrom: before });
  } catch (error) {
    if (current === date) journalStatus(String(error), "error");
  }
}

// ---------------------------------------------------------------- search

function highlight() {
  if (!window.CSS || !CSS.highlights) return;
  CSS.highlights.delete("search");
  const q = els.search.value.trim().toLowerCase();
  if (!q) return;
  const ranges = [];
  for (const node of els.entries.querySelectorAll(".body, .preamble")) {
    const t = node.firstChild;
    if (!t || t.nodeType !== Node.TEXT_NODE) continue;
    const s = t.textContent.toLowerCase();
    let i = s.indexOf(q);
    while (i >= 0) {
      const r = new Range();
      r.setStart(t, i);
      r.setEnd(t, i + q.length);
      ranges.push(r);
      i = s.indexOf(q, i + q.length);
    }
  }
  if (ranges.length) CSS.highlights.set("search", new Highlight(...ranges));
}

let searchTimer = null;
els.search.oninput = () => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(async () => {
    if (!await loadDays()) return;
    if (els.search.value && days.length && !days.some((d) => d.date === current)) {
      await openDay(days[0].date);
    }
    highlight();
  }, 200);
};

$("jump-today").onclick = async () => {
  clearTimeout(searchTimer);
  els.search.value = "";
  monthShown = "";
  await loadDays();
  await openDay(today());
  els.days.querySelector('[aria-current="date"]')?.scrollIntoView({ block: "nearest" });
};

// ---------------------------------------------------------------- status

function showStatus(s = lastStatus) {
  lastStatus = s;
  if (typeof s.audio_at_risk === "boolean") showBackupWarning(s.audio_at_risk);
  $("record-label").textContent = s.recording ? "Stop" : "Dictate";
  const shortcut = $("record-key");
  shortcut.hidden = !s.toggle_hotkey;
  shortcut.textContent = s.toggle_hotkey || "";
  els.record.title = [s.recording ? "Stop dictation" : "Start dictation", s.toggle_hotkey].filter(Boolean).join(" · ");
  els.record.classList.toggle("recording", Boolean(s.recording));
  els.record.disabled = Boolean(s.testing_mic);
  els.status.dataset.state = s.recording ? "recording" : s.testing_mic || s.pending || s.model ? "busy" : "ready";
  if (s.testing_mic) els.status.textContent = "Testing microphone…";
  else if (s.recording) els.status.textContent = "Recording...";
  else if (s.pending) els.status.textContent = "Transcribing...";
  else els.status.textContent = s.model || "Ready to record";
  els.status.title = els.status.textContent;
}

els.record.onclick = () => invoke("toggle_recording");
els.folder.onclick = () => invoke("open_folder");
els.write.onclick = async () => {
  if ((!doc || current !== today()) && !await openDay(today())) return;
  if (!doc.preamble.trim()) doc.preamble = `# ${dayTitle(current)}\n\n`;
  doc.entries.push({ heading: `${clockNow()} · typed`, body: "", draft: true });
  render({ scrollEnd: true });
  const bodies = els.entries.querySelectorAll(".body");
  bodies[bodies.length - 1]?.focus();
};
document.addEventListener("keydown", (e) => {
  if (e.ctrlKey && !e.altKey && !document.querySelector("dialog[open]") && e.key.toLowerCase() === "f") {
    e.preventDefault();
    $("journal-nav").click();
    setReaderFocus(false);
    els.search.focus();
  }
  if (!shutdownLocked && !e.defaultPrevented && e.ctrlKey && e.key.toLowerCase() === "s") {
    e.preventDefault();
    flushSave(true);
  }
});

listen("status", (e) => showStatus(e.payload));
listen("journal-changed", async (e) => {
  const date = e.payload;
  await loadDays();
  if (current === null) return openDay(date, { scrollEnd: true });
  if (current !== date) {
    // First capture of a new day: follow it if you were looking at yesterday's.
    if (date === today() && !editing()) openDay(date, { scrollEnd: true });
    return;
  }
  if (editing() || dirty || pendingSave) reloadWanted = true;
  else reloadFromDisk();
});

// ---------------------------------------------------------------- start

initCalendar();

(async () => {
  const s = await invoke("status");
  if (s.toggle_hotkey) $("hk-toggle").textContent = s.toggle_hotkey;
  if (s.hold_hotkey) $("hk-hold").textContent = s.hold_hotkey;
  showStatus(s);
  if (await loadDays()) {
    const initial = days.find((day) => day.date === today() && !day.empty) || days.find((day) => !day.empty);
    await openDay(initial?.date || today(), { scrollEnd: true });
  }
})();

$("close-pins").onclick = () => $("pins-dialog").close();
$("show-pins").onclick = async () => {
  if (!await flushSave()) return;
  const list = $("pins-list");
  list.textContent = "Loading entries…";
  $("pins-dialog").showModal();
  try {
    const pins = await invoke("pinned_entries");
    list.replaceChildren(...pins.map(pin => {
      const button = document.createElement("button");
      const stamp = document.createElement("small");
      stamp.textContent = dayTitle(pin.date) + " · " + pin.heading.split(" · ")[0];
      button.append(stamp, pin.excerpt);
      button.onclick = () => {
        $("pins-dialog").close();
        openSource({ ...pin, pinned: true });
      };
      return button;
    }));
    if (!pins.length) list.textContent = "Choose Pin on a journal entry to keep it here.";
  } catch (error) {
    list.textContent = String(error);
  }
};
