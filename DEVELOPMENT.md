# Voice Journal development

## Working locally

Use Node 22 or newer, npm, Edge and the Rust/Tauri build prerequisites.
Run these commands at the repository root. Node is only for development.

```powershell
npm ci --ignore-scripts
npm run test:ui
npm run test:cpu
```

- `npm run check` validates every UI and development script and tests CI routing.
- `npm run test:ui` adds headless Edge checks for both window sizes, navigation,
  task rendering, search, tray keyboard movement, reminders and the microphone
  level display. Open `src-tauri/target/ui-preview/` for the screenshots.
  The browser uses synthetic data with a simulated Tauri bridge. It does not
  require a running app, microphone or speech model.
- `npm test` runs both the UI suite and locked Rust CPU tests.
- `npm run build:dev` builds the CPU executable in `src-tauri/target/debug`.
  Quit any running instance through its tray menu before launching another build.
  Check native window behavior, audio and shortcuts separately when those change.
- `npm run build:windows` builds the optimized Vulkan version. It needs the
  Windows Vulkan SDK, LLVM and a short Cargo target directory.

## One branch per update

Start from current main, commit focused changes, then open a PR against main.
Review the diff, checks and screenshots before merging. Keep personal notes,
models, recordings, local settings and generated binaries out of Git.

| Event | Work |
| --- | --- |
| Branch push without a PR | No Actions build |
| Documentation or legacy-only PR | Routing checks |
| UI-only PR | Script checks and Edge previews |
| Rust, CI or unknown path in a PR | Workflow lint, UI checks and Linux CPU tests |
| Main push, version tag or manual run | All checks followed by Windows x64 packaging |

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
