const { core, event: events, window: windows } = window.__TAURI__;
const current = windows.getCurrentWindow();
const note = document.getElementById("note");
const save = document.getElementById("save");
const hide = document.getElementById("hide");
const message = document.getElementById("message");
const hint = [...message.childNodes];
const count = document.getElementById("word-count");
let quickSave = null;

function focusNote() {
  document.getElementById("quick-date").textContent = new Date().toLocaleDateString(undefined, {
    weekday: "short", month: "short", day: "numeric",
  });
  if (!document.querySelector("dialog[open]")) note.focus();
}

function update() {
  message.classList.remove("error");
  if (!message.contains(hint[0])) message.replaceChildren(...hint);
  const words = note.value.match(/\S+/g)?.length || 0;
  count.textContent = words ? words + (words === 1 ? " word" : " words") : "";
  save.disabled = !note.value.trim();
}

function fail(error) {
  message.classList.add("error");
  message.textContent = String(error);
  note.focus();
}

function saveDraft(hideAfter = false) {
  if (quickSave) return quickSave;
  if (!note.value.trim()) return Promise.resolve(true);
  quickSave = writeDraft(hideAfter).finally(() => { quickSave = null; });
  return quickSave;
}

async function writeDraft(hideAfter) {
  note.readOnly = save.disabled = hide.disabled = true;
  message.classList.remove("error");
  message.textContent = "Saving…";
  try {
    await core.invoke("save_quick_capture", { text: note.value.trim() });
    note.value = "";
    update();
    if (hideAfter && !document.querySelector("dialog[open]")) await current.hide();
    return true;
  } catch (error) {
    save.disabled = !note.value.trim();
    fail(error);
    return false;
  } finally {
    note.readOnly = hide.disabled = false;
  }
}

note.oninput = update;
hide.onclick = () => current.hide().catch(fail);
save.onclick = () => saveDraft(true);
document.addEventListener("keydown", event => {
  if (document.querySelector("dialog[open]")) return;
  if (event.isComposing || event.keyCode === 229) return;
  if (event.key === "Escape") {
    event.preventDefault();
    hide.click();
  } else if (event.target === note && event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    if (!event.repeat) saveDraft(true);
  }
});
events.listen("quick-focus", focusNote);
window.addEventListener("focus", focusNote);
focusNote();

installShutdown({
  label: "quick",
  wait: () => quickSave,
  drafts: () => note.value.trim() ? ["Quick capture draft"] : [],
  save: async () => {
    if (!await saveDraft()) throw Error(message.textContent);
  },
  report: fail,
});
