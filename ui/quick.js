const { core, event: events, window: windows } = window.__TAURI__;
const current = windows.getCurrentWindow();
const note = document.getElementById("note");
const save = document.getElementById("save");
const hide = document.getElementById("hide");
const message = document.getElementById("message");
const hint = message.textContent;

function update() {
  message.classList.remove("error");
  message.textContent = hint;
  save.disabled = !note.value.trim();
}

function fail(error) {
  message.classList.add("error");
  message.textContent = String(error);
  note.focus();
}

async function submit() {
  if (save.disabled || note.readOnly) return;
  note.readOnly = save.disabled = hide.disabled = true;
  message.classList.remove("error");
  message.textContent = "Saving…";
  try {
    await core.invoke("save_quick_capture", { text: note.value.trim() });
    note.value = "";
    update();
    await current.hide();
  } catch (error) {
    save.disabled = !note.value.trim();
    fail(error);
  } finally {
    note.readOnly = hide.disabled = false;
  }
}

note.oninput = update;
hide.onclick = () => current.hide().catch(fail);
save.onclick = submit;
document.addEventListener("keydown", event => {
  if (event.isComposing || event.keyCode === 229) return;
  if (event.key === "Escape") {
    event.preventDefault();
    hide.click();
  } else if (event.target === note && event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    if (!event.repeat) submit();
  }
});
events.listen("quick-focus", () => note.focus());
window.addEventListener("focus", () => note.focus());
note.focus();
