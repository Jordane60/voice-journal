"""Voice Journal: a Windows tray app that turns speech into daily Markdown entries.

Two capture modes, both usable for short or long input:
  * Toggle:       press the toggle hotkey once to start, again to stop.
  * Hold-to-talk: hold the hold hotkey while speaking, release to stop.

Speech is transcribed offline with faster-whisper (local Whisper).
Each day gets one file, YYYY-MM-DD.md, and each capture is appended under a
time heading.
"""

from __future__ import annotations

import ctypes
import datetime as dt
import json
import os
import queue
import subprocess
import sys
import threading
import time
import traceback
import wave
from pathlib import Path

import keyboard
import numpy as np
import pystray
import sounddevice as sd
from PIL import Image, ImageDraw

from journal_window import JournalWindow
from overlay import Overlay

APP_NAME = "Voice Journal"
SAMPLE_RATE = 16000
MIN_SECONDS = 0.6  # ignore accidental taps shorter than this

CONFIG_DIR = Path(os.environ.get("APPDATA", Path.home())) / "VoiceJournal"
CONFIG_PATH = CONFIG_DIR / "config.json"
LOG_PATH = CONFIG_DIR / "voice_journal.log"

DEFAULT_CONFIG = {
    "journal_folder": str(Path.home() / "Journal"),
    "toggle_hotkey": "ctrl+alt+j",
    "hold_hotkey": "ctrl+alt+k",
    # Whisper model used on an NVIDIA GPU: large-v3-turbo, large-v3, medium.en, ...
    "model": "large-v3-turbo",
    # Model used if no working GPU is found (large models are slow on a CPU).
    "cpu_model": "small.en",
    "language": "en",
    # "auto" uses an NVIDIA GPU when one is available, otherwise the CPU.
    "device": "auto",
    "overlay": True,  # on-screen pill with timer and mic level while recording
    "beep": False,  # short start/stop beeps (off by default; the mic can pick them up)
    "label_entries": True,  # adds "dictation" / "quick note" to each heading
    "microphone": None,  # None = Windows default input device
    # Where Whisper models are downloaded. Default: "models" next to this script.
    "model_folder": None,
}


# ----------------------------------------------------------------- helpers

def log(msg: str) -> None:
    line = f"{dt.datetime.now():%Y-%m-%d %H:%M:%S}  {msg}"
    print(line)
    try:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        with LOG_PATH.open("a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError:
        pass


def load_config() -> dict:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    cfg = dict(DEFAULT_CONFIG)
    if CONFIG_PATH.exists():
        try:
            cfg.update(json.loads(CONFIG_PATH.read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError) as e:
            log(f"Could not read config, using defaults: {e}")
    # Write back so new keys appear in the file for the user to edit.
    CONFIG_PATH.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    return cfg


def beep(freq: int, ms: int) -> None:
    if sys.platform == "win32":
        import winsound

        threading.Thread(target=winsound.Beep, args=(freq, ms), daemon=True).start()


def open_path(path: Path) -> None:
    if sys.platform == "win32":
        os.startfile(str(path))  # noqa: S606 - opening the user's own files
    else:
        subprocess.Popen(["xdg-open", str(path)])


def make_icon(color: str) -> Image.Image:
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Microphone shape: capsule body, stand and base.
    d.rounded_rectangle((22, 6, 42, 38), radius=10, fill=color)
    d.arc((14, 18, 50, 48), start=0, end=180, fill=color, width=4)
    d.line((32, 48, 32, 56), fill=color, width=4)
    d.line((22, 57, 42, 57), fill=color, width=4)
    return img


ICONS = {
    "idle": make_icon("#9aa0a6"),
    "loading": make_icon("#5f9ea0"),
    "recording": make_icon("#e53935"),
    "transcribing": make_icon("#f9a825"),
}


def fmt_duration(seconds: float) -> str:
    s = int(round(seconds))
    return f"{s // 60}:{s % 60:02d}" if s >= 60 else f"{s}s"


def normalize(audio: np.ndarray) -> np.ndarray:
    """Boost quiet recordings (e.g. a webcam mic across the desk) before Whisper."""
    peak = float(np.max(np.abs(audio))) if len(audio) else 0.0
    if 0 < peak < 0.5:
        audio = audio * min(0.9 / peak, 20.0)
    return audio.astype(np.float32)


# ----------------------------------------------------------------- journal

class Journal:
    def __init__(self, folder: Path):
        self.folder = folder
        self.folder.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def day_file(self, day: dt.date) -> Path:
        return self.folder / f"{day:%Y-%m-%d}.md"

    def append(
        self, when: dt.datetime, text: str, label: str | None, seconds: float | None = None
    ) -> Path:
        path = self.day_file(when.date())
        clock = when.strftime("%I:%M %p").lstrip("0")  # e.g. 12:22 AM
        heading = f"## {clock}"
        if label:
            heading += f" · {label}"
        if seconds is not None:
            heading += f" · {fmt_duration(seconds)}"
        with self._lock:
            new = not path.exists()
            with path.open("a", encoding="utf-8") as f:
                if new:
                    f.write(f"# {when:%A, %B} {when.day}, {when:%Y}\n\n")
                f.write(f"{heading}\n\n{text.strip()}\n\n")
        return path

    def save_failed_audio(self, when: dt.datetime, audio: np.ndarray) -> Path:
        folder = self.folder / "_unsaved_audio"
        folder.mkdir(exist_ok=True)
        path = folder / f"{when:%Y-%m-%d_%H-%M-%S}.wav"
        pcm = (np.clip(audio, -1, 1) * 32767).astype(np.int16)
        with wave.open(str(path), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SAMPLE_RATE)
            w.writeframes(pcm.tobytes())
        return path


# ----------------------------------------------------------------- recorder

class Recorder:
    def __init__(self, device=None):
        self.device = device
        self._chunks: list[np.ndarray] = []
        self._stream: sd.InputStream | None = None
        self.started_at: dt.datetime | None = None
        self.started_mono = 0.0
        self.level = 0.0  # recent RMS level, for the overlay meter

    @property
    def active(self) -> bool:
        return self._stream is not None

    def _callback(self, indata, frames, time_info, status):  # noqa: ARG002
        chunk = indata[:, 0].copy()
        self._chunks.append(chunk)
        self.level = float(np.sqrt(np.mean(chunk * chunk))) if len(chunk) else 0.0

    def start(self) -> None:
        self._chunks = []
        self.level = 0.0
        self.started_at = dt.datetime.now()
        self.started_mono = time.monotonic()
        self._stream = sd.InputStream(
            samplerate=SAMPLE_RATE,
            channels=1,
            dtype="float32",
            device=self.device,
            callback=self._callback,
        )
        self._stream.start()

    def stop(self) -> np.ndarray:
        stream, self._stream = self._stream, None
        if stream is not None:
            stream.stop()
            stream.close()
        if not self._chunks:
            return np.zeros(0, dtype=np.float32)
        return np.concatenate(self._chunks)


# ----------------------------------------------------------------- app

class VoiceJournalApp:
    def __init__(self):
        self.cfg = load_config()
        self.journal = Journal(Path(os.path.expandvars(self.cfg["journal_folder"])))
        self.recorder = Recorder(self.cfg.get("microphone"))
        self.model = None
        self.model_error: str | None = None
        self.mode: str | None = None  # "toggle" or "hold" while recording
        self.pending = 0
        self.jobs: queue.Queue = queue.Queue()
        self.state_lock = threading.Lock()
        self._last_toggle = 0.0
        self.icon = pystray.Icon(APP_NAME, ICONS["loading"], APP_NAME, self._menu())
        self.overlay = Overlay(self._overlay_state)
        self.window: JournalWindow | None = None

    def _overlay_state(self) -> dict:
        return {
            "elapsed": time.monotonic() - self.recorder.started_mono,
            "level": self.recorder.level,
        }

    # ---- tray ----
    def _menu(self) -> pystray.Menu:
        M = pystray.MenuItem
        return pystray.Menu(
            M(lambda _: self._status_text(), None, enabled=False),
            pystray.Menu.SEPARATOR,
            M("Open journal", lambda: self.open_window(), default=True),
            M(
                lambda _: "Stop dictation" if self.mode == "toggle" else "Start dictation",
                lambda: self.on_toggle(),
            ),
            M("Open journal folder", lambda: open_path(self.journal.folder)),
            M("Settings (restart to apply)", lambda: open_path(CONFIG_PATH)),
            M(
                "Start with Windows",
                lambda: self.set_autostart(not self.autostart_enabled()),
                checked=lambda _: self.autostart_enabled(),
                visible=sys.platform == "win32",
            ),
            pystray.Menu.SEPARATOR,
            M("Quit", lambda: self.quit()),
        )

    def _status_text(self) -> str:
        if self.model_error:
            return "Speech model failed to load (see log)"
        if self.model is None:
            return "Loading speech model..."
        if self.mode:
            return "Recording..."
        if self.pending:
            return f"Transcribing ({self.pending})..."
        t, h = self.cfg["toggle_hotkey"], self.cfg["hold_hotkey"]
        return f"Ready: {t.upper()} toggle, hold {h.upper()}"

    def refresh(self) -> None:
        if self.mode:
            key = "recording"
        elif self.pending:
            key = "transcribing"
        elif self.model is None:
            key = "loading"
        else:
            key = "idle"
        self.icon.icon = ICONS[key]
        self.icon.title = f"{APP_NAME}: {self._status_text()}"
        self.icon.update_menu()

    def notify(self, msg: str) -> None:
        log(msg)
        try:
            self.icon.notify(msg, APP_NAME)
        except Exception:  # notifications are best-effort
            pass

    # ---- autostart (HKCU Run key, no admin needed) ----
    RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"

    def _launch_command(self) -> str:
        exe = Path(sys.executable)
        pythonw = exe.with_name("pythonw.exe")
        if pythonw.exists():
            exe = pythonw
        return f'"{exe}" "{Path(__file__).resolve()}"'

    def autostart_enabled(self) -> bool:
        if sys.platform != "win32":
            return False
        import winreg

        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self.RUN_KEY) as k:
                winreg.QueryValueEx(k, APP_NAME)
                return True
        except OSError:
            return False

    def set_autostart(self, enable: bool) -> None:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, self.RUN_KEY, 0, winreg.KEY_SET_VALUE
        ) as k:
            if enable:
                winreg.SetValueEx(k, APP_NAME, 0, winreg.REG_SZ, self._launch_command())
            else:
                try:
                    winreg.DeleteValue(k, APP_NAME)
                except OSError:
                    pass
        self.icon.update_menu()

    # ---- capture ----
    def start_recording(self, mode: str) -> None:
        with self.state_lock:
            if self.mode is not None:
                return
            try:
                self.recorder.start()
            except Exception as e:
                self.notify(f"Could not open the microphone: {e}")
                return
            self.mode = mode
        if self.cfg["beep"]:
            beep(880, 90)
        if self.cfg.get("overlay", True):
            if mode == "toggle":
                hint = f"{self.cfg['toggle_hotkey'].upper()} again to stop"
                self.overlay.show_recording("Dictating", hint)
            else:
                self.overlay.show_recording("Quick note", "Release to stop")
        self.refresh()

    def stop_recording(self) -> None:
        with self.state_lock:
            if self.mode is None:
                return
            mode, self.mode = self.mode, None
            started = self.recorder.started_at or dt.datetime.now()
            audio = self.recorder.stop()
        if self.cfg["beep"]:
            beep(660, 90)
        seconds = len(audio) / SAMPLE_RATE
        log(f"Recorded {seconds:.1f}s ({mode})")
        if seconds < MIN_SECONDS:
            self.overlay.hide()
            self.refresh()
            return
        if self.cfg.get("overlay", True):
            self.overlay.show_busy("Transcribing...", f"{fmt_duration(seconds)} of audio")
        with self.state_lock:
            self.pending += 1
        self.refresh()
        self.jobs.put((started, audio, mode))

    def on_toggle(self) -> None:
        now = time.monotonic()
        if now - self._last_toggle < 0.4:  # ignore key auto-repeat
            return
        self._last_toggle = now
        if self.mode == "toggle":
            self.stop_recording()
        elif self.mode is None:
            self.start_recording("toggle")

    def on_hold(self) -> None:
        if self.mode is not None:
            return
        self.start_recording("hold")
        if self.mode != "hold":
            return
        # Stop as soon as any key of the hold combination is released.
        keys = [k.strip() for k in self.cfg["hold_hotkey"].split("+")]
        threading.Thread(target=self._watch_hold_release, args=(keys,), daemon=True).start()

    def _watch_hold_release(self, keys: list[str]) -> None:
        while self.mode == "hold":
            if not all(keyboard.is_pressed(k) for k in keys):
                self.stop_recording()
                return
            time.sleep(0.03)

    # ---- transcription ----
    def load_model(self) -> None:
        try:
            from faster_whisper import WhisperModel

            device = self.cfg["device"]
            if device == "auto":
                try:
                    import ctranslate2

                    device = "cuda" if ctranslate2.get_cuda_device_count() > 0 else "cpu"
                except Exception:
                    device = "cpu"
            compute = "float16" if device == "cuda" else "int8"
            root = self.cfg.get("model_folder") or str(Path(__file__).resolve().parent / "models")
            model_name = self.cfg["model"] if device == "cuda" else self.cfg["cpu_model"]
            log(f"Loading Whisper model {model_name} on {device} ({compute})")
            try:
                self.model = WhisperModel(
                    model_name, device=device, compute_type=compute, download_root=root
                )
            except Exception as e:
                if device != "cuda":
                    raise
                # GPU found but CUDA libraries missing: fall back to the CPU.
                log(f"GPU load failed ({e}); falling back to CPU")
                self.model = WhisperModel(
                    self.cfg["cpu_model"], device="cpu", compute_type="int8", download_root=root
                )
            self.notify("Ready. " + self._status_text().removeprefix("Ready: "))
        except Exception as e:
            self.model_error = str(e)
            log("Model load failed:\n" + traceback.format_exc())
            self.notify(f"Speech model failed to load: {e}")
        self.refresh()

    def worker(self) -> None:
        while True:
            job = self.jobs.get()
            if job is None:
                return
            started, audio, mode = job
            try:
                while self.model is None and self.model_error is None:
                    time.sleep(0.2)
                if self.model is None:
                    raise RuntimeError(self.model_error)
                segments, _info = self.model.transcribe(
                    normalize(audio),
                    language=self.cfg.get("language") or None,
                    beam_size=5,
                    # Long dictation: don't let one misheard part derail the rest.
                    condition_on_previous_text=False,
                    vad_filter=True,
                    # Gentle silence trimming so quiet speech and pauses are kept.
                    vad_parameters={
                        "threshold": 0.3,
                        "min_silence_duration_ms": 1500,
                        "speech_pad_ms": 500,
                    },
                )
                text = " ".join(s.text.strip() for s in segments).strip()
                if text:
                    label = None
                    if self.cfg.get("label_entries"):
                        label = "dictation" if mode == "toggle" else "quick note"
                    path = self.journal.append(started, text, label, len(audio) / SAMPLE_RATE)
                    log(f"Saved {len(text)} chars to {path.name}")
                    preview = text if len(text) <= 42 else text[:40].rstrip() + "..."
                    self._overlay_done("Saved to journal", preview)
                else:
                    log("No speech detected; nothing saved")
                    self._overlay_done("No speech heard", "Nothing was saved", ok=False)
            except Exception as e:
                saved = self.journal.save_failed_audio(started, audio)
                log("Transcription failed:\n" + traceback.format_exc())
                self.notify(f"Transcription failed ({e}). Audio kept at {saved.name}")
                self._overlay_done("Transcription failed", "Audio kept in _unsaved_audio", ok=False)
            finally:
                with self.state_lock:
                    self.pending -= 1
                self.refresh()

    def _overlay_done(self, title: str, hint: str, ok: bool = True) -> None:
        # Don't cover a recording that started while this one was transcribing.
        if self.cfg.get("overlay", True) and self.mode is None:
            self.overlay.show_done(title, hint, ok)

    # ---- misc ----
    def open_window(self, day: dt.date | None = None) -> None:
        def show():
            if self.window is None or not self.window.win.winfo_exists():
                self.window = JournalWindow(
                    self.overlay.root,
                    self.journal,
                    is_recording=lambda: self.mode is not None,
                    toggle_recording=self.on_toggle,
                    open_folder=lambda: open_path(self.journal.folder),
                )
            self.window.show(day)

        self.overlay.call(show)

    def quit(self) -> None:
        if self.mode:
            self.stop_recording()
        self.jobs.put(None)
        keyboard.unhook_all()
        self.icon.stop()
        if self.window is not None:
            self.overlay.call(self.window.save)
        self.overlay.stop()

    def run(self) -> None:
        keyboard.add_hotkey(self.cfg["toggle_hotkey"], self.on_toggle)
        keyboard.add_hotkey(self.cfg["hold_hotkey"], self.on_hold)
        threading.Thread(target=self.load_model, daemon=True).start()
        threading.Thread(target=self.worker, daemon=True).start()
        # The tray icon runs on its own thread; the overlay owns the main thread.
        self.icon.run_detached()
        self.icon.visible = True
        self.overlay.run()


def add_cuda_dll_dirs() -> None:
    """Let ctranslate2 find the cuBLAS/cuDNN DLLs installed by pip."""
    if sys.platform != "win32":
        return
    import site

    for base in site.getsitepackages():
        nvidia = Path(base) / "nvidia"
        if not nvidia.is_dir():
            continue
        for bin_dir in nvidia.glob("*/bin"):
            os.add_dll_directory(str(bin_dir))
            os.environ["PATH"] = str(bin_dir) + os.pathsep + os.environ.get("PATH", "")


def single_instance() -> bool:
    if sys.platform != "win32":
        return True
    ctypes.windll.kernel32.CreateMutexW(None, False, "VoiceJournalSingleInstance")
    return ctypes.windll.kernel32.GetLastError() != 183  # ERROR_ALREADY_EXISTS


if __name__ == "__main__":
    if not single_instance():
        sys.exit(0)
    add_cuda_dll_dirs()
    try:
        VoiceJournalApp().run()
    except Exception:
        log("Fatal error:\n" + traceback.format_exc())
        raise
