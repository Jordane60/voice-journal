const settingsForm = $("settings-form");
const micSelect = $("settings-mic");
const settingFields = ["journal_folder", "microphone", "toggle_hotkey", "hold_hotkey", "quick_hotkey", "journal_hotkey", "capture_rules"];
let settingsState = null;
let microphones = [];
let micSample = null;
let micPlayback = null;
let micGeneration = 0;
let micBusy = false;

function readRules() {
  const phrases = id => $(id).value.split(",").map(value => value.trim()).filter(Boolean);
  return {
    mode: settingsForm.elements.detection.value,
    tasks: phrases("task-phrases"),
    reminders: phrases("reminder-phrases"),
  };
}

let previewRequest = 0;
$("voice-rules").oninput = () => {
  previewRequest++;
  $("try-result").textContent = "";
};
$("try-button").onclick = async () => {
  const request = ++previewRequest;
  const result = $("try-result");
  const text = $("try-text").value.trim();
  result.classList.remove("error");
  if (!text) {
    result.textContent = "Type an example first.";
    $("try-text").focus();
    return;
  }
  try {
    const items = await invoke("preview_capture", { text, rules: readRules() });
    if (request === previewRequest) result.textContent = items.join("\n") || "Journal entry only";
  } catch (error) {
    if (request !== previewRequest) return;
    result.classList.add("error");
    result.textContent = String(error);
  }
};
$("try-text").onkeydown = event => {
  if (event.key === "Enter") {
    event.preventDefault();
    $("try-button").click();
  }
};

function readControls() {
  return {
    capture_rules: readRules(),
    journal_folder: $("settings-folder").value.trim(),
    microphone: micSelect.value || null,
    toggle_hotkey: $("settings-toggle").value.trim(),
    hold_hotkey: $("settings-hold").value.trim(),
    quick_hotkey: $("settings-quick").value.trim(),
    journal_hotkey: $("settings-journal").value.trim(),
  };
}

function fillMicOptions(selection) {
  const choices = microphones.length ? microphones : [{ value: "", label: "System default" }];
  micSelect.replaceChildren(...choices.map((mic) => new Option(mic.label, mic.value)));
  if (selection && !choices.some((mic) => mic.value === selection)) {
    micSelect.add(new Option(selection, selection));
  }
  micSelect.value = selection || "";
}

function renderSettings(state) {
  settingsState = state;
  const { saved } = state;
  $("settings-folder").value = saved.journal_folder;
  $("settings-toggle").value = saved.toggle_hotkey;
  $("settings-hold").value = saved.hold_hotkey;
  $("settings-quick").value = saved.quick_hotkey;
  $("settings-journal").value = saved.journal_hotkey;
  settingsForm.elements.detection.value = saved.capture_rules.mode;
  $("task-phrases").value = saved.capture_rules.tasks.join(", ");
  $("reminder-phrases").value = saved.capture_rules.reminders.join(", ");
  fillMicOptions(saved.microphone);
  $("active-folder").textContent = state.active_folder;
  $("active-mic").textContent = microphones.find((mic) => mic.value === (state.active_microphone || ""))?.label
    || state.active_microphone || "System default";
  $("active-keys").textContent = [state.active_toggle, state.active_hold, state.active_quick, state.active_journal].filter(Boolean).join(" / ") || "No shortcuts";
  $("active-model").textContent = state.model;
  $("restart-settings").hidden = !state.restart_needed;
  updateSettingsButtons();
  settingsMessage(state.restart_needed ? "Folder or shortcut changes are ready to apply on restart." : "");
}

function settingsMessage(text, failed = false) {
  const status = $("settings-status");
  status.textContent = text;
  status.classList.toggle("error", failed);
}

function updateSettingsButtons() {
  const controls = readControls();
  const changed = settingsState && settingFields.some(key => {
    const saved = settingsState.saved[key];
    if (key !== "capture_rules") return controls[key] !== saved;
    const rules = controls.capture_rules;
    return rules.mode !== saved.mode || rules.tasks.join(",") !== saved.tasks.join(",")
      || rules.reminders.join(",") !== saved.reminders.join(",");
  });
  $("save-settings").disabled = !changed;
  $("restart-settings").disabled = Boolean(changed);
}

async function refreshMics() {
  const button = $("refresh-mics");
  button.disabled = true;
  try {
    microphones = await invoke("list_microphones");
    return true;
  } catch (error) {
    settingsMessage(String(error), true);
    return false;
  } finally {
    button.disabled = false;
  }
}

async function loadSettings() {
  if (settingsState) return;
  try {
    const state = await invoke("settings_state");
    renderSettings(state);
    if (await refreshMics()) {
      fillMicOptions(micSelect.value);
      $("active-mic").textContent = microphones.find((mic) => mic.value === (state.active_microphone || ""))?.label
        || state.active_microphone || "System default";
    }
  } catch (error) {
    settingsMessage(String(error), true);
  }
}

function clearMic() {
  if (micPlayback) {
    micPlayback.close().catch(console.error);
    micPlayback = null;
  }
  micSample = null;
  $("play-mic").disabled = true;
  $("clear-mic").disabled = true;
  $("mic-peak").hidden = true;
  $("mic-status").textContent = "The 4-second sample stays in memory.";
}

function leaveSettings() {
  micGeneration++;
  clearMic();
}

$("browse-folder").onclick = async () => {
  try {
    const folder = await invoke("pick_journal_folder");
    if (folder) $("settings-folder").value = folder;
    updateSettingsButtons();
  } catch (error) {
    settingsMessage(String(error), true);
  }
};

$("refresh-mics").onclick = async () => {
  if (await refreshMics()) fillMicOptions(micSelect.value);
};
micSelect.onchange = () => {
  micGeneration++;
  clearMic();
};
settingsForm.oninput = updateSettingsButtons;
settingsForm.onchange = updateSettingsButtons;
settingsForm.onsubmit = async (event) => {
  event.preventDefault();
  $("save-settings").disabled = true;
  try {
    const state = await invoke("save_settings", { controls: readControls() });
    renderSettings(state);
    if (!state.restart_needed) settingsMessage("Settings saved. Voice changes apply to your next capture.");
  } catch (error) {
    settingsMessage(String(error), true);
    updateSettingsButtons();
  }
};

$("restart-settings").onclick = async () => {
  if (!await flushSave()) {
    settingsMessage("Resolve the unsaved journal edit before restarting.", true);
    return;
  }
  try {
    await invoke("restart_settings");
  } catch (error) {
    settingsMessage(String(error), true);
  }
};

$("test-mic").onclick = async () => {
  if (micBusy) return;
  clearMic();
  const generation = ++micGeneration;
  const status = $("mic-status");
  micBusy = true;
  $("test-mic").disabled = true;
  status.textContent = "Recording for 4 seconds…";
  try {
    const sample = await invoke("test_microphone", { device: micSelect.value || null });
    if (generation !== micGeneration) return;
    micSample = sample;
    $("play-mic").disabled = false;
    $("clear-mic").disabled = false;
    const peak = $("mic-peak");
    peak.hidden = false;
    peak.value = sample.peak;
    status.textContent = sample.peak < 0.025 ? "Very quiet input. Try speaking closer and test again." : "Sample ready to play.";
  } catch (error) {
    if (generation === micGeneration) status.textContent = String(error);
  } finally {
    micBusy = false;
    $("test-mic").disabled = false;
  }
};

$("play-mic").onclick = async () => {
  if (!micSample || micPlayback) return;
  const sample = micSample;
  const context = new AudioContext();
  micPlayback = context;
  try {
    await context.resume();
    if (micPlayback !== context) return;
    const buffer = context.createBuffer(1, sample.samples.length, sample.rate);
    buffer.copyToChannel(Float32Array.from(sample.samples), 0);
    const source = context.createBufferSource();
    source.buffer = buffer;
    source.connect(context.destination);
    source.onended = () => {
      if (micPlayback === context) micPlayback = null;
      context.close().catch(console.error);
    };
    source.start();
  } catch (error) {
    if (micPlayback === context) micPlayback = null;
    if (context.state !== "closed") await context.close();
    $("mic-status").textContent = String(error);
  }
};
$("clear-mic").onclick = clearMic;

$("test-reminder").onclick = async () => {
  const status = $("test-reminder-status");
  try {
    await invoke("test_reminder");
    status.textContent = "Test reminder requested. It does not add a task.";
  } catch (error) {
    status.textContent = String(error);
  }
};
