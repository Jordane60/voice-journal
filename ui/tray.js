const { invoke } = window.__TAURI__.core;
const { listen } = window.__TAURI__.event;
const $ = (id) => document.getElementById(id);
const actions = [...$("tray-actions").querySelectorAll("button")];
const startup = actions.find((button) => button.dataset.action === "startup");
const error = $("tray-error");
let busy = false;
let fittedHeight = 0;

function fitMenu() {
  const panel = document.querySelector(".tray-panel");
  const height = Math.ceil(panel.getBoundingClientRect().height) + 6;
  if (height <= 6 || height === fittedHeight) return;
  fittedHeight = height;
  invoke("fit_tray_menu", { height }).catch(console.error);
}

function focusAction(index) {
  actions.forEach((button, i) => { button.tabIndex = i === index ? 0 : -1; });
  actions[index].focus();
}

function renderStatus(status) {
  const state = $("tray-status");
  state.dataset.state = status.audio_at_risk ? "warning" : status.recording ? "recording" : status.testing_mic || status.pending || status.model ? "busy" : "ready";
  state.textContent = status.audio_at_risk ? "Audio backup failed" :
    status.testing_mic ? "Testing microphone…" : status.recording ? "Recording" : status.pending ? "Transcribing…" : status.model || "Ready to record";
  state.title = state.textContent;
  $("tray-record").textContent = status.recording ? "Stop dictation" : "Start dictation";
  $("tray-record-icon").classList.toggle("recording", Boolean(status.recording));
  for (const [id, key] of [["tray-shortcut", status.toggle_hotkey], ["tray-journal", status.journal_hotkey], ["tray-quick", status.quick_hotkey]]) {
    const label = $(id);
    label.textContent = label.title = key || "";
    label.hidden = !key;
  }
}

function showError(message = "") {
  error.textContent = message;
  error.hidden = !message;
}

async function readStartup() {
  startup.setAttribute("aria-checked", String(await invoke("tray_startup")));
}

async function openMenu() {
  showError();
  document.body.dataset.navigation = "pointer";
  focusAction(0);
  try {
    await Promise.all([invoke("status").then(renderStatus), readStartup()]);
  } catch (message) {
    showError(String(message));
  }
  fitMenu();
}

async function act(action) {
  if (busy && action !== "close") return;
  busy = true;
  showError();
  try {
    await invoke("tray_action", { action });
    if (action === "startup") await readStartup();
  } catch (message) {
    showError(String(message));
  } finally {
    busy = false;
  }
}

actions.forEach((button, index) => {
  button.tabIndex = index === 0 ? 0 : -1;
  button.onclick = () => act(button.dataset.action);
  button.onfocus = () => actions.forEach((item) => { item.tabIndex = item === button ? 0 : -1; });
});

document.addEventListener("keydown", (event) => {
  const index = actions.indexOf(document.activeElement);
  const last = actions.length - 1;
  document.body.dataset.navigation = "keyboard";
  switch (event.key) {
    case "ArrowDown": focusAction(index < 0 ? 0 : (index + 1) % actions.length); break;
    case "ArrowUp": focusAction(index <= 0 ? last : index - 1); break;
    case "Home": focusAction(0); break;
    case "End": focusAction(last); break;
    case "Escape": act("close"); break;
    case "Tab": act("close"); break;
    default: return;
  }
  event.preventDefault();
});
document.addEventListener("pointermove", () => {
  document.body.dataset.navigation = "pointer";
});
document.addEventListener("contextmenu", (event) => event.preventDefault());

(async () => {
  if (window.ResizeObserver) new ResizeObserver(fitMenu).observe(document.querySelector(".tray-panel"));
  await listen("status", (event) => renderStatus(event.payload));
  await listen("tray-opened", openMenu);
  await openMenu();
})();
