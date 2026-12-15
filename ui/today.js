let todaySave = null;
let saveTodayDraft;

// The draft stays in the workspace while switching views or folding the editor.
(() => {
  const editor = $("today-editor");
  const note = $("today-note");
  const write = $("today-write");
  const save = editor.querySelector("button");
  const status = $("note-status");

  function update() {
    write.querySelector("span").textContent = !editor.hidden ? "Close" : note.value.trim() ? "Resume draft" : "Write";
    write.setAttribute("aria-expanded", String(!editor.hidden));
    save.disabled = !note.value.trim() || note.readOnly;
  }

  function toggle() {
    editor.hidden = !editor.hidden;
    update();
    if (activeView === "today") (editor.hidden ? write : note).focus();
  }

  write.onclick = toggle;
  note.oninput = () => {
    status.classList.remove("error");
    status.textContent = "Ctrl + Enter to save";
    update();
  };
  editor.onkeydown = event => {
    if (event.isComposing) return;
    if (event.key === "Escape") {
      event.preventDefault();
      write.click();
    } else if (event.ctrlKey && !event.altKey && (event.key === "Enter" || event.key.toLowerCase() === "s")) {
      event.preventDefault();
      if (!save.disabled && !event.repeat) editor.requestSubmit();
    }
  };
  saveTodayDraft = () => {
    if (todaySave) return todaySave;
    if (!note.value.trim()) return Promise.resolve(true);
    todaySave = saveDraft().finally(() => { todaySave = null; });
    return todaySave;
  };

  async function saveDraft() {
    if (activeView === "today" && !editor.hidden && !shutdownLocked) note.focus();
    note.readOnly = save.disabled = write.disabled = true;
    status.classList.remove("error");
    status.textContent = "Saving…";
    try {
      await invoke("save_quick_capture", { text: note.value.trim() });
      note.value = "";
      status.textContent = "Ctrl + Enter to save";
      // The journal-changed listener refreshes recent entries after the write.
      editor.hidden = true;
      return true;
    } catch (error) {
      status.textContent = String(error);
      status.classList.add("error");
      return false;
    } finally {
      note.readOnly = write.disabled = false;
      update();
      if (activeView === "today" && (document.activeElement === document.body || editor.contains(document.activeElement))) {
        (editor.hidden ? write : note).focus();
      }
    }
  }

  editor.onsubmit = event => {
    event.preventDefault();
    if (!save.disabled) saveTodayDraft();
  };

  installShutdown({
    label: "main",
    wait: () => Promise.all([pendingSave, todaySave]),
    drafts: () => [dirty && "Journal edits", note.value.trim() && "Today draft"].filter(Boolean),
    save: async () => {
      if (!await flushSave(true)) throw Error($("journal-status").textContent);
      if (!await saveTodayDraft()) throw Error(status.textContent);
    },
    report: error => {
      if (activeView === "settings") settingsMessage(String(error), true);
      else taskError(String(error));
    },
  });
})();
