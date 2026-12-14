# Voice Journal design and feature review

## What changed after comparing the screens

The editorial direction put the writing first. The desktop direction emphasized
predictable controls in a narrow window. We compared the two using the same
multi-line entries at 1080 × 740 and 700 × 420.

- **Journal** uses Georgia for prose. Both typefaces fit the same number of lines
  in the compact reading pane. The serif version gave the longer entry a more
  balanced final line at full size. Metadata stays in Segoe, with separators
  between the timestamp, capture type and duration.
- **Today** keeps Segoe for scanning. Both two-line versions cut off words at
  minimum width. A third line and a shorter gap kept both sample excerpts
  readable. Placing Edit alongside the title and Snooze next to the time made
  room for the repeat schedule.
- **Navigation** collapses from 194 to 64 pixels at minimum width, giving 130
  pixels back to the journal. The full sidebar returns above 880 pixels.
  Settings actions sit outside the scrolling fields.

The design draws on [Bear's typography options](https://bear.app/faq/typography-options/)
and [Windows navigation guidance](https://learn.microsoft.com/en-us/windows/apps/develop/ui/controls/navigationview).
These comparisons used synthetic data. Live use with a long journal and larger
system text remains worth testing.

## Ranked feature candidates

These are proposals. The ordering weighs everyday usefulness, privacy and
implementation risk. Each can work locally.

1. **Add to Today**. Give an untimed task a place in today's plan without
   requiring an alarm. Store a local date on the task. At midnight the task
   stays open in Tasks and leaves Today. Unpinning should preserve reminders.
   Try this before building a full planner. See [Microsoft To Do's My Day](https://support.microsoft.com/en-us/todo/my-day-and-suggestions).
2. **Recover failed recordings**. Review could list files already kept in
   `_unsaved_audio`. Let the user listen, retry locally, check the transcript
   and save once. Prevent duplicate entries or reminders on retry. Keep normal
   audio retention unchanged. [Day One audio playback](https://dayoneapp.com/guides/tips-and-tutorials/audio-recording/)
   is the reference for listening. Recovery is a Voice Journal proposal.
3. **Pin journal entries**. Save a persistent shortcut to a specific passage.
   Verify it survives edits, duplicate timestamps and external Markdown changes.
   Use “Pin entry” for this permanent action and “Add to Today” for the daily one.
   See [Bear's pinning controls](https://bear.app/faq/pin-notes-and-tags/).
4. **Separate deadlines from reminders**. Allow a Friday deadline and a
   Thursday alert. Preserve existing alarm times during migration and clarify
   which date a snooze changes. See [Microsoft To Do dates and reminders](https://support.microsoft.com/en-gb/todo/add-due-dates-and-reminders-in-microsoft-to-do?nochrome=true).
5. **Reschedule overdue tasks together**. Preview affected items and dates
   before applying changes. Preserve local clock times and recurrence rules.
   Revisit after defining deadline behavior. See [Todoist's Today view](https://www.todoist.com/help/todoist/get-started/plan-your-day-with-the-today-view-UVUXaiSs).
6. **On this day**. Offer an optional link to a past entry inside Today.
   Hide it when no matching day exists. Never put a private excerpt in a
   desktop popup. See [Day One's On This Day](https://dayoneapp.com/guides/tips-and-tutorials/on-this-day-view/).
