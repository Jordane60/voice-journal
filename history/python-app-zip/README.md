# Voice Journal

A small Windows tray app that turns speech into journal entries. Everything runs
on your PC with local Whisper, so nothing is sent online.

## Install (once)

1. Install **Python 3.12** from https://www.python.org/downloads/ and tick
   "Add python.exe to PATH".
2. Put this folder somewhere permanent, for example `C:\Users\<you>\VoiceJournal\`.
3. Double-click **install.bat**. It sets up a private Python environment, and
   because you have an NVIDIA card it also installs the GPU libraries.
4. Double-click **run.bat**. A microphone icon appears in the tray. The first
   start downloads the speech model (about 1.6 GB), so wait for the "Ready" pop-up.
5. Optional: right-click the tray icon and tick **Start with Windows**.

## Use

| Mode | Hotkey | Good for |
|---|---|---|
| Toggle | **Ctrl+Alt+J** once to start, again to stop | Long dictation |
| Hold-to-talk | Hold **Ctrl+Alt+K**, release to stop | Quick thoughts |

Both work for any length. While you record, a small pill near the bottom of
the screen shows a timer and your mic level. It turns amber while
transcribing and green with a preview once the entry is saved. It never takes
focus from the app you're in. The tray icon is red while recording and amber
while transcribing. You can start a new capture while the last one is still being
transcribed.

Entries go to `C:\Users\<you>\Journal\`, one file per day:

```markdown
# Saturday, December 12, 2026

## 09:05 · quick note

Call the bank about the card.

## 21:40 · dictation

Long entry text...
```

If a transcription ever fails, the audio is kept in `Journal\_unsaved_audio\`
so nothing is lost.

## Settings

Right-click the tray icon, choose **Settings**, edit the file, then quit and
restart the app. The file lives at `%APPDATA%\VoiceJournal\config.json`.

- `journal_folder`: where entries go.
- `toggle_hotkey`, `hold_hotkey`: for example `"ctrl+alt+j"`, `"f9"`, `"right ctrl"`.
- `model`: Whisper model on the GPU. `large-v3-turbo` is fast and accurate;
  `large-v3` is a bit more accurate and slower.
- `cpu_model`: used if the GPU can't be used.
- `model_folder`: where models are downloaded (default: `models` next to the app).
- `language`: `"en"`, or `null` to auto-detect.
- `overlay` (the on-screen pill), `beep` (off by default), `label_entries`, `microphone` (a device name or number, `null` for default).

## Troubleshooting

- Run **run-with-console.bat** to see what the app is doing.
- The log is at `%APPDATA%\VoiceJournal\voice_journal.log`. It says whether the
  model loaded on `cuda` (GPU) or `cpu`.
- If hotkeys do nothing inside one particular program, that program is probably
  running as administrator. Hotkeys from a normal app can't reach it.
