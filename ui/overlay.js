const { invoke } = window.__TAURI__.core;
const { listen } = window.__TAURI__.event;

const pill = document.getElementById("pill");
const title = document.getElementById("title");
const hint = document.getElementById("hint");
const timer = document.getElementById("timer");
const bars = [...document.querySelectorAll(".bars i")];
let startedAt = 0;
let tick = null;

function fmt(secs) {
  const s = Math.floor(secs);
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

async function show(msg) {
  if (!msg || !msg.kind) return;
  pill.className = "pill " + (msg.kind === "done" && !msg.ok ? "fail" : msg.kind);
  title.textContent = msg.title;
  hint.textContent = msg.hint;
  clearInterval(tick);
  timer.textContent = "";
  if (msg.kind === "rec") {
    const elapsed = await invoke("recording_elapsed");
    startedAt = performance.now() - elapsed * 1000;
    const update = () => (timer.textContent = fmt((performance.now() - startedAt) / 1000));
    update();
    tick = setInterval(update, 250);
  }
}

let phase = 0;
listen("level", (e) => {
  const loud = Math.min(1, e.payload * 12);
  phase ^= 1;
  bars.forEach((b, i) => {
    const h = 2 + loud * (6 + i * 2) * (0.6 + 0.4 * ((i + phase) % 2));
    b.style.height = `${h}px`;
  });
});
listen("overlay", (e) => show(e.payload));
invoke("overlay_current").then(show);
