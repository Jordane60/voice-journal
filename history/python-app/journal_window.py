"""The journal window: browse days, read, edit and search entries, start a dictation.

Entries stay plain Markdown files (one per day) so they remain readable anywhere.
Runs on the tkinter thread owned by Overlay; create it with Overlay.call().
"""

from __future__ import annotations

import datetime as dt
import re
import tkinter as tk
from pathlib import Path
from typing import Callable

BG = "#18181b"
PANEL = "#202024"
FIELD = "#26262b"
FG = "#ececf1"
MUTED = "#9a9aa2"
ACCENT = "#f59e0b"
RED = "#ef4444"
SEL = "#3b3b44"
FONT = "Segoe UI"

DAY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class JournalWindow:
    def __init__(
        self,
        root: tk.Tk,
        journal,  # voice_journal.Journal
        is_recording: Callable[[], bool],
        toggle_recording: Callable[[], None],
        open_folder: Callable[[], None],
    ):
        self.journal = journal
        self.is_recording = is_recording
        self.toggle_recording = toggle_recording
        self.open_folder = open_folder

        self.days: list[dt.date] = []
        self.shown: list[dt.date] = []
        self.current: dt.date | None = None
        self.loaded_text = ""  # file content as last loaded or saved
        self.loaded_mtime = 0.0

        w = self.win = tk.Toplevel(root, bg=BG)
        w.title("Voice Journal")
        sw, sh = w.winfo_screenwidth(), w.winfo_screenheight()
        W, H = min(1100, sw - 120), min(760, sh - 160)
        w.geometry(f"{W}x{H}+{(sw - W) // 2}+{(sh - H) // 3}")
        w.minsize(700, 420)
        w.protocol("WM_DELETE_WINDOW", self.close)

        # ---- top bar ----
        top = tk.Frame(w, bg=BG)
        top.pack(fill="x", padx=16, pady=(14, 8))
        tk.Label(top, text="Journal", bg=BG, fg=FG, font=(FONT, 16, "bold")).pack(side="left")
        self.rec_btn = self._button(top, "●  Start dictation", self.toggle_recording)
        self.rec_btn.pack(side="right")
        self._button(top, "Open folder", self.open_folder).pack(side="right", padx=8)
        self.status = tk.Label(top, text="", bg=BG, fg=MUTED, font=(FONT, 9))
        self.status.pack(side="right", padx=12)

        body = tk.Frame(w, bg=BG)
        body.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        # ---- left: search + days ----
        left = tk.Frame(body, bg=PANEL, width=250)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)
        self.search = tk.StringVar()
        entry = tk.Entry(
            left, textvariable=self.search, bg=FIELD, fg=FG, insertbackground=FG,
            relief="flat", font=(FONT, 10),
        )
        entry.pack(fill="x", padx=10, pady=(10, 4), ipady=6)
        self._placeholder(entry, "Search entries")
        self.search.trace_add("write", lambda *_: self.refresh_days())
        self.count = tk.Label(left, text="", bg=PANEL, fg=MUTED, font=(FONT, 9), anchor="w")
        self.count.pack(fill="x", padx=12)
        self.listbox = tk.Listbox(
            left, bg=PANEL, fg=FG, selectbackground=SEL, selectforeground=FG,
            activestyle="none", relief="flat", highlightthickness=0, font=(FONT, 10),
            borderwidth=0,
        )
        self.listbox.pack(fill="both", expand=True, padx=4, pady=6)
        self.listbox.bind("<<ListboxSelect>>", self._on_select)

        # ---- right: editor ----
        right = tk.Frame(body, bg=FIELD)
        right.pack(side="left", fill="both", expand=True, padx=(12, 0))
        scroll = tk.Scrollbar(right)
        scroll.pack(side="right", fill="y")
        self.text = tk.Text(
            right, bg=FIELD, fg=FG, insertbackground=FG, relief="flat", wrap="word",
            font=(FONT, 11), padx=24, pady=18, spacing1=2, spacing3=4, undo=True,
            yscrollcommand=scroll.set, borderwidth=0, highlightthickness=0,
            selectbackground=SEL,
        )
        self.text.pack(fill="both", expand=True)
        scroll.config(command=self.text.yview)
        self.text.tag_configure("h1", font=(FONT, 17, "bold"), spacing3=10)
        self.text.tag_configure("h2", font=(FONT, 10, "bold"), foreground=ACCENT, spacing1=14)
        self.text.tag_configure("hit", background="#5b4a12")
        self.text.bind("<KeyRelease>", lambda e: self._style())
        self.text.bind("<Control-s>", lambda e: (self.save(), "break")[1])
        w.bind("<Control-f>", lambda e: entry.focus_set())

        self.refresh_days()
        self.show_day(dt.date.today() if self._today_exists() else (self.days[0] if self.days else None))
        self._poll()

    # ---- widgets ----
    def _button(self, parent, text, cmd):
        return tk.Button(
            parent, text=text, command=cmd, bg=PANEL, fg=FG, activebackground=SEL,
            activeforeground=FG, relief="flat", font=(FONT, 10), padx=14, pady=5,
            cursor="hand2", borderwidth=0,
        )

    def _placeholder(self, entry: tk.Entry, hint: str) -> None:
        # Simple placeholder without touching the StringVar used for search.
        label = tk.Label(entry, text=hint, bg=FIELD, fg=MUTED, font=(FONT, 10))

        def update(*_):
            if self.search.get() or entry.focus_get() is entry:
                label.place_forget()
            else:
                label.place(x=4, rely=0.5, anchor="w")

        entry.bind("<FocusIn>", update, add="+")
        entry.bind("<FocusOut>", update, add="+")
        self.search.trace_add("write", update)
        label.bind("<Button-1>", lambda e: entry.focus_set())
        update()

    # ---- days ----
    def _today_exists(self) -> bool:
        return self.journal.day_file(dt.date.today()).exists()

    def _scan(self) -> list[dt.date]:
        days = []
        for p in self.journal.folder.glob("*.md"):
            if DAY_RE.match(p.stem):
                try:
                    days.append(dt.date.fromisoformat(p.stem))
                except ValueError:
                    pass
        return sorted(days, reverse=True)

    def refresh_days(self) -> None:
        self.days = self._scan()
        q = self.search.get().strip().lower()
        if q:
            shown = []
            for d in self.days:
                try:
                    if q in self.journal.day_file(d).read_text(encoding="utf-8").lower():
                        shown.append(d)
                except OSError:
                    pass
        else:
            shown = list(self.days)
        self.shown = shown
        self.listbox.delete(0, "end")
        today = dt.date.today()
        for d in shown:
            label = "Today" if d == today else f"{d:%a}, {d:%b} {d.day}, {d:%Y}"
            self.listbox.insert("end", "  " + label)
        if q:
            self.count.config(text=f"{len(shown)} day{'s' if len(shown) != 1 else ''} match")
        else:
            self.count.config(text=f"{len(shown)} day{'s' if len(shown) != 1 else ''}")
        self._select_current()
        self._style()

    def _select_current(self) -> None:
        self.listbox.selection_clear(0, "end")
        if self.current in self.shown:
            i = self.shown.index(self.current)
            self.listbox.selection_set(i)
            self.listbox.see(i)

    def _on_select(self, _event) -> None:
        sel = self.listbox.curselection()
        if sel:
            day = self.shown[sel[0]]
            if day != self.current:
                self.save()
                self.show_day(day)

    # ---- editor ----
    def _dirty(self) -> bool:
        return self.current is not None and self.text.get("1.0", "end-1c") != self.loaded_text

    def show_day(self, day: dt.date | None, scroll_end: bool = False) -> None:
        self.current = day
        self.text.delete("1.0", "end")
        self.loaded_text, self.loaded_mtime = "", 0.0
        if day is not None:
            path = self.journal.day_file(day)
            if path.exists():
                self.loaded_text = path.read_text(encoding="utf-8")
                self.loaded_mtime = path.stat().st_mtime
            self.text.insert("1.0", self.loaded_text)
        self.text.edit_reset()
        self._style()
        self._select_current()
        if scroll_end:
            self.text.see("end")
        self._set_status("")

    def _style(self) -> None:
        t = self.text
        for tag in ("h1", "h2", "hit"):
            t.tag_remove(tag, "1.0", "end")
        last = int(t.index("end-1c").split(".")[0])
        for n in range(1, last + 1):
            line = t.get(f"{n}.0", f"{n}.end")
            if line.startswith("## "):
                t.tag_add("h2", f"{n}.0", f"{n}.end")
            elif line.startswith("# "):
                t.tag_add("h1", f"{n}.0", f"{n}.end")
        q = self.search.get().strip()
        if q:
            start = "1.0"
            while True:
                pos = t.search(q, start, stopindex="end", nocase=True)
                if not pos:
                    break
                end = f"{pos}+{len(q)}c"
                t.tag_add("hit", pos, end)
                start = end

    def save(self) -> None:
        if not self._dirty():
            return
        path = self.journal.day_file(self.current)
        edited = self.text.get("1.0", "end-1c")
        with self.journal._lock:
            # A capture may have been appended since we loaded the file. Captures
            # only ever add to the end, so keep that new tail after your edits.
            disk = path.read_text(encoding="utf-8") if path.exists() else ""
            tail = disk[len(self.loaded_text):] if disk.startswith(self.loaded_text) else ""
            merged = edited + (("\n" if not edited.endswith("\n") else "") + tail.lstrip("\n") if tail else "")
            path.write_text(merged, encoding="utf-8")
        self.loaded_text = merged
        self.loaded_mtime = path.stat().st_mtime
        if tail:
            self._reload_keep_view(merged)
        self._set_status("Saved")

    def _reload_keep_view(self, content: str, scroll_end: bool = False) -> None:
        y = self.text.yview()[0]
        ins = self.text.index("insert")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", content)
        self.text.edit_reset()
        self._style()
        if scroll_end:
            self.text.see("end")
        else:
            self.text.yview_moveto(y)
            self.text.mark_set("insert", ins)

    def _set_status(self, msg: str) -> None:
        self.status.config(text=msg)
        if msg:
            self.win.after(2000, lambda: self.status.config(text="") if self.status.cget("text") == msg else None)

    # ---- live updates ----
    def _poll(self) -> None:
        if not self.win.winfo_exists():
            return
        rec = self.is_recording()
        self.rec_btn.config(
            text="■  Stop dictation" if rec else "●  Start dictation",
            fg=RED if rec else FG,
        )
        # New day files (e.g. the first capture of a new day).
        if self._scan() != self.days:
            self.refresh_days()
            if self.current is None or (
                self.current != dt.date.today() and not self._dirty() and self._today_exists()
                and self.current == (self.days[1] if len(self.days) > 1 else None)
            ):
                self.show_day(dt.date.today(), scroll_end=True)
        # New captures appended to the day being shown.
        if self.current is not None:
            path = self.journal.day_file(self.current)
            try:
                mtime = path.stat().st_mtime
            except OSError:
                mtime = 0.0
            if mtime and mtime != self.loaded_mtime:
                disk = path.read_text(encoding="utf-8")
                if not self._dirty():
                    self.loaded_text, self.loaded_mtime = disk, mtime
                    self._reload_keep_view(disk, scroll_end=True)
                    self._set_status("New entry added")
                else:
                    # You're editing; the new entry is merged in when you save.
                    self.loaded_mtime = mtime
                    self._set_status("New entry will appear when you save")
        self.win.after(1000, self._poll)

    # ---- window ----
    def show(self, day: dt.date | None = None) -> None:
        if day is not None and day != self.current:
            self.save()
            self.refresh_days()
            self.show_day(day, scroll_end=True)
        self.win.deiconify()
        self.win.lift()
        self.win.attributes("-topmost", True)
        self.win.after(200, lambda: self.win.attributes("-topmost", False))
        self.win.focus_force()

    def close(self) -> None:
        self.save()
        self.win.withdraw()
