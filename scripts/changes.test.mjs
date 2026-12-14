import assert from "node:assert/strict";
import test from "node:test";
import { plan } from "./changes.mjs";

for (const [event, files, ui, cpu, release] of [
  ["pull_request", ["README.md"], false, false, false],
  ["pull_request", ["ui/index.html", "ui/style.css"], true, false, false],
  ["pull_request", ["src-tauri/Cargo.lock", "ui/app.js"], true, true, false],
  ["pull_request", [".github/workflows/build-windows.yml"], true, true, false],
  ["pull_request", ["new-build-input"], true, true, false],
  ["push", [], true, true, true],
  ["workflow_dispatch", [], true, true, true],
]) {
  test(event + " " + files.join(", "), () => {
    assert.deepEqual(plan(event, files), { ui, cpu, release });
  });
}
