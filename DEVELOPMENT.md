# Voice Journal development

## Working locally

Use Node 22 or newer, npm, Edge, and the Rust/Tauri build prerequisites.
Run these commands at the repository root. Node is only for development.

```powershell
npm ci --ignore-scripts
npm run test:ui
npm run test:cpu
```

- `npm run check` validates every UI and development script and tests CI routing.
- `npm run test:ui` adds headless Edge checks for both window sizes, navigation,
  task rendering, search, tray keyboard movement, reminder queues, draft
  protection, failed capture and journal writes, and the microphone level
  display. It also checks Dictate contrast across the five daylight phases,
  action target sizes, and tray keyboard focus in forced colors.
  Open `src-tauri/target/ui-preview/` for the screenshots.
  The browser uses synthetic data with a simulated Tauri bridge. It does not
  require a running app, microphone, or speech model.
- `npm test` runs both the UI suite and locked Rust CPU tests.
- `node scripts/desktop-icons.mjs` regenerates the Windows, tray, and window
  icons from `docs/assets/voice-journal.svg` using Edge.
- `npm run build:dev` builds the CPU executable in `src-tauri/target/debug`.
  Quit any running instance through its tray menu before launching another build.
  Check native window behavior, audio, and shortcuts separately when those change.
- `npm run build:windows` builds the optimized Vulkan version. It needs the
  Windows Vulkan SDK, LLVM, and a short Cargo target directory.

## Interface conventions

Use the shared variables at the top of `ui/style.css` for type, spacing,
colors, and control sizes. The same sheet loads in the workspace, tray,
recording indicator, reminder card, and Quick capture.

- Keep Georgia for journal text and page headings. Use Segoe UI for controls,
  dates, and status messages. Keep small type for short labels and shortcuts.
- Let `ui/daylight.js` set the workspace accent. Pair it with the dark ink
  color on filled buttons. Give errors, recording, and missed deadlines a
  text or shape cue that remains clear when Windows overrides the colors.
- Keep icon artwork small inside a larger button. Check keyboard navigation
  with Tab in the workspace and arrow keys in the tray. Forced colors can
  remove shadows, so use a visible outline for keyboard focus.
- Put decorative animation inside the no-preference motion query. Test with
  reduced motion enabled so recording and selection remain recognizable.

For a visual change, compare synthetic previews at 1080 × 740 and 700 × 420.
Check wrapped task names, the last visible action in a short dialog, and
each affected popup at its actual size. The Edge tests simulate the Tauri
bridge. Native Windows scaling and focus handoff need separate verification.

## One branch per update

Start from current main, commit focused changes, then open a PR against main.
Review the diff, checks, and screenshots before merging. Keep personal notes,
models, recordings, local settings, and generated binaries out of Git.

| Event | Work |
| --- | --- |
| Branch push without a PR | No Actions build |
| Documentation or legacy-only PR | Routing checks |
| UI-only PR | Script checks and Edge previews |
| Rust, CI, or unknown path in a PR | Workflow lint, UI checks, and Linux CPU tests |
| Main push, version tag, or manual run | All checks followed by Windows x64 packaging |

The workflow compares the PR merge commit with its base parent, so file
deletions count. Updated PRs cancel older runs for the same PR. New main pushes
supersede older main builds. Tags and manual builds run separately.
**Required checks** aggregates the selected jobs for branch protection. The
workflow itself does not change repository permissions or branch rules.

UI artifacts expire after seven days. Inspect the failed job and its screenshots
before retrying. For local workflow validation, run
`go run github.com/rhysd/actionlint/cmd/actionlint@v1.7.9`.

## Windows packages

Choose **Actions → Voice Journal → Run workflow** and select a ref to request
a build. A tag such as `v0.2.0` also triggers packaging. The ZIP name includes
the Tauri version and commit prefix. The artifact contains the ZIP and its
SHA-256 checksum. Publishing a GitHub Release is a separate, deliberate action.

On a Windows runner, Rust dependency caches are separate from Linux CPU
caches. The Vulkan SDK cache key includes the installer digest. When upgrading
the SDK, update both the version and the matching Windows x64 installer SHA-256
from LunarG's SDK file manifest in the workflow. A mismatch stops installation.
For rollback, use a previous verified artifact or revert the change through a PR.

## Protecting main

The local [pre-push hook](docs/github/pre-push) rejects updates to
`refs/heads/main`, including deletions and force pushes. It applies to one clone.
It cannot enforce checks on GitHub, in another clone, or via the API.

To install it from the repository root in PowerShell, first check for a custom
hooks directory or existing hook. Keep any existing hook and integrate the
check manually in that case.

```powershell
$hook = git rev-parse --git-path hooks/pre-push
if (!(git config --get core.hooksPath) -and !(Test-Path -LiteralPath $hook)) {
    Copy-Item -LiteralPath docs/github/pre-push -Destination $hook
}
```

The [GitHub protection configuration](docs/github/main-protection.json) is a
proposed policy, not evidence that protection is active. It requires a pull
request, an up-to-date branch, **Required checks**, and resolved conversations.
It covers administrators and blocks deletion and force pushes. Zero required
approvals allows a solo maintainer to merge after checking the diff and CI.

On a plan that supports private repository branch protection, inspect existing
rules first. The PUT command replaces the current branch protection configuration.

```powershell
gh api 'repos/{owner}/{repo}/branches/main/protection'
gh api --method PUT 'repos/{owner}/{repo}/branches/main/protection' --input docs/github/main-protection.json
gh api 'repos/{owner}/{repo}/branches/main' --jq '.protected'
```
