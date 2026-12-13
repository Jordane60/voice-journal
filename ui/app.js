// Journal window: day list, entry cards you can edit in place, search, record button.
// The files stay plain Markdown: "# Day title", then "## 12:22 AM · quick note · 8s" + text.

const { invoke } = window.__TAURI__.core;
const { listen } = window.__TAURI__.event;

const $ = (id) => document.getElementById(id);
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
    return { heading, body };
  });
  return { preamble, entries };
}

function serialize(d) {
  let out = d.preamble;
  if (out && !out.endsWith("\n\n")) out = out.replace(/\n*$/, "\n\n");
  for (const e of d.entries) out += `## ${e.heading}\n\n${e.body.trim()}\n\n`;
  return out;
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
  days = await invoke("list_days", { query: q });
  els.days.replaceChildren(
    ...days.map((d) => {
      const a = document.createElement("a");
      a.textContent = d.label;
      a.dataset.date = d.date;
      a.className = d.date === current ? "active" : "";
      a.onclick = () => openDay(d.date);
      return a;
    })
  );
  const n = days.length;
  els.count.textContent = q ? `${n} day${n === 1 ? "" : "s"} match` : `${n} day${n === 1 ? "" : "s"}`;
}

function markActive() {
  for (const a of els.days.children) a.className = a.dataset.date === current ? "active" : "";
}

// ---------------------------------------------------------------- entries

async function openDay(date, { scrollEnd = false } = {}) {
  await flushSave();
  current = date;
  const r = await invoke("read_day", { date });
  base = r.text;
  doc = parse(base);
  dirty = false;
  deleted = 0;
  render({ scrollEnd });
  markActive();
}

function render({ scrollEnd = false, freshFrom = -1 } = {}) {
  staleFrom = -1;
  els.title.textContent = current ? dayTitle(current) : "Journal";
  const frag = document.createDocumentFragment();
  const pre = (doc?.preamble || "").replace(/^# .*\n?/, "").trim();
  if (pre) {
    const p = document.createElement("div");
    p.className = "preamble";
    p.textContent = pre;
    frag.append(p);
  }
  (doc?.entries || []).forEach((e, i) => frag.append(card(e, i, i >= freshFrom && freshFrom >= 0)));
  els.entries.replaceChildren(frag);
  els.empty.hidden = !!(doc && doc.entries.length) || !!pre;
  highlight();
  if (scrollEnd) els.entries.scrollTop = els.entries.scrollHeight;
}

function card(e, i, fresh) {
  const div = document.createElement("article");
  div.className = "entry" + (fresh ? " fresh" : "");
  const meta = document.createElement("div");
  meta.className = "meta";
  const h = document.createElement("span");
  h.textContent = e.heading;
  const del = document.createElement("button");
  del.className = "del";
  del.textContent = "Delete";
  del.onclick = () => {
    if (!del.classList.contains("confirm")) {
      del.classList.add("confirm");
      del.textContent = "Click again to delete";
      setTimeout(() => { del.classList.remove("confirm"); del.textContent = "Delete"; }, 3000);
      return;
    }
    doc.entries.splice(i, 1);
    deleted += 1;
    dirty = true;
    render();
    scheduleSave(0);
  };
  meta.append(h, del);
  const body = document.createElement("div");
  body.className = "body";
  body.contentEditable = "plaintext-only";
  body.spellcheck = true;
  body.textContent = e.body;
  body.oninput = () => {
    const text = body.innerText;
    if (text.trim() === doc.entries[i].body.trim()) return; // nothing really changed
    doc.entries[i].body = text;
    dirty = true;
    scheduleSave();
  };
  body.onblur = async () => {
    await flushSave();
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

function scheduleSave(delay = 800) {
  clearTimeout(saveTimer);
  saveTimer = setTimeout(save, delay);
  els.status.textContent = "Editing...";
}

async function flushSave() {
  if (saveTimer) {
    clearTimeout(saveTimer);
    await save();
  }
}

async function save() {
  saveTimer = null;
  // Only ever write after a real edit, delete or typed entry.
  if (!current || !doc || !dirty) { showStatus(); return; }
  const text = serialize(doc);
  try {
    const r = await invoke("save_day", { date: current, text, base, deleted });
    dirty = false;
    deleted = 0;
    base = r.text;
    if (r.text !== text) {
      // A new capture arrived while you were editing; it was kept.
      const before = doc.entries.length;
      doc = parse(r.text);
      if (editing()) staleFrom = staleFrom < 0 ? before : staleFrom;
      else render({ freshFrom: before });
    }
    els.status.textContent = "Saved";
    setTimeout(showStatus, 1500);
    loadDays();
  } catch (err) {
    // The file is left untouched; reload it so what you see matches the disk.
    els.status.textContent = String(err);
    dirty = false;
    deleted = 0;
    const r = await invoke("read_day", { date: current });
    base = r.text;
    doc = parse(base);
    if (!editing()) render();
  }
}

async function reloadFromDisk() {
  reloadWanted = false;
  if (!current) return;
  const before = doc ? doc.entries.length : 0;
  const r = await invoke("read_day", { date: current });
  if (r.text === base || dirty) return;
  base = r.text;
  doc = parse(base);
  render({ scrollEnd: true, freshFrom: before });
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
    await loadDays();
    if (els.search.value && days.length && !days.some((d) => d.date === current)) {
      await openDay(days[0].date);
    }
    highlight();
  }, 200);
};

// ---------------------------------------------------------------- status

function showStatus(s = lastStatus) {
  lastStatus = s;
  els.record.textContent = s.recording ? "■ Stop dictation" : "● Start dictation";
  els.record.classList.toggle("recording", s.recording);
  if (saveTimer) return;
  if (s.recording) els.status.textContent = "Recording...";
  else if (s.pending) els.status.textContent = "Transcribing...";
  else els.status.textContent = s.model || "";
}

els.record.onclick = () => invoke("toggle_recording");
els.folder.onclick = () => invoke("open_folder");
els.write.onclick = async () => {
  if (current !== today()) await openDay(today());
  if (!doc.preamble.trim()) doc.preamble = `# ${dayTitle(current)}\n\n`;
  doc.entries.push({ heading: `${clockNow()} · typed`, body: "" });
  dirty = true;
  render({ scrollEnd: true });
  const bodies = els.entries.querySelectorAll(".body");
  bodies[bodies.length - 1]?.focus();
};
document.addEventListener("keydown", (e) => {
  if (e.ctrlKey && e.key.toLowerCase() === "f") { e.preventDefault(); els.search.focus(); }
  if (e.ctrlKey && e.key.toLowerCase() === "s") { e.preventDefault(); flushSave(); }
});

listen("status", (e) => showStatus(e.payload));
listen("journal-changed", async (e) => {
  const date = e.payload;
  await loadDays();
  if (current !== date && current === null) return openDay(date, { scrollEnd: true });
  if (current !== date) {
    // First capture of a new day: follow it if you were looking at yesterday's.
    if (date === today() && !editing()) openDay(date, { scrollEnd: true });
    return;
  }
  if (editing() || saveTimer) reloadWanted = true;
  else reloadFromDisk();
});

// ---------------------------------------------------------------- start

(async () => {
  const s = await invoke("status");
  if (s.toggle_hotkey) $("hk-toggle").textContent = s.toggle_hotkey;
  if (s.hold_hotkey) $("hk-hold").textContent = s.hold_hotkey;
  showStatus(s);
  await loadDays();
  const start = days.find((d) => d.date === today()) ? today() : days[0]?.date || today();
  await openDay(start, { scrollEnd: true });
})();
