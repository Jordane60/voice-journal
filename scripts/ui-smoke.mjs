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
  const status = { recording: false, toggle_hotkey: "Ctrl+Alt+J", hold_hotkey: "Ctrl+Alt+K", quick_hotkey: "Ctrl+Alt+N", journal_hotkey: "Ctrl+Alt+O" };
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
    recoveries: [], unsaved_recordings: [], pinned_entries: [], status, task_workspace: { tasks, changes: [] }, list_days: [{ date, label: "Today" }],
    read_day: { text }, recent_days: [{ date, text }], take_workspace_view: null,
    due_reminders: [tasks[0]], tray_startup: false, fit_tray_menu: null, shutdown_request: null,
    recording_elapsed: 3, overlay_current: { kind: "rec", title: "Dictating", hint: "Ctrl+Alt+J again to stop" },
    list_microphones: [], settings_state: {
      saved: { ...status, microphone: null, journal_folder: "D:/Example",
        capture_rules: { mode: "keyword", tasks: ["Task"], reminders: ["Remind me"] } },
      active_folder: "D:/Example", active_toggle: status.toggle_hotkey, active_hold: status.hold_hotkey,
      active_quick: status.quick_hotkey, active_journal: status.journal_hotkey,
    },
    search_workspace: { hits: [
      { kind: "journal", date, excerpt: "Walk by the river" }, { kind: "task", ...tasks[1] },
    ] },
  };
  window.calls = [];
  if (location.search === "?queue") {
    data.due_reminders = [{ ...tasks[0], deadline: date, repeat: "weekly",
      title: "Return the illustrated field guide and renew the library membership before the weekend" },
      { ...tasks[1], due: date + "T09:30:00-05:00" }];
  }
  if (location.search === "?test-reminder") {
    data.due_reminders.push({ id: 0, title: "Voice Journal reminder test", due: date + "T10:10:00-05:00" });
  }
  if (location.search === "?failures") {
    data.unsaved_recordings = [{ name: "2026-12-14_09-40-00_123456789.wav", error: "Access is denied." }];
    data.settings_state.restart_needed = true;
  }
  if (location.search === "?deadlines") {
    tasks[0].planned = date;
    tasks[0].deadline = "2026-12-15";
    tasks[2].planned = date;
    tasks[2].deadline = "2026-12-13";
    tasks.push({ id: 4, title: "Pick up the prints", due: date + "T09:15:00-05:00", deadline: "2026-12-13", completed: false });
    tasks.push({ id: 5, title: "Take out recycling", due: date + "T08:15:00-05:00", reminded: true, completed: false, planned: date });
  }
  if (location.search === "?planning") {
    data.recoveries = ["2026-12-13_09-42-17.wav"];
    // Two seconds of synthetic mono PCM to exercise playback without a microphone.
    const wav = new ArrayBuffer(64044);
    const header = new DataView(wav);
    for (const [offset, value] of [[0, "RIFF"], [8, "WAVEfmt "], [36, "data"]]) {
      new Uint8Array(wav, offset, value.length).set(new TextEncoder().encode(value));
    }
    for (const [offset, value] of [[4, 64036], [16, 16], [20, 65537], [24, 16000], [28, 32000], [32, 1048578], [40, 64000]]) {
      header.setUint32(offset, value, true);
    }
    data.recording_bytes = wav;
    data.retry_recording = "Bring a pencil for the walk.";
    tasks[0].deadline = "2026-12-12";
    tasks[2].deadline = "2026-12-18";
  }
  if (location.search === "?quiet") {
    tasks.length = 0;
    data.recent_days = data.list_days = [];
    data.read_day = { text: "" };
  }
  if (location.search === "?busy") {
    data.recent_days.push({ date: "2026-12-13", text: "## 3:20 PM · typed\nThe winter market opens on Saturday.\n## 3:40 PM · quick note · 5s\nPick up the prints from the framer." });
    tasks[2].planned = date;
    for (const [i, title] of ["Water the seedlings", "Pick up the prints", "Call the studio"].entries()) {
      tasks.push({ id: i + 4, completed: false, title, due: date + "T09:" + (10 + i) + ":00-05:00" });
    }
  }
  const archive = new Map();
  if (location.search === "?calendar") {
    archive.set(date, text);
    for (const day of ["2026-12-13", "2026-12-10", "2026-12-09", "2026-12-05", "2026-12-02",
      "2026-10-31", "2026-10-03", "2024-02-29"]) {
      archive.set(day, "## 8:15 AM · typed\n" + (day === "2024-02-29" ? "Leap day walk." : "Morning notes for " + day));
    }
  }
  window.events = {};
  window.__TAURI__ = {
    window: { getCurrentWindow: () => ({ hide: async () => window.calls.push({ name: "hide" }), onResized: async () => {}, isMaximized: async () => false }) },
    event: { listen: async (key, handler) => { window.events[key] = handler; } },
    core: { invoke: async (name, args) => {
      window.calls.push({ name, args });
      if (name === "save_day" && window.journalError) throw Error("This day changed on disk.");
      if (name === "shutdown_request") return window.shutdownRequest ?? null;
      if (name === "show_shutdown_prompt") return;
      if (name === "restart_settings") {
        window.shutdownRequest = { id: 1, target: "main", restart: true };
        return window.events["shutdown-changed"]();
      }
      if (name === "answer_shutdown") {
        window.shutdownRequest = null;
        return window.events["shutdown-changed"]();
      }
      if (name === "resolve_unsaved_recording") {
        if (args.action === "export") return false;
        if (!window.backupWritable) throw Error("Backup folder is still unavailable.");
        data.unsaved_recordings = [];
        data.recoveries = [args.name];
        return true;
      }
      if (name === "dismiss_reminder") {
        const task = tasks.find(t => t.id === args.id && t.due === args.due);
        if (task) task.reminded = true;
        data.due_reminders = data.due_reminders.filter(t => t.id !== args.id || t.due !== args.due);
        return;
      }
      if (name === "snooze_task") {
        const task = tasks.find(t => t.id === args.id);
        task.due = date + "T10:20:00-05:00";
        return;
      }
      if (archive.size) {
        if (name === "list_days") return [...archive].filter(([, body]) =>
          body.toLowerCase().includes(args.query.toLowerCase())).map(([key]) => ({
            date: key, label: key === date ? "Today" : key === "2026-12-13" ? "Yesterday" : key,
          }));
        if (name === "read_day") return { text: archive.get(args.date) };
        if (name === "save_day") {
          archive.set(args.date, args.text);
          return { text: args.text };
        }
      }
      if (name === "tray_action" || name === "open_capture_result") return;
      if (name === "save_quick_capture") {
        if (window.writeError) throw new Error("Cannot write to the journal folder.");
        data.read_day.text += "\n## 10:10 AM · typed\n" + args.text;
        data.recent_days = [{ date, text: data.read_day.text }];
        await window.events["journal-changed"]?.({ payload: date });
        return;
      }
      if (name === "take_workspace_view" && window.destination) return window.destination;
      if (name === "plan_task") {
        tasks.find(t => t.id === args.id).planned = args.add ? date : null;
        return;
      }
      if (name === "save_day") {
        data.pinned_entries = [{ date, index: 0, heading: text.split("\n")[0].slice(3), excerpt: text.split("\n")[1] }];
        return data.read_day = { text: args.text };
      }
      if (name === "move_overdue" || name === "save_task") return;
      if (name === "save_recovered") {
        data.recoveries = [];
        return "2026-12-13";
      }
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
  const overflow = await page.evaluate(() => [...document.querySelectorAll("body, main, dialog, .view, .scroll-content, .sidebar, .task-row, .settings-card, .reminder-actions, .tray-actions, .capture-pill")]
    .filter(el => el.clientWidth && el.scrollWidth > el.clientWidth + 1)
    .map(el => el.id || el.className || el.tagName));
  await page.screenshot({ path: output + "/" + name + ".png", animations: "disabled", omitBackground: true });
  assert.deepEqual(overflow, [], name + " overflows horizontally: " + overflow.join(", "));
  assert.deepEqual(errors, []);
}

async function checkActionTargets(selector) {
  const sizes = await page.locator(selector).evaluateAll(buttons =>
    buttons.map(button => [button.offsetWidth, button.offsetHeight]));
  assert.ok(sizes.length && sizes.every(([w, h]) => Math.min(w, h) >= 28),
    selector + " needs at least 28px per action, got " + JSON.stringify(sizes));
}

async function checkCompletionTarget(selector) {
  // The visible circle is smaller than its clickable area.
  const usable = await page.locator(selector).first().evaluate(button => {
    const rect = button.getBoundingClientRect();
    const x = rect.left + rect.width / 2, y = rect.top + rect.height / 2;
    return [[-12, 0], [12, 0], [0, -12], [0, 12]].every(([dx, dy]) =>
      button.contains(document.elementFromPoint(x + dx, y + dy)));
  });
  assert.ok(usable, selector + " needs a 24px clickable area");
}

async function checkDaylight() {
  // Measure the rendered Dictate button after each clock change, without transitions.
  await page.emulateMedia({ reducedMotion: "reduce" });
  const backgrounds = new Set();
  for (const hour of ["06", "10", "17", "20", "23"]) {
    await page.clock.setFixedTime(new Date("2026-12-14T" + hour + ":00:00-05:00"));
    await open("index", 1080, 740);
    await page.waitForSelector(".recent-capture");
    const { background, contrast } = await page.locator("#record").evaluate(button => {
      const style = getComputedStyle(button);
      const ctx = document.createElement("canvas").getContext("2d");
      function luminance(color) {
        ctx.fillStyle = color;
        ctx.fillRect(0, 0, 1, 1);
        const [r, g, b] = Array.from(ctx.getImageData(0, 0, 1, 1).data, value => {
          const c = value / 255;
          return c <= .04045 ? c / 12.92 : ((c + .055) / 1.055) ** 2.4;
        });
        return .2126 * r + .7152 * g + .0722 * b;
      }
      const bg = luminance(style.backgroundColor);
      const fg = luminance(style.color);
      return { background: style.backgroundColor, contrast: (Math.max(bg, fg) + .05) / (Math.min(bg, fg) + .05) };
    });
    backgrounds.add(background);
    assert.ok(contrast >= 4.5, "Low Dictate contrast at " + hour + ":00");
    if (hour === "06" || hour === "20") await snapshot("today-hour-" + hour);
  }
  assert.equal(backgrounds.size, 5, "Each daylight phase should reach the workspace controls");
  await page.emulateMedia({ reducedMotion: "no-preference" });
}

try {
  for (const [width, height] of [[1080, 740], [700, 420]]) {
    await open("index", width, height);
    await page.waitForSelector("#missed-list .task-row");
    await page.waitForSelector("#today-list .task-row");
    await snapshot("today-" + width);
    await checkCompletionTarget("#today-list .task-check");
    for (const selector of [".recent-capture", "#today-list .task-meta", "#missed-list .task-meta"]) {
      const box = await page.locator(selector).first().boundingBox();
      assert.ok(box && box.y + box.height <= height, selector + " is below the fold");
    }
    assert.equal(await page.getByRole("button", { name: /^Journal$/ }).count(), 1);
    for (const view of ["journal", "tasks", "review", "settings"]) {
      await page.click("#" + view + "-nav");
      if (view === "journal") await page.waitForSelector(".entry");
      if (view === "tasks") {
        await checkActionTargets("#task-list .task-actions button");
        const rows = page.locator("#task-list .task-row");
        assert.equal(await rows.count(), 3);
        const last = await rows.last().boundingBox();
        assert.ok(last.y + last.height <= height, "Short sample tasks should fit without scrolling");
      }
      if (view === "settings") {
        assert.equal(await page.inputValue("#settings-folder"), "D:/Example");
        assert.equal(await page.inputValue("#settings-quick"), "Ctrl+Alt+N");
        assert.equal(await page.inputValue("#settings-journal"), "Ctrl+Alt+O");
        const panel = page.locator("[aria-labelledby=shortcut-title]");
        await panel.evaluate(el => el.scrollIntoView({ block: "center", behavior: "instant" }));
        const bounds = await panel.boundingBox();
        const region = await page.locator("#settings-view .scroll-content").boundingBox();
        assert.ok(bounds.y >= region.y && bounds.y + bounds.height <= region.y + region.height);
        await snapshot("shortcuts-" + width);
        await page.locator("#settings-view .scroll-content").evaluate(el => el.scrollTop = 0);
        assert.equal(await page.locator("#save-settings").evaluate(el => el.form?.id), "settings-form");
        const scroll = await page.locator("#settings-view .scroll-content").boundingBox();
        const footer = await page.locator(".settings-footer").boundingBox();
        assert.ok(scroll.y + scroll.height <= footer.y + 1, "Settings footer overlaps content");
      }
      await snapshot(view + "-" + width);
      if (view === "tasks") await checkCompletionTarget("#task-list .task-check");
      if (view === "journal") {
        await checkActionTargets(".entry-actions button");
        const actions = page.locator(".entry-actions").first().getByRole("button");
        assert.equal(await actions.count(), 3);
        await actions.first().focus();
        await page.keyboard.press("Shift+Tab");
        for (const action of await actions.all()) {
          assert.ok(await action.getAttribute("aria-label"));
          assert.ok(await action.getAttribute("title"));
          await page.keyboard.press("Tab");
          assert.equal(await action.evaluate(el => getComputedStyle(el).outlineStyle), "solid");
          assert.ok(await action.locator("svg").evaluate(el => el.getBBox().width > 0));
        }
      }
    }
    await page.mouse.move(0, 0);
    await page.keyboard.press("Control+k");
    await page.fill("#workspace-query", "walk");
    await page.waitForSelector("#workspace-hit-0[aria-selected=true]");
    await page.keyboard.press("ArrowDown");
    assert.equal(await page.getAttribute("#workspace-hit-1", "aria-selected"), "true");
    await snapshot("search-" + width);
    await page.evaluate(() => {
      window.destination = { kind: "view", value: "journal" };
      return window.events["workspace-view"]();
    });
    await page.waitForSelector("#journal-view:visible");
    await page.waitForSelector("#workspace-search", { state: "hidden" });

    await page.goto("https://journal.test/index.html?planning");
    await page.click("#move-open");
    assert.match(await page.textContent("#move-list"), /Deadline Dec 12 → Dec 15.*Reminder Dec 14 → Dec 15/);
    await snapshot("move-" + width);
    await page.click("#move-submit");
    assert.equal(await page.evaluate(() => window.calls.find(c => c.name === "move_overdue").args.items.length), 1);
    await page.click("#tasks-nav");
    await page.click("#task-list [data-task-id='3'] button[aria-pressed=false]");
    await page.click("#today-nav");
    await page.waitForSelector("#planned-list [data-task-id='3']");
    await page.click("#today-task");
    assert.ok(await page.isChecked("#task-planned"));
    await page.fill("#task-name", "Send illustrations");
    await page.fill("#task-deadline", "2026-12-18");
    await page.fill("#task-due", "2026-12-17T14:00");
    await snapshot("editor-" + width);
    assert.ok(await page.locator("#task-dialog").evaluate(el => el.scrollHeight <= el.clientHeight));
    await page.click("#save-task");
    const saved = await page.evaluate(() => window.calls.find(c => c.name === "save_task").args);
    assert.equal(saved.deadline, "2026-12-18");
    assert.equal(saved.due, "2026-12-17T14:00");
    await page.click("#journal-nav");
    await page.locator(".entry-actions button[aria-pressed=false]").first().click();
    await page.click("#show-pins");
    await page.waitForSelector("#pins-list button");
    assert.match(await page.evaluate(() => window.calls.find(c => c.name === "save_day").args.text), /<!-- vj:pin -->/);
    await page.click("#pins-list button");
    await page.waitForSelector(".entry:focus");
    await page.click("#review-nav");
    await page.click(".recovery-card summary");
    await page.click(".recovery-play");
    await page.waitForSelector(".recovery-seek:enabled");
    await page.click(".recovery-play");
    await page.click(".recovery-retry");
    assert.equal(await page.inputValue(".recovery-editor"), "Bring a pencil for the walk.");
    await page.fill(".recovery-editor", "Bring a sketchbook for the walk.");
    await page.evaluate(() => window.events["tasks-changed"]());
    await snapshot("recovery-" + width);
    const recoverySave = await page.locator(".recovery-save").boundingBox();
    assert.ok(recoverySave.y + recoverySave.height <= height, "Save entry below fold");
    await page.click(".recovery-save");
    await page.waitForSelector(".recovery-card", { state: "detached" });
    assert.equal(await page.evaluate(() => window.calls.find(c => c.name === "save_recovered").args.text),
      "Bring a sketchbook for the walk.");

    await page.goto("https://journal.test/index.html?deadlines");
    await page.waitForSelector("#missed-list [data-task-id='1']");
    assert.equal(await page.locator("#today-view [data-task-id='1']").count(), 1);
    assert.equal(await page.locator("#overdue-list .task-row").count(), 2);
    assert.match(await page.textContent("#overdue-list [data-task-id='4']"), /Deadline missed/);
    assert.match(await page.textContent("#planned-list [data-task-id='5']"), /Reminder dismissed/);
    await snapshot("today-deadlines-" + width);
    await page.locator("#missed-list").scrollIntoViewIfNeeded();
    await snapshot("today-missed-" + width);
    await page.click("#tasks-nav");
    assert.match(await page.textContent("#task-list"), /Missed reminders/);
    await snapshot("tasks-deadlines-" + width);
    await page.click("#today-nav");
    await page.click("#overdue-list [data-task-id='4'] button:text-is('Snooze')");
    await page.waitForFunction(() => document.querySelector("#overdue-list [data-task-id='4']")?.textContent.includes("10:20"));
    assert.equal(await page.locator("#today-view [data-task-id='4']").count(), 1);
    await page.click("#missed-list [data-task-id='1'] button:text-is('Dismiss alert')");
    await page.waitForSelector("#planned-list [data-task-id='1']");
    await page.click("#tasks-nav");
    assert.equal(await page.locator("#task-list [data-task-id='1']").count(), 1);

    await page.goto("https://journal.test/index.html?failures");
    await page.click("#open-backup-review");
    await page.waitForSelector(".backup-card");
    assert.equal(await page.isVisible("#open-backup-review"), false);
    assert.equal(await page.evaluate(() => document.activeElement.id), "review-title");
    await page.getByRole("button", { name: "Save WAV as…" }).click();
    await page.getByRole("button", { name: "Retry backup" }).click();
    await page.waitForFunction(() => document.querySelector(".backup-card").textContent.includes("still unavailable"));
    assert.equal(await page.isVisible("#review-empty"), false);
    await page.locator("#review-view .scroll-content").evaluate(el => { el.scrollTop = 0; });
    await snapshot("backup-failed-" + width);
    await page.evaluate(() => { window.backupWritable = true; });
    await page.getByRole("button", { name: "Retry backup" }).click();
    await page.waitForSelector(".recovery-card");
    assert.equal(await page.isVisible("#backup-warning"), false);

    await page.click("#journal-nav");
    const revised = "Unsaved edits stay available.";
    await page.evaluate(() => {
      window.journalError = true;
      navigator.clipboard.writeText = async text => { window.copied = text; };
    });
    await page.locator(".entry .body").first().fill(revised);
    await page.keyboard.press("Control+s");
    await page.waitForSelector("#journal-save-actions:visible");
    await page.click("#copy-unsaved");
    assert.match(await page.evaluate(() => window.copied), /Unsaved edits stay available/);
    await snapshot("journal-save-failed-" + width);
    await page.evaluate(() => {
      navigator.clipboard.writeText = async () => { throw Error("Clipboard denied"); };
    });
    await page.click("#copy-unsaved");
    const manualCopy = page.locator("#copy-unsaved-dialog textarea");
    assert.match(await manualCopy.inputValue(), /Unsaved edits stay available/);
    assert.equal(await manualCopy.evaluate(el => el.selectionEnd - el.selectionStart), (await manualCopy.inputValue()).length);
    await page.keyboard.press("Escape");
    page.once("dialog", dialog => dialog.dismiss());
    await page.click("#reload-day");
    assert.equal(await page.locator(".entry .body").first().textContent(), revised);
    await page.evaluate(() => { window.journalError = false; });
    await page.click("#retry-day");
    await page.waitForFunction(() => document.querySelector("#journal-status")?.textContent === "Saved");
    await page.evaluate(() => { window.journalError = true; });
    await page.locator(".entry .body").first().fill("Changes I will discard");
    await page.keyboard.press("Control+s");
    await page.waitForSelector("#reload-day:visible");
    page.once("dialog", dialog => dialog.accept());
    await page.click("#reload-day");
    await page.waitForFunction(() => document.querySelector("#journal-status")?.textContent === "Reloaded");
    assert.equal(await page.locator(".entry .body").first().textContent(), revised);

    await page.locator(".entry .body").first().fill("Keep this journal correction");
    await page.click("#today-nav");
    await page.click("#today-write");
    await page.fill("#today-note", "Keep this hidden Today draft");
    await page.keyboard.press("Escape");
    await page.click("#settings-nav");
    await page.click("#restart-settings");
    await page.waitForSelector("#shutdown-dialog button:enabled");
    assert.equal(await page.textContent(".shutdown-drafts"), "Journal edits and Today draft");
    assert.equal(await page.locator("#shutdown-dialog button:focus").textContent(), "Cancel");
    await snapshot("restart-drafts-" + width);
    await page.keyboard.press("Escape");
    await page.waitForSelector("#shutdown-dialog", { state: "hidden" });
    assert.equal(await page.inputValue("#today-note"), "Keep this hidden Today draft");
    await page.click("#restart-settings");
    await page.locator("#shutdown-dialog").getByRole("button", { name: "Save", exact: true }).click();
    await page.waitForFunction(() => document.querySelector(".shutdown-status")?.textContent.includes("changed on disk"));
    assert.equal(await page.evaluate(() => window.calls.filter(call => call.name === "answer_shutdown").length), 1);
    await page.evaluate(() => { window.journalError = false; });
    await page.locator("#shutdown-dialog").getByRole("button", { name: "Save", exact: true }).click();
    await page.waitForSelector("#shutdown-dialog", { state: "hidden" });
    assert.equal(await page.inputValue("#today-note"), "");
    assert.equal(await page.evaluate(() => window.calls.find(c => c.name === "save_quick_capture").args.text), "Keep this hidden Today draft");
  }

  for (const [width, height] of [[1080, 740], [700, 420]]) {
    await page.setViewportSize({ width, height });
    await page.clock.setFixedTime(new Date("2026-12-14T10:10:00-05:00"));
    await page.goto("https://journal.test/index.html?calendar");
    await page.click("#journal-nav");
    await page.waitForSelector("#month-days [aria-pressed=true]");
    assert.equal(await page.locator("#month-days .has-entry").count(), 6);
    await snapshot("calendar-" + width);
    await page.click("#focus-reader");
    assert.equal(await page.isVisible("#history"), false);
    await snapshot("reading-" + width);
    await page.keyboard.press("Escape");
    await page.locator(".entry .body").first().fill("An edit before switching days.");
    await page.click("#month-days [data-date='2026-12-10']");
    await page.waitForSelector("#month-days [data-date='2026-12-10'][aria-pressed=true]");
    assert.match(await page.textContent(".entry .body"), /2026-12-10/);
    await page.keyboard.press("ArrowRight");
    assert.equal(await page.evaluate(() => document.activeElement.dataset.date), "2026-12-13");
    await page.keyboard.press("Enter");
    await page.waitForSelector("#month-days [data-date='2026-12-13'][aria-pressed=true]");
    await page.click("#month-prev");
    assert.equal(await page.textContent("#month-label"), "October 2026");
    assert.equal(await page.textContent("#day-title"), "December 13");
    await page.click("#month-prev");
    assert.equal(await page.locator("#month-days > *").count(), 29);
    await page.click("#month-days [data-date='2024-02-29']");
    await page.waitForSelector("#month-days [aria-pressed=true]");
    assert.equal(await page.textContent(".entry .body"), "Leap day walk.");
    await page.click("#jump-today");
    await page.waitForSelector("#month-days [aria-current=date][aria-pressed=true]");
    assert.equal(await page.locator(".entry .body").first().textContent(), "An edit before switching days.");
    await page.click("#toggle-calendar");
    await page.waitForSelector("#days:visible");
    await page.click("#toggle-calendar");
    await page.click("#focus-reader");
    await page.keyboard.press("Control+f");
    await page.fill("#search", "leap day");
    await page.waitForSelector("#days [data-date='2024-02-29'][aria-current=date]");
    assert.equal(await page.isVisible("#calendar"), false);
    await page.fill("#search", "");
    await page.waitForSelector("#calendar:visible");
    assert.equal(await page.textContent("#month-label"), "February 2024");
    await page.click("#jump-today");
    await page.waitForSelector("#month-days [aria-current=date][aria-pressed=true]");
    await page.locator(".entry .body").first().focus();
    await page.clock.setFixedTime(new Date("2026-12-15T00:01:00-05:00"));
    await page.evaluate(() => window.dispatchEvent(new Event("focus")));
    await page.waitForSelector("#month-days [data-date='2026-12-15'][aria-current=date]");
    assert.equal(await page.textContent("#day-context"), "Monday");
    assert.equal(await page.locator(".entry .body:focus").textContent(), "An edit before switching days.");
    assert.equal(await page.locator("#month-days [aria-current=date].has-entry").count(), 0);

    await page.clock.setFixedTime(new Date("2026-12-14T17:00:00-05:00"));
    await page.goto("https://journal.test/index.html?busy");
    await page.waitForSelector("#expand-missed:visible");
    assert.equal(await page.textContent(".recent-day"), "Yesterday");
    assert.equal(await page.locator("#missed-list li").count(), 2);
    await snapshot("today-busy-" + width);
    await page.click("#expand-missed");
    assert.equal(await page.locator("#missed-list li").count(), 4);
    await page.click("#expand-missed");
    await page.click("#see-tasks");
    await page.waitForSelector("#task-list .task-row");
    await page.clock.setFixedTime(new Date("2026-12-14T23:00:00-05:00"));
    await page.goto("https://journal.test/index.html?quiet");
    await page.waitForSelector("#schedule-empty:visible");
    assert.equal(await page.isVisible("#overdue-panel"), false);
    await snapshot("today-quiet-" + width);
    await page.click("#today-write");
    const draft = "The moon is out.\nA good evening for a walk.";
    await page.fill("#today-note", draft);
    assert.equal(await page.isVisible("#recent-empty"), false);
    await snapshot("today-writing-" + width);
    await page.keyboard.press("Escape");
    assert.equal(await page.isVisible("#today-note"), false);
    await page.click("#journal-nav");
    await page.click("#today-nav");
    await page.click("#today-write");
    assert.equal(await page.inputValue("#today-note"), draft);
    await page.evaluate(() => { window.writeError = true; });
    await page.keyboard.press("Control+Enter");
    await page.waitForSelector("#note-status.error");
    assert.equal(await page.inputValue("#today-note"), draft);
    await page.evaluate(() => { window.writeError = false; });
    await page.keyboard.press("Control+s");
    await page.waitForSelector(".recent-capture");
    assert.equal(await page.textContent(".recent-capture"), draft);
    assert.equal(await page.inputValue("#today-note"), "");
    assert.equal(await page.isVisible("#today-editor"), false);
    assert.equal(await page.evaluate(() => document.activeElement.id), "today-write");
    await page.click(".recent-capture");
    await page.waitForSelector("#journal-view .entry:focus");
    assert.equal(await page.textContent(".entry:focus .body"), draft);
  }
  await checkDaylight();
  await page.clock.setFixedTime(new Date("2026-12-14T10:10:00-05:00"));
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
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.click("#tasks-nav");
  await page.locator("#task-list .task-name").first().evaluate(el => {
    el.textContent = "Confirm the new library opening hours and check the return date for the field guide.";
  });
  await snapshot("tasks-wrapped-700");
  assert.equal(await page.locator("#task-view").evaluate(el => getComputedStyle(el).animationName), "none");
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await open("index", 1280, 420);
  await page.waitForSelector("#today-list .task-row");
  await snapshot("today-wide-short");
  const scene = await page.locator(".horizon").boundingBox();
  assert.ok(scene.width <= scene.height * 4.4, "Short window crops the sky");

  await open("quick", 496, 218);
  await page.waitForSelector("#note:focus");
  assert.ok(await page.isDisabled("#save"));
  await page.keyboard.type("Meet Sam at the footbridge.");
  await page.keyboard.press("Shift+Enter");
  await page.keyboard.type("Bring the sketchbook.");
  const draft = "Meet Sam at the footbridge.\nBring the sketchbook.";
  assert.equal(await page.textContent("#word-count"), "8 words");
  await snapshot("quick-capture");
  await page.keyboard.press("Escape");
  assert.equal(await page.evaluate(() => window.calls.at(-1).name), "hide");
  await page.evaluate(() => {
    window.writeError = true;
    window.events["quick-focus"]();
  });
  await page.keyboard.press("Enter");
  await page.waitForSelector("#message.error");
  assert.equal(await page.inputValue("#note"), draft);
  await page.evaluate(() => { window.writeError = false; });
  await page.click("#save");
  assert.equal(await page.inputValue("#note"), "");
  assert.deepEqual(await page.evaluate(() => window.calls.slice(-2)), [
    { name: "save_quick_capture", args: { text: draft } }, { name: "hide" },
  ]);
  await page.fill("#note", draft);
  await page.keyboard.press("Escape");
  await page.evaluate(() => {
    window.shutdownRequest = { id: 2, target: "quick", restart: false };
    return window.events["shutdown-changed"]();
  });
  await page.waitForSelector("#shutdown-dialog button:enabled");
  assert.equal(await page.textContent(".shutdown-drafts"), "Quick capture draft");
  await snapshot("quick-quit-draft");
  await page.keyboard.press("Escape");
  await page.waitForSelector("#shutdown-dialog", { state: "hidden" });
  assert.equal(await page.inputValue("#note"), draft);
  const savesBeforeDiscard = await page.evaluate(() => window.calls.filter(c => c.name === "save_quick_capture").length);
  await page.evaluate(() => {
    window.shutdownRequest = { id: 3, target: "quick", restart: true };
    return window.events["shutdown-changed"]();
  });
  await page.locator("#shutdown-dialog").getByRole("button", { name: "Discard", exact: true }).click();
  assert.equal(await page.evaluate(() => window.calls.filter(c => c.name === "save_quick_capture").length), savesBeforeDiscard);
  assert.deepEqual(await page.evaluate(() => window.calls.findLast(c => c.name === "answer_shutdown").args), { id: 3, proceed: true });

  await open("reminder", 364, 204);
  await page.waitForSelector("#complete-reminder:enabled");
  assert.equal(await page.textContent("#reminder-title"), "Return library books");
  await snapshot("reminder");
  await page.goto("https://journal.test/reminder.html?queue");
  await page.waitForSelector("#complete-reminder:enabled");
  assert.equal(await page.textContent("#reminder-detail"), "Due today · Repeats weekly · 1 more due");
  assert.equal(await page.getAttribute("#dismiss-reminders", "aria-label"), "Dismiss this reminder");
  await snapshot("reminder-queue");
  await page.click("#dismiss-reminders");
  await page.waitForFunction(() => document.querySelector("#reminder-title")?.textContent === "Walk the dog");
  assert.deepEqual(await page.evaluate(() => window.calls.find(c => c.name === "dismiss_reminder").args),
    { id: 1, due: "2026-12-14T09:00:00-05:00" });
  await page.goto("https://journal.test/reminder.html?test-reminder");
  await page.waitForFunction(() => document.querySelector("#reminder-detail")?.textContent === "Test only");
  assert.equal(await page.isVisible("#snooze-reminder"), false);
  assert.equal(await page.isVisible("#open-tasks"), false);
  await snapshot("reminder-test");
  await page.click("#complete-reminder");
  await page.waitForFunction(() => document.querySelector("#reminder-title")?.textContent === "Return library books");
  assert.deepEqual(await page.evaluate(() => window.calls.find(c => c.name === "dismiss_reminder").args),
    { id: 0, due: "2026-12-14T10:10:00-05:00" });

  await open("overlay", 376, 62);
  await page.waitForSelector(".capture-pill.rec");
  await page.evaluate(() => {
    for (let i = 0; i < 28; i++) window.events.level({ payload: .06 * Math.sin(i / 3) ** 2 });
  });
  await page.waitForSelector(".bars:not(.quiet)");
  await snapshot("recording");
  await page.emulateMedia({ reducedMotion: "reduce" });
  assert.equal(await page.isVisible(".bars"), false);
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await page.evaluate(() => window.events.overlay({ payload: { kind: "done", generation: 2,
    ok: true, title: "Saved to Journal", hint: "Today", action: { label: "Open entry" } } }));
  await snapshot("recording-saved");
  await page.click("#capture-action");
  assert.deepEqual(await page.evaluate(() => window.calls.at(-1)), { name: "open_capture_result", args: { generation: 2 } });
  await page.evaluate(() => window.events.overlay({ payload: { kind: "done", generation: 3,
    ok: false, title: "Couldn’t transcribe", hint: "Recording saved for recovery", action: { label: "Open Review" } } }));
  assert.ok(await page.isVisible(".capture-mark .glyph"));
  await snapshot("recording-error");
  await page.evaluate(() => window.events.overlay({ payload: { kind: "done", generation: 4,
    ok: false, title: "Couldn’t transcribe", hint: "Backup failed. Audio is held in memory.", action: { label: "Open Review" } } }));
  await snapshot("recording-backup-failed");

  await open("tray", 284, 430);
  await page.waitForSelector("#tray-record");
  await page.keyboard.press("ArrowDown");
  assert.equal(await page.evaluate(() => document.activeElement.dataset.action), "today");
  const menuHeight = await page.locator(".tray-panel").evaluate(el => Math.ceil(el.getBoundingClientRect().height) + 6);
  assert.ok(menuHeight <= 430);
  await page.setViewportSize({ width: 284, height: menuHeight });
  await snapshot("tray");
  // Forced colors suppress box shadows, so keyboard focus needs a real outline.
  await page.emulateMedia({ forcedColors: "active" });
  assert.ok(await page.locator(".tray-actions button:focus").evaluate(button => {
    const style = getComputedStyle(button);
    return style.outlineStyle !== "none" && parseFloat(style.outlineWidth) > 0;
  }), "Tray focus disappears in forced colors");
  await snapshot("tray-forced-colors");
  await page.emulateMedia({ forcedColors: "none" });
  assert.equal(await page.textContent("#tray-quick"), "Ctrl+Alt+N");
  await page.keyboard.press("ArrowDown");
  await page.keyboard.press("Enter");
  assert.deepEqual(await page.evaluate(() => window.calls.find(call => call.name === "tray_action")),
    { name: "tray_action", args: { action: "quick" } });
  await page.evaluate(() => window.events.status({ payload: { recording: true, toggle_hotkey: "Ctrl+Shift+Alt+J" } }));
  assert.equal(await page.textContent("#tray-record"), "Stop dictation");
  await page.keyboard.press("End");
  await page.keyboard.press("Enter");
  assert.deepEqual(await page.evaluate(() => window.calls.findLast(call => call.name === "tray_action")),
    { name: "tray_action", args: { action: "quit" } });
  assert.deepEqual(errors, []);
  console.log("UI checks passed. Screenshots in " + output);
} catch (error) {
  await page.screenshot({ path: output + "/failure.png" }).catch(() => {});
  console.error(errors);
  throw error;
} finally {
  await browser.close();
}
