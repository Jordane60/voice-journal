<div align="center">
  <img src="docs/assets/voice-journal.svg" width="100" height="100" alt="">
  <h1>Voice Journal</h1>
  <p><strong>Speak a thought. Keep it in Markdown.</strong></p>
  <p>A Windows journal with local transcription, tasks, and reminders.</p>
  <p>
    <a href="#get-started">Get started</a> ·
    <a href="docs/guide.md">User guide</a> ·
    <a href="DEVELOPMENT.md">Development</a> ·
    <a href="https://github.com/Jordane60/voice-journal/actions/workflows/build-windows.yml">Windows builds</a>
  </p>
</div>

![Today in Voice Journal, with sample journal entries, an overdue library return, and a repeating reminder to walk the dog](docs/assets/today.png)

Hold **Ctrl + Alt + K** while you speak. Release it to save a timestamped entry
in today's Markdown file. A small waveform shows when the microphone is live,
so you can keep writing, reading, or working in the app you already have open.

## How this started

Voice Journal began as a small personal note-taking app: press a shortcut, say
a thought, and keep it in a Markdown file. It has since also become an
exploration of agentic design, meaning what happens when AI agents help design,
build, and refine a real app while a person sets the direction. The work so far
includes a move from the original Python script to Rust and Tauri, and ongoing
experiments with how a journal could look and feel on a desktop.

## Get started

1. Open [Voice Journal builds on main](https://github.com/Jordane60/voice-journal/actions/workflows/build-windows.yml?query=branch%3Amain).
   Choose a successful Windows build and download **VoiceJournal-windows** under **Artifacts**.
2. Unpack the artifact. Compare the versioned ZIP's SHA-256 with the included checksum
   using PowerShell's `Get-FileHash`. Extract the ZIP into a writable folder such as
   `D:\VoiceJournal` and run `VoiceJournal.exe`.
3. Leave the app online for the first model download (about 1.6 GB). Once it's ready,
   record a quick note and click the tray icon to read it.

The packaged app targets Windows x64. Transcription runs locally through
[whisper.cpp](https://github.com/ggml-org/whisper.cpp) with Vulkan GPU acceleration
and a CPU fallback. You can dictate offline once the model is on disk.

## Try it

| Say this with the default settings | What happens |
| --- | --- |
| “The footbridge is open again.” | Saves a journal entry. |
| “Task, return the library books.” | Saves the entry and adds an open task. |
| “Remind me to call the bank tomorrow at 9 AM.” | Saves the entry and schedules a reminder. |
| “Move my bank reminder to Friday.” | Proposes a change for you to confirm in Review. |

**Settings → Voice tasks** lets you change the trigger phrases or try **Auto**.
Preview a sentence there to see what the app would create. Reminders run on
this PC while Voice Journal is running.

## Find your way around

- **Today** lets you write alongside your schedule. Add an untimed
  task for the day or preview new dates for several overdue tasks at once.
- **Journal** marks saved days on a [calendar](docs/guide.md#calendar-and-reading).
  Choose **Focus** to hide history, enlarge the text, and keep editing.
- **Tasks** keeps deadlines separate from alerts. A report can be due Friday
  with a reminder on Thursday.
- **Review** lets you confirm uncertain times or recover a failed recording.
  Listen, retry transcription, and edit the text before saving it to the original day.

| Default shortcut | Action |
| --- | --- |
| <kbd>Ctrl</kbd> + <kbd>Alt</kbd> + <kbd>K</kbd> | Hold to talk |
| <kbd>Ctrl</kbd> + <kbd>Alt</kbd> + <kbd>J</kbd> | Start or stop a longer dictation |
| <kbd>Ctrl</kbd> + <kbd>Alt</kbd> + <kbd>N</kbd> | Type a note in quick capture |
| <kbd>Ctrl</kbd> + <kbd>Alt</kbd> + <kbd>O</kbd> | Open the Journal view |
| <kbd>Ctrl</kbd> + <kbd>K</kbd> | Search entries and tasks in the app |
| <kbd>Ctrl</kbd> + <kbd>F</kbd> | Search journal history |

In quick capture, press **Enter** to save to today’s journal, **Shift + Enter**
for a new line, or **Esc** to hide the draft until you reopen it or quit.
Customize the global shortcuts in **Settings → Global shortcuts**.

## Your files

The default journal folder is `%USERPROFILE%\Journal`. Each day is a file
such as `2026-12-14.md` that opens in any text editor. Tasks live alongside
the entries in `.voice-journal-tasks.json`. Back up the whole folder to keep both.

Failed recordings can remain in `_unsaved_audio`, including archived WAVs in
its `recovered` subfolder. Choose a folder outside cloud sync if you want
these files to stay on this PC. Changing the folder in Settings leaves old
entries and tasks where they are.

See the [user guide](docs/guide.md) for voice commands, repeat schedules,
recovery, and [advanced settings](docs/guide.md#settings).

## Development

Voice Journal uses Rust, Tauri, and a plain HTML, CSS, and JavaScript interface.
The [development guide](DEVELOPMENT.md) covers prerequisites, checks, and Windows packaging.

```powershell
npm ci --ignore-scripts
npm test
npm run build:dev
```

Use synthetic examples for bug reports and screenshots. Leave personal notes,
recordings, speech models, and local settings out of contributions.
