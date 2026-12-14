import { execFileSync } from "node:child_process";
import { appendFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export function plan(event, files) {
  // PRs use GitHub's merge commit. Compare it to its base parent, including
  // deletions and both sides of renames. Unknown paths get the full checks.
  const paths = files.filter(path => !/^(?:(?:README|AGENTS|DEVELOPMENT)\.md$|docs\/|legacy-python\/)/.test(path));
  const release = event !== "pull_request";
  return {
    ui: release || paths.length > 0,
    cpu: release || paths.some(path => !/^(ui\/|package(-lock)?\.json$|scripts\/ui-smoke\.mjs$|INSTALL\.txt$)/.test(path)),
    release,
  };
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  const event = process.env.GITHUB_EVENT_NAME;
  const files = event === "pull_request"
    ? execFileSync("git", ["diff", "--no-renames", "--name-only", "-z", "HEAD^1", "HEAD"], { encoding: "utf8" }).split("\0").filter(Boolean)
    : [];
  const jobs = plan(event, files);
  console.log("Selected jobs", jobs);
  for (const [name, value] of Object.entries(jobs)) {
    appendFileSync(process.env.GITHUB_OUTPUT, name + "=" + value + "\n");
  }
}
