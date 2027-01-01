# Briefing for an agent coordinating work on Voice Journal

Status as of January 1, 2027. Check Git and GitHub before relying on anything
about open work.

## The product

A Windows journal that turns speech into text, with everything running on the
user's PC. Two ways to capture: press once to start and again to stop
(`Ctrl+Alt+J`), or hold to talk (`Ctrl+Alt+K`). Entries are plain Markdown, one
file per day. Out of scope from the start: text to speech, cloud sync and AI
editing.

The current app has since grown tasks, reminders, search, a calendar and quick
typed capture. The root `README.md` and `docs/guide.md` describe it.

## How it got here

1. A Python tray app (faster-whisper), with a recording pill and later a
   journal window. See `history/python-app-zip/`, then `history/python-app/`.
2. A rewrite in Rust with Tauri and whisper.cpp. This is the app on `main`.
3. Feature and design work through pull requests, up to version 0.2.0.
4. A separate design exploration for ambient "always visible" scenes and a
   reading window, as clickable mockups. None of these scenes are in the app.

## Where things are

| Path | Contents |
|---|---|
| `src-tauri/`, `ui/` | The app: Rust backend and plain HTML, CSS and JavaScript |
| `DEVELOPMENT.md`, `AGENTS.md` | Build, test and branch rules. Read both first |
| `docs/design-and-feature-review.md` | Earlier design comparisons and ranked features |
| `history/` | Mockups, Loom source and Python versions (see its `README.md`) |

## Where the design exploration stands

The idea the owner liked: one app with a choice of always-visible scenes, each
with its own hover view, all opening into one shared reading window. The goal is
a first set of 6 to 8 scenes, then to stop iterating.

- **Working set:** Loom, Tape deck (`Reels`), Groove (`Groove2`), Meadow
  (`Meadow2`), Voice tide (`Tidewater`), Pond, Little street (`Street`) and Rose
  window (`Glass`). These were waiting for the owner's review.
- **Voice tide:** the simple commit-graph squares are the preferred style, with
  water as a second.
- **Loom:** three versions exist (`LoomOld` original, `Loom` 3D rebuild,
  `LoomCalm` in between). No pick yet. The rebuild felt "a bit overcooked".
  Voice level is simulated, and speed on real hardware is untested.
- **Later or dropped:** Marble jar is next batch. Shelf is parked,
  Constellations parked and Shoreline dropped. Poster wall, Receipt and Loud
  clock were rejected.
- **Not decided:** which reading window (`Lens2`, Headlines in `Main`, or
  `Skylight`) and which scenes get built first.

## What the owner values

- Beautiful and useful every day. Nothing that is fun once and then a gimmick.
- Calm while dictating, and not much text on screen at once.
- Windows are rarely full screen. Design for tiled and second-monitor layouts.
- A screen overlay is welcome. Beeps are not. Times use the 12-hour clock.
- Keep old versions. Put a big change in a new file beside the old one.
- Critique and polish your own work before showing it.
- The owner often reviews mockups on an Android phone, so link each mockup
  directly instead of linking the whole canvas.

## Rules that protect the owner

- Journal entries are irreplaceable. An early build overwrote a day's entries.
  Test only with made-up data in a separate folder.
- This repository is public. Keep journal text, recordings, machine details and
  local settings out of it.
- Change `main` through a reviewed pull request.

## Open work

Pull requests open on January 1, 2027:

- #15: the project's origin story in the README.
- #16: keep dictated text after an unclosed bracket.
- #17: ignore hidden entry markers in history search.
