"""Small always-on-top pill that shows recording state, a timer and the mic level.

It never takes keyboard focus, so you keep typing in whatever app you were in.
All tkinter calls happen on the thread that runs Overlay.run(); other threads
only call show_*/hide, which queue work for that thread.
"""

from __future__ import annotations

import ctypes
import queue
import sys
import time
import tkinter as tk
from typing import Callable

W, H = 320, 62
RADIUS = 22
KEY = "#ff00fe"  # transparent colour for the rounded corners
BG = "#1f1f23"
FG = "#f2f2f2"
MUTED = "#9a9aa2"
RED = "#ef4444"
AMBER = "#f59e0b"
GREEN = "#22c55e"
FONT = "Segoe UI"


def _rounded(c: tk.Canvas, x1, y1, x2, y2, r, **kw):
    pts = [
        x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
        x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
    ]
    return c.create_polygon(pts, smooth=True, **kw)


class Overlay:
    def __init__(self, state: Callable[[], dict]):
        """state() returns {"elapsed": float, "level": float} while recording."""
        self.state = state
        self.q: queue.Queue = queue.Queue()
        self.root = tk.Tk()
        self.root.withdraw()
        self.win = tk.Toplevel(self.root)
        self.win.withdraw()
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        if sys.platform == "win32":
            self.win.attributes("-transparentcolor", KEY)
            self.win.attributes("-alpha", 0.95)
        self.c = tk.Canvas(self.win, width=W, height=H, bg=KEY, highlightthickness=0)
        self.c.pack()
        _rounded(self.c, 1, 1, W - 1, H - 1, RADIUS, fill=BG, outline="#3a3a40")
        self.dot = self.c.create_oval(20, 17, 34, 31, fill=RED, outline="")
        self.title = self.c.create_text(46, 24, anchor="w", fill=FG, font=(FONT, 11, "bold"))
        self.timer = self.c.create_text(W - 20, 24, anchor="e", fill=FG, font=(FONT, 11))
        self.hint = self.c.create_text(46, 45, anchor="w", fill=MUTED, font=(FONT, 9))
        self.bar_bg = self.c.create_rectangle(20, 42, 34, 48, fill="#3a3a40", outline="")
        self.bars = [
            self.c.create_rectangle(0, 0, 0, 0, fill=RED, outline="") for _ in range(4)
        ]
        self.mode: str | None = None  # "recording", "busy", "done"
        self.hide_at = 0.0
        self.blink = 0
        self._placed = False

    # ---- called from any thread ----
    def show_recording(self, title: str, hint: str) -> None:
        self.q.put(("rec", title, hint))

    def show_busy(self, title: str, hint: str = "") -> None:
        self.q.put(("busy", title, hint))

    def show_done(self, title: str, hint: str = "", ok: bool = True) -> None:
        self.q.put(("done", title, hint, ok))

    def hide(self) -> None:
        self.q.put(("hide",))

    def stop(self) -> None:
        self.q.put(("quit",))

    def call(self, fn: Callable[[], None]) -> None:
        """Run fn on the UI thread (for other windows sharing this Tk root)."""
        self.q.put(("call", fn))

    # ---- UI thread ----
    def _place(self) -> None:
        sw, sh = self.win.winfo_screenwidth(), self.win.winfo_screenheight()
        self.win.geometry(f"{W}x{H}+{(sw - W) // 2}+{sh - H - 110}")
        if sys.platform == "win32" and not self._placed:
            self.win.update_idletasks()
            hwnd = ctypes.windll.user32.GetParent(self.win.winfo_id())
            GWL_EXSTYLE = -20
            style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            # WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW | WS_EX_TOPMOST
            style |= 0x08000000 | 0x00000080 | 0x00000008
            ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)
        self._placed = True

    def _show(self) -> None:
        self._place()
        self.win.deiconify()
        self.win.lift()

    def _set_level(self, level: float, color: str) -> None:
        # Four bars under the dot, scaled from RMS level.
        loud = min(1.0, level * 12)
        for i, b in enumerate(self.bars):
            h = 2 + loud * (8 + i * 3) * (0.6 + 0.4 * ((i + self.blink) % 2))
            x = 20 + i * 4
            self.c.coords(b, x, 50 - h, x + 2, 50)
            self.c.itemconfigure(b, fill=color, state="normal")
        self.c.itemconfigure(self.bar_bg, state="hidden")

    def _hide_level(self) -> None:
        for b in self.bars:
            self.c.itemconfigure(b, state="hidden")
        self.c.itemconfigure(self.bar_bg, state="hidden")

    def _tick(self) -> None:
        try:
            while True:
                msg = self.q.get_nowait()
                kind = msg[0]
                if kind == "quit":
                    self.root.quit()
                    return
                if kind == "call":
                    try:
                        msg[1]()
                    except Exception:
                        import traceback

                        traceback.print_exc()
                    continue
                if kind == "hide":
                    self.mode = None
                    self.win.withdraw()
                    continue
                self.c.itemconfigure(self.title, text=msg[1])
                self.c.itemconfigure(self.hint, text=msg[2])
                if kind == "rec":
                    self.mode = "recording"
                    self.c.itemconfigure(self.dot, fill=RED)
                elif kind == "busy":
                    self.mode = "busy"
                    self.c.itemconfigure(self.dot, fill=AMBER)
                    self.c.itemconfigure(self.timer, text="")
                    self._hide_level()
                elif kind == "done":
                    self.mode = "done"
                    self.c.itemconfigure(self.dot, fill=GREEN if msg[3] else RED)
                    self.c.itemconfigure(self.timer, text="")
                    self._hide_level()
                    self.hide_at = time.monotonic() + (2.5 if msg[3] else 6)
                self._show()
        except queue.Empty:
            pass

        self.blink = (self.blink + 1) % 1000
        if self.mode == "recording":
            st = self.state()
            secs = int(st.get("elapsed", 0))
            self.c.itemconfigure(self.timer, text=f"{secs // 60}:{secs % 60:02d}")
            self._set_level(st.get("level", 0.0), RED)
            on = (self.blink // 10) % 2 == 0  # slow pulse
            self.c.itemconfigure(self.dot, fill=RED if on else "#7f1d1d")
        elif self.mode == "busy":
            on = (self.blink // 6) % 2 == 0
            self.c.itemconfigure(self.dot, fill=AMBER if on else "#78350f")
        elif self.mode == "done" and time.monotonic() > self.hide_at:
            self.mode = None
            self.win.withdraw()
        self.root.after(50, self._tick)

    def run(self) -> None:
        self.root.after(50, self._tick)
        self.root.mainloop()
