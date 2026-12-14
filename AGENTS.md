# Major updates

1. Fetch origin and start a short-lived feature branch from current main.
2. Keep each major update in focused commits. Exclude personal journal files,
   recordings, local settings, speech models and generated builds.
3. Run the CPU tests and check every UI script with Node. For visual changes,
   verify the default and minimum window sizes with synthetic journal data.
4. Review the staged diff, push the feature branch, and check GitHub Actions.
   Merge reviewed updates into main and verify the remote commit.

Run the Rust tests from the repository root with
`cargo test --locked --manifest-path src-tauri/Cargo.toml --no-default-features --features cpu`.
