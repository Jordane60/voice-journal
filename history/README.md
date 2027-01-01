# Project history

A snapshot taken on January 1, 2027, kept on this branch for reference. AI agents
coordinating work on the project should start with [ORCHESTRATOR.md](ORCHESTRATOR.md). The app
itself is everything outside this folder, as it was on `main` at the time.
All journal text in the mockups is made-up sample content.

| Folder | What it holds |
|---|---|
| `mockups/boards/` | Every board on the design canvas, including the earlier versions (names ending in `Old`) and the calmer Loom. `canvas.json` holds titles, pages and layout. |
| `mockups/build-scripts/` | The Python scripts that generated the boards, round by round. |
| `loom/` | Loom scene source: physics engine, build script, original board and a screenshot. |
| `python-app/` | The last Python version of the app, with the journal window. |
| `python-app-zip/` | The earlier Python version that was packaged as a zip, before the journal window. |

The `.dc.html` boards use the design canvas's own runtime, so they are kept as
source and may not work if opened directly in a browser.

The app's Rust history is in the Git log and in the other branches.
`legacy-python/`, outside this folder, is the Python version as `main` kept it.
