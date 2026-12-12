# Voice Journal

An offline speech-to-text journal for Windows. Speak, and your words land in a
daily Markdown journal. Nothing leaves your PC.

- **Toggle** (`Ctrl+Alt+J`): press once to start, again to stop. For long dictation.
- **Hold to talk** (`Ctrl+Alt+K`): hold while speaking, release to stop. For quick thoughts.
- A small pill at the bottom of the screen shows a timer and mic level while you
  record, then a preview once the entry is saved. It never takes focus.
- **Journal window** (left-click the tray icon): browse days, edit entries in place,
  search, add typed entries, and start dictation from a button.
- Speech is transcribed locally by [whisper.cpp](https://github.com/ggml-org/whisper.cpp)
  (`large-v3-turbo` by default) on the GPU through Vulkan, which works with the
  normal NVIDIA/AMD/Intel driver. It falls back to the CPU if no GPU is usable.

Entries are plain files, one per day:

```markdown
# Saturday, December 12, 2026

## 12:22 AM · quick note · 8s

Call the bank about the card.
```

## Getting the app

Every push to `main` builds `VoiceJournal.exe` on GitHub Actions. Open the latest
run of **Build Windows app**, download the `VoiceJournal-windows` artifact, and
follow `INSTALL.txt`.

## Settings

`%APPDATA%\VoiceJournal\config.json` (tray menu > Settings, then restart):

| Key | Default | Meaning |
|---|---|---|
| `journal_folder` | `%USERPROFILE%\Journal` | Where daily files go |
| `toggle_hotkey` | `ctrl+alt+j` | Press to start/stop dictation |
| `hold_hotkey` | `ctrl+alt+k` | Hold to talk |
| `model` | `large-v3-turbo` | Any whisper.cpp model name (`ggml-<model>.bin`) |
| `language` | `en` | Empty for auto-detect |
| `model_folder` | `models` next to the .exe | Where models are stored |
| `use_gpu` | `true` | Use the graphics card |
| `overlay` | `true` | Show the recording pill |
| `label_entries` | `true` | Add "dictation"/"quick note" to headings |
| `microphone` | Windows default | Part of an input device's name |

## Building

```
cargo build --release --manifest-path src-tauri/Cargo.toml                # Vulkan (needs the Vulkan SDK)
cargo build --release --manifest-path src-tauri/Cargo.toml --no-default-features --features cuda  # CUDA
cargo test --manifest-path src-tauri/Cargo.toml --no-default-features --features cpu
```

`legacy-python/` holds the first Python version, kept for reference.
