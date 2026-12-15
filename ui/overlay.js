const { invoke } = window.__TAURI__.core;
const { listen } = window.__TAURI__.event;

const pill = document.getElementById("pill");
const title = document.getElementById("title");
const hint = document.getElementById("hint");
const timer = document.getElementById("timer");
const action = document.getElementById("capture-action");
const waveform = document.querySelector(".bars");
const reduced = matchMedia("(prefers-reduced-motion: reduce)");
const bars = Array.from({ length: 28 }, (_, i) => {
  const bar = document.createElement("i");
  bar.style.animationDelay = (-1.4 + i * .05) + "s";
  waveform.append(bar);
  return bar;
});
const levels = new Float32Array(bars.length);
function resetMeter() {
  levels.fill(0);
  waveform.classList.add("quiet");
  for (const bar of bars) bar.style.removeProperty("--level");
}
reduced.addEventListener("change", resetMeter);
let startedAt = 0;
let tick = null;
let updateVersion = 0;
let currentMessage = null;

function fmt(secs) {
  const s = Math.floor(secs);
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

async function show(msg) {
  if (!msg?.kind || msg.generation < currentMessage?.generation) return;
  if (msg.kind !== currentMessage?.kind) resetMeter();
  const version = ++updateVersion;
  currentMessage = msg;
  pill.className = "capture-pill " + (msg.kind === "done" && !msg.ok ? "fail" : msg.kind);
  title.textContent = msg.title;
  title.title = msg.title;
  hint.textContent = msg.hint;
  hint.title = msg.hint;
  clearInterval(tick);
  tick = null;
  timer.textContent = "";
  action.hidden = !msg.action;
  action.textContent = msg.action?.label || "";
  action.disabled = false;
  if (msg.kind === "rec") {
    const elapsed = await invoke("recording_elapsed");
    if (version !== updateVersion) return;
    startedAt = performance.now() - elapsed * 1000;
    const update = () => (timer.textContent = fmt((performance.now() - startedAt) / 1000));
    update();
    tick = setInterval(update, 250);
  }
}

action.onclick = async () => {
  if (!currentMessage?.action) return;
  action.disabled = true;
  try {
    await invoke("open_capture_result", { generation: currentMessage.generation });
  } catch (error) {
    hint.textContent = String(error);
    action.disabled = false;
  }
};

// The recorder publishes RMS every 50 ms. Shift one sample per event, with
// immediate attack and a short release so syllables stay distinct.
listen("level", ({ payload }) => {
  if (currentMessage?.kind !== "rec" || reduced.matches) return;
  const level = Math.sqrt(Math.min(1, Math.max(0, payload - .003) * 9));
  levels.copyWithin(0, 1);
  levels[levels.length - 1] = Math.max(level, levels[levels.length - 1] * .62);
  waveform.classList.toggle("quiet", !levels.some(value => value > .04));
  bars.forEach((bar, i) => bar.style.setProperty("--level", (3 + 27 * levels[i]).toFixed(1) + "px"));
});
listen("overlay", (e) => show(e.payload));
invoke("overlay_current").then(show);
