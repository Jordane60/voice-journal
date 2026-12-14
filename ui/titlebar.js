(() => {
  const tauriWindow = window.__TAURI__.window;
  if (!navigator.userAgent.includes("Windows") || !tauriWindow) return;

  const current = tauriWindow.getCurrentWindow();
  const titlebar = document.getElementById("window-titlebar");
  const maximize = document.getElementById("window-maximize");
  let queued = false;

  async function syncMaximized() {
    const maximized = await current.isMaximized();
    maximize.classList.toggle("is-maximized", maximized);
    const label = maximized ? "Restore" : "Maximize";
    maximize.setAttribute("aria-label", label);
    maximize.title = label;
  }

  document.getElementById("window-minimize").onclick = () => current.minimize().catch(console.error);
  maximize.onclick = () => current.toggleMaximize().then(syncMaximized).catch(console.error);
  document.getElementById("window-close").onclick = () => current.close().catch(console.error);
  current.onResized(() => {
    if (queued) return;
    queued = true;
    requestAnimationFrame(() => {
      queued = false;
      syncMaximized().catch(console.error);
    });
  }).catch(console.error);

  titlebar.hidden = false;
  syncMaximized().catch(console.error);
})();
