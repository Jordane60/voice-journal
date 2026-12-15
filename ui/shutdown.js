let shutdownLocked = false;

function installShutdown({ label, wait, drafts, save, report }) {
  const { invoke } = window.__TAURI__.core;
  const dialog = document.getElementById("shutdown-dialog");
  const heading = dialog.querySelector("h2");
  const description = dialog.querySelector(".shutdown-drafts");
  const status = dialog.querySelector(".shutdown-status");
  const [cancel, discard, saveButton] = dialog.querySelectorAll("button");
  let activeId = null;
  let requestVersion = 0;
  let busy = false;

  function updateBusy(value) {
    busy = value;
    cancel.disabled = discard.disabled = saveButton.disabled = value;
  }

  function unlock() {
    shutdownLocked = false;
    activeId = null;
    if (dialog.open) dialog.close();
  }

  async function answer(proceed, saveFirst = false) {
    if (busy || activeId === null) return;
    const id = activeId;
    updateBusy(true);
    status.textContent = saveFirst ? "Saving…" : "";
    if (saveFirst) {
      try {
        await save();
      } catch (error) {
        description.textContent = drafts().join(" and ");
        status.textContent = String(error);
        updateBusy(false);
        saveButton.focus();
        return;
      }
    }
    try {
      status.textContent = proceed ? "Waiting for the app to close…" : "";
      await invoke("answer_shutdown", { id, proceed });
    } catch (error) {
      unlock();
      report(error);
    }
  }

  cancel.onclick = () => answer(false);
  discard.onclick = () => answer(true);
  saveButton.onclick = () => answer(true, true);
  dialog.oncancel = event => {
    event.preventDefault();
    if (!busy) cancel.click();
  };

  async function refreshShutdown() {
    const version = ++requestVersion;
    try {
      const request = await invoke("shutdown_request");
      if (version !== requestVersion) return;
      if (!request) {
        unlock();
        return;
      }
      if (request.target !== label || activeId === request.id) return;
      activeId = request.id;
      shutdownLocked = true;
      heading.textContent = request.restart ? "Restart Voice Journal?" : "Quit Voice Journal?";
      description.textContent = "";
      status.textContent = "";
      updateBusy(true);
      // Freeze this window even if it turns out to have nothing to save.
      dialog.showModal();
      await wait();
      const items = drafts();
      updateBusy(false);
      if (!items.length) {
        await answer(true);
        return;
      }
      description.textContent = items.join(" and ");
      await invoke("show_shutdown_prompt", { id: request.id });
      cancel.focus();
    } catch (error) {
      if (activeId !== null) {
        updateBusy(false);
        await answer(false);
      }
      report(error);
    }
  }

  window.__TAURI__.event.listen("shutdown-changed", refreshShutdown).then(refreshShutdown).catch(report);
  if (label === "main") {
    window.__TAURI__.event.listen("shutdown-error", event => report(event.payload)).catch(report);
  }
}
