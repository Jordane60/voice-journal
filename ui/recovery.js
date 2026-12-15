// Keep expanded cards and unsaved corrections alive across task refreshes.
const recordings = new Map();
let recoveryRequest = 0;
let backupRequest = 0;
const failedBackups = new Map();
const recoveryCount = () => recordings.size;
const failedBackupCount = () => failedBackups.size;
function pauseRecording() {
  for (const { audio } of recordings.values()) audio.pause();
}
document.addEventListener("visibilitychange", () => {
  if (document.hidden) pauseRecording();
});

function showBackupWarning(atRisk) {
  $("backup-warning").hidden = !atRisk;
}

$("open-backup-review").onclick = () => {
  setView("review");
  $("review-title").focus();
};

async function refreshFailedBackups() {
  const request = ++backupRequest;
  try {
    const items = await invoke("unsaved_recordings");
    if (request !== backupRequest) return;
    showBackupWarning(items.length > 0);
    if (items.length) $("review-empty").hidden = true;
    for (const [name, item] of failedBackups) {
      if (items.some(recording => recording.name === name)) continue;
      const focused = item.card.contains(document.activeElement);
      item.card.remove();
      failedBackups.delete(name);
      if (focused) $("review-title").focus();
    }
    for (const { name, error } of items) {
      if (!failedBackups.has(name)) failedBackups.set(name, backupCard(name));
      failedBackups.get(name).error.textContent = error;
    }
  } catch (error) {
    if (request === backupRequest) $("recovery-notice").textContent = String(error);
  }
}

function recordingDate(name) {
  return new Date(name.slice(0, 10) + "T" + name.slice(11, 19).replaceAll("-", ":"))
    .toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
}

function backupCard(name) {
  const card = document.createElement("section");
  card.className = "backup-card";
  const title = document.createElement("h2");
  title.textContent = "Unsaved audio · " + recordingDate(name);
  const error = document.createElement("p");
  error.className = "error";
  error.setAttribute("role", "status");
  const actions = document.createElement("div");
  actions.className = "recovery-tools";
  const buttons = [
    makeButton("Retry backup", () => resolve("retry"), "primary"),
    makeButton("Save WAV as…", () => resolve("export")),
    makeButton("Discard audio", () => {
      if (window.confirm("Discard this unsaved recording from memory?")) resolve("discard");
    }),
  ];
  async function resolve(action) {
    buttons.forEach(button => { button.disabled = true; });
    try {
      if (await invoke("resolve_unsaved_recording", { name, action })) {
        $("recovery-notice").textContent = {
          retry: "Backup saved. The recording is available in Review.",
          export: "Recording exported.", discard: "Recording discarded.",
        }[action];
        await refreshTasks();
        if (!card.isConnected && activeView === "review") $("review-title").focus();
      }
    } catch (message) {
      error.textContent = message?.message || String(message);
    } finally {
      buttons.forEach(button => { button.disabled = false; });
    }
  }
  actions.append(...buttons);
  card.append(title, error, actions);
  $("failed-backups").append(card);
  return { card, error };
}

async function refreshRecoveries() {
  const request = ++recoveryRequest;
  try {
    const names = await invoke("recoveries");
    if (request !== recoveryRequest) return;
    $("recovery-error").textContent = "";
    for (const [name, { card, audio }] of recordings) {
      if (names.includes(name)) continue;
      audio.pause();
      if (audio.src) URL.revokeObjectURL(audio.src);
      card.remove();
      recordings.delete(name);
    }
    for (const name of names.slice().reverse()) {
      if (recordings.has(name)) continue;
      const item = recordingCard(name);
      recordings.set(name, item);
      $("recovery-list").prepend(item.card);
    }
  } catch (error) {
    if (request === recoveryRequest) $("recovery-error").textContent = String(error);
  }
}

function recordingCard(name) {
  const card = $("recovery-template").content.firstElementChild.cloneNode(true);
  const part = key => card.querySelector(".recovery-" + key);
  part("date").textContent = recordingDate(name);
  const audio = new Audio();
  const play = part("play"), seek = part("seek"), status = part("status");
  const clock = n => Math.floor(n / 60) + ":" + String(Math.floor(n % 60)).padStart(2, "0");
  audio.onloadedmetadata = () => {
    seek.max = audio.duration;
    seek.disabled = false;
    audio.ontimeupdate();
  };
  audio.ontimeupdate = () => {
    seek.value = audio.currentTime;
    part("clock").textContent = clock(audio.currentTime) + " / " + clock(audio.duration || 0);
  };
  seek.oninput = () => { audio.currentTime = Number(seek.value); };
  audio.onpause = () => { play.textContent = "Play"; };
  audio.onplay = () => { play.textContent = "Pause"; };
  card.ontoggle = () => { if (!card.open) audio.pause(); };
  play.onclick = async () => {
    if (!audio.paused) return audio.pause();
    play.disabled = true;
    try {
      if (!audio.src) {
        const data = await invoke("recording_bytes", { name });
        if (!card.isConnected) return;
        audio.src = URL.createObjectURL(new Blob([data], { type: "audio/wav" }));
      }
      if (activeView !== "review" || !card.open || document.hidden) return;
      pauseRecording();
      await audio.play();
    } catch (error) {
      status.textContent = String(error);
    } finally {
      play.disabled = false;
    }
  };

  const retry = part("retry"), save = part("save"), editor = part("editor");
  function busy(value) {
    editor.readOnly = value;
    retry.disabled = value || !!editor.value.trim();
    save.disabled = value || !editor.value.trim();
  }
  editor.oninput = () => busy(false);
  retry.onclick = async () => {
    busy(true);
    status.textContent = "Transcribing locally…";
    try {
      editor.value = await invoke("retry_recording", { name });
      status.textContent = editor.value.trim() ? "Check the transcript before saving." : "No speech detected.";
    } catch (error) {
      status.textContent = String(error);
    } finally {
      busy(false);
    }
  };
  save.onclick = async () => {
    busy(true);
    audio.pause();
    try {
      if (!await flushSave()) throw Error("Resolve unsaved journal edits first.");
      const day = await invoke("save_recovered", { name, text: editor.value });
      $("recovery-notice").textContent = "Saved to " + dayTitle(day) + ". Audio archived.";
      await refreshTasks();
    } catch (error) {
      status.textContent = String(error);
      busy(false);
    }
  };
  return { card, audio };
}
