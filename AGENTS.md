# Major updates

1. Fetch origin and start a short-lived feature branch from current main.
2. Keep each major update in focused commits. Exclude personal journal files,
   recordings, local settings, speech models and generated builds.
3. Run the CPU tests and check every UI script with Node. For visual changes,
   verify the default and minimum window sizes with synthetic journal data.
4. Review the staged diff, push the feature branch, and check GitHub Actions.
   Merge reviewed updates into main and verify the remote commit.

From the repository root, use `npm ci --ignore-scripts` after dependency
changes, then `npm test` for script checks, UI previews and the CPU tests.
See DEVELOPMENT.md for the pipeline. Run just the Rust tests with
`cargo test --locked --manifest-path src-tauri/Cargo.toml --no-default-features --features cpu`.
