import assert from "node:assert/strict";
import { mkdir, readdir } from "node:fs/promises";
import { resolve } from "node:path";
import { chromium } from "playwright-core";

const output = "src-tauri/target/ui-preview";
await mkdir(output, { recursive: true });
const assets = new Set(await readdir("ui"));
const browser = await chromium.launch({ channel: process.env.VJ_BROWSER || "msedge" });
const page = await browser.newPage({ locale: "en-US", timezoneId: "America/New_York" });
const errors = [];
page.setDefaultTimeout(6000);
page.on("pageerror", error => errors.push(error.message));
page.on("console", message => {
  if (message.type() === "error") errors.push(message.text());
});

// Only serve UI assets to the isolated browser. No server or native app.
await page.route("**/*", async route => {
  const url = new URL(route.request().url());
  const file = url.pathname.slice(1);
  if (url.origin !== "https://journal.test" || !assets.has(file)) {
    errors.push("Unexpected request " + url.href);
    return route.abort();
  }
  return route.fulfill({ path: resolve("ui", file) });
});
await page.clock.setFixedTime(new Date("2026-12-14T10:10:00-05:00"));
await page.addInitScript(() => {
  const date = "2026-12-14";
  const text = [
    "## 9:14 AM · quick note · 4s",
    "Take a walk by the river. The footbridge is open again and the light is lovely in the mornings.",
    "## 10:02 AM · typed",
    "I found a quiet place under the willow to sketch the boats. Next time I’ll bring the little watercolor set.",
  ].join("\n");
  const status = { recording: false, toggle_hotkey: "Ctrl+Alt+J", hold_hotkey: "Ctrl+Alt+K" };
  const tasks = [
    { id: 1, completed: false, title: "Return library books", due: date + "T09:00:00-05:00" },
    { id: 2, completed: false, title: "Walk the dog", due: date + "T17:30:00-05:00", repeat: "daily" },
    { id: 3, completed: false, title: "Buy a sketchbook" },
  ];
  if (location.search === "?many") {
    const sample = tasks[2];
    tasks.length = 0;
    for (let id = 1; id <= 12; id++) tasks.push({ ...sample, id, needs_review: true });
  }
  const data = {
    status, task_workspace: { tasks, changes: [] }, list_days: [{ date, label: "Today" }],
    read_day: { text }, recent_days: [{ date, text }], take_workspace_view: null,
    due_reminders: [tasks[0]], tray_startup: false, fit_tray_menu: null,
    recording_elapsed: 3, overlay_current: { kind: "rec", title: "Dictating", hint: "Ctrl+Alt+J again to stop" },
    list_microphones: [], settings_state: {
      saved: { ...status, microphone: null, journal_folder: "D:/Example",
        capture_rules: { mode: "keyword", tasks: ["Task"], reminders: ["Remind me"] } },
      active_folder: "D:/Example", active_toggle: status.toggle_hotkey, active_hold: status.hold_hotkey,
    },
    search_workspace: { hits: [
      { kind: "journal", date, excerpt: "Walk by the river" }, { kind: "task", ...tasks[1] },
    ] },
  };
  window.events = {};
  window.__TAURI__ = {
    window: { getCurrentWindow: () => ({ onResized: async () => {}, isMaximized: async () => false }) },
    event: { listen: async (key, handler) => { window.events[key] = handler; } },
    core: { invoke: async name => {
      if (!Object.hasOwn(data, name)) throw new Error("Missing fixture for " + name);
      return structuredClone(data[name]);
    } },
  };
});

async function open(name, width, height) {
  await page.setViewportSize({ width, height });
  await page.goto("https://journal.test/" + name + ".html");
}

async function snapshot(name) {
  const overflow = await page.evaluate(() => [...document.querySelectorAll("body, main, .view, .scroll-content, .sidebar, .task-row, .settings-card, .reminder-actions, .tray-actions, .capture-pill")]
    .filter(el => el.clientWidth && el.scrollWidth > el.clientWidth + 1)
    .map(el => el.id || el.className || el.tagName));
  await page.screenshot({ path: output + "/" + name + ".png", animations: "disabled", omitBackground: true });
  assert.deepEqual(overflow, [], name + " overflows horizontally: " + overflow.join(", "));
  assert.deepEqual(errors, []);
}

try {
  for (const [width, height] of [[1080, 740], [700, 420]]) {
    await open("index", width, height);
    await page.waitForSelector("#overdue-list .task-row");
    await page.waitForSelector("#today-list .task-row");
    await snapshot("today-" + width);
    for (const selector of [".recent-capture", "#today-list .task-meta"]) {
      const box = await page.locator(selector).first().boundingBox();
      assert.ok(box && box.y + box.height <= height, selector + " is below the fold");
    }
    assert.equal(await page.getByRole("button", { name: /^Journal$/ }).count(), 1);
    for (const view of ["journal", "tasks", "review", "settings"]) {
      await page.click("#" + view + "-nav");
      if (view === "journal") await page.waitForSelector(".entry");
      if (view === "tasks") assert.equal(await page.locator("#task-list .task-row").count(), 3);
      if (view === "settings") {
        assert.equal(await page.inputValue("#settings-folder"), "D:/Example");
        assert.equal(await page.locator("#save-settings").evaluate(el => el.form?.id), "settings-form");
        const scroll = await page.locator("#settings-view .scroll-content").boundingBox();
        const footer = await page.locator(".settings-footer").boundingBox();
        assert.ok(scroll.y + scroll.height <= footer.y + 1, "Settings footer overlaps content");
      }
      await snapshot(view + "-" + width);
    }
    await page.mouse.move(0, 0);
    await page.keyboard.press("Control+k");
    await page.fill("#workspace-query", "walk");
    await page.waitForSelector("#workspace-hit-0[aria-selected=true]");
    await page.keyboard.press("ArrowDown");
    assert.equal(await page.getAttribute("#workspace-hit-1", "aria-selected"), "true");
    await snapshot("search-" + width);
    await page.click("#close-search");
    await page.waitForSelector("#workspace-search", { state: "hidden" });
  }

  await open("index", 880, 520);
  await page.waitForSelector(".recent-capture");
  for (const width of [880, 881]) {
    await page.setViewportSize({ width, height: 520 });
    assert.equal(await page.locator(".recent-capture").first().evaluate(el =>
      getComputedStyle(el).webkitLineClamp), "3");
    await snapshot("today-breakpoint-" + width);
  }
  await page.setViewportSize({ width: 700, height: 420 });
  await page.goto("https://journal.test/index.html?many");
  await page.waitForSelector("#tasks-count.large");
  for (const name of ["Tasks · 12 open", "Review · 12 pending"]) {
    assert.equal(await page.getByRole("button", { name, exact: true }).count(), 1);
  }
  await open("index", 1280, 420);
  await page.waitForSelector("#today-list .task-row");
  await snapshot("today-wide-short");
  const scene = await page.locator(".horizon").boundingBox();
  assert.ok(scene.width <= scene.height * 4.4, "Short window crops the sky");

  await open("reminder", 364, 204);
  await page.waitForSelector("#complete-reminder:enabled");
  assert.equal(await page.textContent("#reminder-title"), "Return library books");
  await snapshot("reminder");

  await open("overlay", 376, 62);
  await page.waitForSelector(".capture-pill.rec");
  await page.evaluate(() => {
    for (let i = 0; i < 28; i++) window.events.level({ payload: .06 * Math.sin(i / 3) ** 2 });
  });
  await page.waitForSelector(".bars:not(.quiet)");
  await snapshot("recording");
  await page.emulateMedia({ reducedMotion: "reduce" });
  assert.equal(await page.isVisible(".bars"), false);

  await open("tray", 284, 430);
  await page.waitForSelector("#tray-record");
  await page.keyboard.press("ArrowDown");
  assert.equal(await page.evaluate(() => document.activeElement.dataset.action), "today");
  const menuHeight = await page.locator(".tray-panel").evaluate(el => Math.ceil(el.getBoundingClientRect().height) + 6);
  assert.ok(menuHeight <= 430);
  await page.setViewportSize({ width: 284, height: menuHeight });
  await snapshot("tray");
  console.log("UI checks passed. Screenshots in " + output);
} catch (error) {
  await page.screenshot({ path: output + "/failure.png" }).catch(() => {});
  console.error(errors);
  throw error;
} finally {
  await browser.close();
}
