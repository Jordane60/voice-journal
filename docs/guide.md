# Voice Journal guide

- **Quick capture** (`Ctrl+Alt+N`) opens a floating text box while Voice Journal
  is running. You can also right-click the tray icon and choose **Quick capture**.
  Press Enter to save a typed entry to today's journal or Shift+Enter
  for a line break. Escape hides the draft in memory until the app quits.
  Typed entries don't trigger voice task rules.
- **Open Journal** (`Ctrl+Alt+O`) brings the journal reader forward from any app.
  Change either shortcut in **Settings → Global shortcuts**, then restart to apply.
- **Toggle** (`Ctrl+Alt+J`): press once to start, again to stop. For long dictation.
- **Hold to talk** (`Ctrl+Alt+K`): hold while speaking, release to stop. For quick thoughts.
- A small pill shows a timer and a rolling waveform of your microphone level.
  It changes to a processing animation during transcription and shows a preview
  once the entry is saved. It never takes focus.
- **Today → Write** saves a typed journal entry without leaving Today. Use
  Ctrl+Enter or Ctrl+S to save. Escape folds the editor. **Resume draft**
  restores your text until you quit the app.
- **Schedule** shows today's upcoming tasks first. If more than two tasks
  are overdue, select **Show all** to see the rest. **Reschedule** previews
  all overdue items, including those hidden in the shorter list.
- The **Today** landscape follows your local clock, blending between dawn,
  daytime, sunset, twilight, and night. Turn off animation effects in Windows
  to keep the landscape and recording indicator still.
- **Journal window** (left-click the tray icon): browse days, edit entries in place,
  search, add typed entries, and start dictation from a button.
- Press **Ctrl+K** to search journal entries and tasks together. Filter by date,
  result type, or task status. **Ctrl+F** opens journal history search.
- Speech is transcribed locally by [whisper.cpp](https://github.com/ggml-org/whisper.cpp)
  (`large-v3-turbo` by default) on the GPU through Vulkan, which works with the
  normal NVIDIA/AMD/Intel driver. It falls back to the CPU if no GPU is usable.

Entries are plain files, one per day:

```markdown
# Saturday, December 12, 2026

## 12:22 AM · quick note · 8s

Call the bank about the card.
```

## Calendar and reading

In **Journal**, a dot marks each day with a journal file. The filled date
is the page you're reading. An outline marks today. Use the month arrows to
browse months with saved days or return to the current month. Browsing leaves
your page open until you choose a date. **Today** jumps straight back to today.

Tab into the calendar, then use Left or Right to move between available dates.
Home and End jump to the first and last available dates in the month.
Press Enter to open the selected day. The list button beside **History** switches
to a scrolling list. Search also uses the list.

Choose **Focus** to hide history and enlarge the text. You can still edit,
pin, and copy entries. Escape restores history, and Ctrl+F opens search.

## Tasks and reminders

In **Settings → Voice tasks**, choose **Keyword** (default) to require a saved
phrase for each item. Edit both comma-separated lists to replace the defaults.
**Auto** also recognizes common English commands like “Buy milk” and “I need to
call Mia at 4 PM.” It uses local rules and can mistake ordinary speech for a task.
Preview a sentence with unsaved settings without creating a task or journal entry.
Rescheduling existing reminders still requires confirmation in either mode.

With the default phrases, start a dictation with “Task, call the bank” to add an item to **Tasks**.
Say “Remind me to call the bank in 30 minutes” or “Remind me to call the bank
tomorrow at 9 AM” to schedule a reminder. The whole dictation also stays in the
journal. With no day or AM/PM, “at 8:05” means the next occurrence of 8:05.
If the app can't parse a time, it tells you the task was saved without a reminder.

Choose **Add to Today** on an open task to plan it without an alarm. The plan
clears at local midnight and unfinished tasks stay in **Tasks**. A **Deadline**
is an optional calendar date. A **Reminder** is a separate alert, so you can
set a Thursday reminder for a Friday deadline. Snoozing only moves the alert.

In **Today → Overdue**, choose **Reschedule** to preview and select tasks.
Only overdue dates move. Reminder times stay on the local clock and repeats
keep their frequency. If a time is invalid on the new date, the entire change
is cancelled.

Choose **Pin** on a journal entry and find it in **Journal → Pinned entries**.
The pin is a Markdown comment in the heading. Keep the comment with the
heading when editing the file outside the app.

**Review** lists failed recordings kept in `_unsaved_audio`. Play one, retry
transcription locally or type a correction, then choose **Save entry**. This
writes to the original journal day and moves the WAV into
`_unsaved_audio/recovered`. Recovery never creates tasks or reminders.

A recording can create several linked items. Try “Task, email Sam and
remind me to call the bank at 4.” A reminder with an unclear time goes to
**Review**, where you can set a time or keep the task without one.

To change a reminder by voice, say “Move my bank reminder to Friday.” Review
the proposed task and time before confirming the change. A day spoken without
a time keeps the task's current clock time when one is available.

Add tasks manually or set a daily or weekly repeat in **Tasks**. Completing a
repeating task schedules its next occurrence. Snoozing delays the current
reminder by ten minutes and keeps the original repeat time.

While Voice Journal runs in the tray, a reminder card appears above the taskbar
with **Done**, **Snooze 10m**, and **Open Today**. It shows the deadline, repeat
schedule, and number of other reminders due when applicable. The card goes away after a short
time. Open tasks with missed reminders stay under **Today → Overdue**.

## Settings

Open **Settings** from the sidebar or tray menu. Choose a journal folder and
microphone, record and play a four-second microphone sample, edit shortcuts, or
show a test reminder. Input changes apply to the next recording. Journal folder
and shortcut changes apply after using **Restart to apply**. Changing folders
leaves existing journals and tasks in their current folder.

Settings are stored in `%APPDATA%\VoiceJournal\config.json`. Advanced options in
the file include:

| Key | Default | Meaning |
|---|---|---|
| `journal_folder` | `%USERPROFILE%\Journal` | Where daily files go |
| `toggle_hotkey` | `ctrl+alt+j` | Press to start/stop dictation |
| `hold_hotkey` | `ctrl+alt+k` | Hold to talk |
| `quick_hotkey` | `ctrl+alt+n` | Open quick capture |
| `journal_hotkey` | `ctrl+alt+o` | Open the Journal view |
| `model` | `large-v3-turbo` | Any whisper.cpp model name (`ggml-<model>.bin`) |
| `language` | `en` | Empty for auto-detect |
| `model_folder` | `models` next to the .exe | Where models are stored |
| `use_gpu` | `true` | Use the graphics card |
| `overlay` | `true` | Show the recording pill |
| `label_entries` | `true` | Add "dictation"/"quick note" to headings |
| `microphone` | Windows default | Part of an input device's name |

## Building

See [Development and releases](../DEVELOPMENT.md) for the local checks, UI
previews, pull request workflow, and manual Windows builds.

```
cargo build --release --manifest-path src-tauri/Cargo.toml                # Vulkan (needs the Vulkan SDK)
cargo build --release --manifest-path src-tauri/Cargo.toml --no-default-features --features cuda  # CUDA
cargo test --manifest-path src-tauri/Cargo.toml --no-default-features --features cpu
```

`legacy-python/` holds the first Python version, kept for reference.
