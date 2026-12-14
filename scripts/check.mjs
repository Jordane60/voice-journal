import { execFileSync } from "node:child_process";
import { readdirSync } from "node:fs";
import { join } from "node:path";

for (const folder of ["ui", "scripts"]) {
  for (const file of readdirSync(folder, { recursive: true })) {
    if (/\.m?js$/.test(file)) {
      execFileSync(process.execPath, ["--check", join(folder, file)], { stdio: "inherit" });
    }
  }
}
execFileSync(process.execPath, ["--test", "scripts/changes.test.mjs"], { stdio: "inherit" });
