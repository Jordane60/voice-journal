//! Voice Journal: an offline speech-to-text journal for Windows.
//!
//! * Toggle hotkey: press once to start, again to stop (long dictation).
//! * Hold hotkey: hold while speaking, release to stop (quick notes).
//! * Speech is transcribed locally by whisper.cpp on the GPU.
//! * Each day is one Markdown file; each capture goes under a time heading.

#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod audio;
mod config;
mod journal;
mod search;
mod recovery;
mod shutdown;
mod pins;
mod settings;
mod tasks;
mod transcribe;

use audio::{Recorder, WHISPER_RATE};
use chrono::{DateTime, Local};
use config::Config;
use journal::{DayInfo, DayText, Journal};
use serde::Serialize;
use std::io::Write;
use std::str::FromStr;
use std::sync::atomic::{AtomicBool, AtomicU64, AtomicUsize, Ordering};
use std::sync::mpsc::{channel, Sender};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};
use tauri::image::Image;
#[cfg(not(windows))]
use tauri::menu::{CheckMenuItem, Menu, MenuItem, PredefinedMenuItem};
use tauri::tray::{MouseButton, MouseButtonState, TrayIcon, TrayIconBuilder, TrayIconEvent};
use tauri::{AppHandle, Emitter, Manager, PhysicalPosition, WebviewUrl, WebviewWindowBuilder, Wry};
use tauri_plugin_autostart::ManagerExt as _;
use tauri_plugin_global_shortcut::{GlobalShortcutExt, Shortcut, ShortcutState};

const MIN_SECONDS: f32 = 0.6;
const OVERLAY_W: f64 = 376.0;
const OVERLAY_H: f64 = 62.0;
const REMINDER_W: f64 = 364.0;
const REMINDER_H: f64 = 204.0;
#[cfg(windows)]
const TRAY_MENU_W: f64 = 284.0;
#[cfg(windows)]
const TRAY_MENU_H: f64 = 300.0;

pub fn log(msg: &str) {
    let line = format!("{}  {msg}\n", Local::now().format("%Y-%m-%d %H:%M:%S"));
    eprint!("{line}");
    let _ = std::fs::create_dir_all(config::config_dir());
    if let Ok(mut f) = std::fs::OpenOptions::new()
        .create(true)
        .append(true)
        .open(config::config_dir().join("voice_journal.log"))
    {
        let _ = f.write_all(line.as_bytes());
    }
}

/// Sends whisper.cpp / ggml messages (GPU device, model load steps, errors)
/// to our log file, so problems on the user's PC can be diagnosed.
struct WhisperLog;
impl log::Log for WhisperLog {
    fn enabled(&self, m: &log::Metadata) -> bool {
        m.level() <= log::Level::Info
    }
    fn log(&self, r: &log::Record) {
        if self.enabled(r.metadata()) {
            let msg = r.args().to_string();
            let msg = msg.trim();
            if !msg.is_empty() {
                crate::log(&format!("[whisper {}] {msg}", r.level()));
            }
        }
    }
    fn flush(&self) {}
}
static WHISPER_LOG: WhisperLog = WhisperLog;

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
enum Mode {
    Toggle,
    Hold,
}

#[derive(Clone, Serialize, Default)]
struct OverlayMsg {
    generation: u64,
    kind: String, // "rec" | "busy" | "done" | "hide"
    title: String,
    hint: String,
    ok: bool,
    action: Option<OverlayAction>,
}

#[derive(Clone, Serialize)]
struct OverlayAction {
    label: &'static str,
    target: Destination,
}

#[derive(Clone, Serialize)]
#[serde(tag = "kind", content = "value", rename_all = "snake_case")]
enum Destination {
    View(&'static str),
    Entry(tasks::Entry),
    Task(u64),
}

#[derive(Clone, Serialize)]
struct Status {
    recording: bool,
    pending: usize,
    model: String,
    toggle_hotkey: String,
    hold_hotkey: String,
    journal_hotkey: String,
    quick_hotkey: String,
    testing_mic: bool,
    audio_at_risk: bool,
}

fn make_status(st: &State) -> Status {
    Status {
        recording: st.mode.lock().unwrap().is_some(),
        pending: st.pending.load(Ordering::SeqCst),
        model: st.model.lock().unwrap().clone(),
        toggle_hotkey: pretty_hotkey(&st.cfg.toggle_hotkey),
        hold_hotkey: pretty_hotkey(&st.cfg.hold_hotkey),
        journal_hotkey: pretty_hotkey(&st.cfg.journal_hotkey),
        quick_hotkey: pretty_hotkey(&st.cfg.quick_hotkey),
        testing_mic: st.mic_testing.load(Ordering::SeqCst),
        audio_at_risk: !st.unsaved_recordings.lock().unwrap().is_empty(),
    }
}

struct Job {
    preview: Option<Sender<Result<String, String>>>,
    started: DateTime<Local>,
    audio: Vec<f32>,
    mode: Mode,
}

struct TrayHandles {
    tray: TrayIcon<Wry>,
    #[cfg(not(windows))]
    status: MenuItem<Wry>,
    #[cfg(not(windows))]
    toggle: MenuItem<Wry>,
}

#[cfg(windows)]
struct TrayLayout {
    height: f64,
    anchor: Option<PhysicalPosition<f64>>,
}

struct State {
    cfg: Config,
    journal: Journal,
    tasks: tasks::Tasks,
    requested_view: Mutex<Option<Destination>>,
    rec: Recorder,
    capture_rules: Mutex<config::CaptureRules>,
    microphone: Mutex<Option<String>>,
    mic_testing: AtomicBool,
    test_reminder: Mutex<Option<DateTime<Local>>>,
    unsaved_recordings: Mutex<Vec<recovery::UnsavedRecording>>,
    shutdown: Mutex<Option<shutdown::Request>>,
    quick_opening: AtomicBool,
    mode: Mutex<Option<Mode>>,
    started: Mutex<(Instant, DateTime<Local>)>,
    last_toggle: Mutex<Instant>,
    pending: AtomicUsize,
    model: Mutex<String>, // "" when ready, otherwise a status line
    jobs: Mutex<Sender<Job>>,
    overlay_last: Mutex<OverlayMsg>,
    overlay_gen: AtomicU64,
    tray: Mutex<Option<TrayHandles>>,
    #[cfg(windows)]
    tray_layout: Mutex<TrayLayout>,
    toggle_sc: Option<Shortcut>,
    hold_sc: Option<Shortcut>,
    quick_sc: Option<Shortcut>,
    journal_sc: Option<Shortcut>,
}

type S = Arc<State>;

fn state(app: &AppHandle) -> S {
    app.state::<S>().inner().clone()
}

// ------------------------------------------------------------------ overlay

fn overlay(app: &AppHandle, kind: &str, title: &str, hint: &str, ok: bool) {
    show_overlay(app, OverlayMsg {
        kind: kind.into(), title: title.into(), hint: hint.into(), ok, ..Default::default()
    });
}

fn show_overlay(app: &AppHandle, mut msg: OverlayMsg) {
    let st = state(app);
    if !st.cfg.overlay {
        return;
    }
    let gen = {
        let mut last = st.overlay_last.lock().unwrap();
        msg.generation = st.overlay_gen.fetch_add(1, Ordering::SeqCst) + 1;
        *last = msg.clone();
        msg.generation
    };
    let Some(win) = app.get_webview_window("overlay") else { return };
    if msg.kind == "hide" {
        // Stop the recording timer even when a short capture skips transcription.
        let _ = win.emit_to("overlay", "overlay", &msg);
        let _ = win.hide();
        return;
    }
    place_overlay(&win);
    let _ = win.emit_to("overlay", "overlay", &msg);
    let _ = win.show();
    if msg.kind == "done" {
        let app = app.clone();
        let delay = if msg.action.is_some() || !msg.ok { 6500 } else { 2500 };
        std::thread::spawn(move || {
            std::thread::sleep(Duration::from_millis(delay));
            let st = state(&app);
            if st.overlay_gen.compare_exchange(gen, gen + 1, Ordering::SeqCst, Ordering::SeqCst).is_ok() {
                if let Some(w) = app.get_webview_window("overlay") {
                    let _ = w.hide();
                }
            }
        });
    }
}

/// Bottom-centre of the monitor the cursor is on, above the taskbar.
fn place_overlay(win: &tauri::WebviewWindow) {
    let monitor = win
        .cursor_position()
        .ok()
        .and_then(|p| win.monitor_from_point(p.x, p.y).ok().flatten())
        .or_else(|| win.primary_monitor().ok().flatten());
    if let Some(m) = monitor {
        let scale = m.scale_factor();
        let area = m.work_area();
        let w = (OVERLAY_W * scale) as i32;
        let h = (OVERLAY_H * scale) as i32;
        let x = area.position.x + (area.size.width as i32 - w) / 2;
        let y = area.position.y + area.size.height as i32 - h - (48.0 * scale) as i32;
        let _ = win.set_position(PhysicalPosition::new(x, y));
    }
}

// ------------------------------------------------------------------ capture

fn start_recording(app: &AppHandle, mode: Mode) {
    let st = state(app);
    {
        let mut m = st.mode.lock().unwrap();
        if m.is_some()
            || st.mic_testing.load(Ordering::SeqCst)
            || st.shutdown.lock().unwrap().is_some()
        {
            return;
        }
        if let Err(e) = st.rec.start(st.microphone.lock().unwrap().clone()) {
            drop(m);
            log(&format!("Could not open the microphone: {e}"));
            overlay(app, "done", "Microphone problem", &e, false);
            return;
        }
        *m = Some(mode);
        *st.started.lock().unwrap() = (Instant::now(), Local::now());
    }
    match mode {
        Mode::Toggle => {
            let hint = format!("{} again to stop", pretty_hotkey(&st.cfg.toggle_hotkey));
            overlay(app, "rec", "Dictating", &hint, true);
        }
        Mode::Hold => overlay(app, "rec", "Quick note", "Release to stop", true),
    }
    // Feed the overlay's level meter while recording.
    let app2 = app.clone();
    std::thread::spawn(move || {
        let st = state(&app2);
        while st.mode.lock().unwrap().is_some() {
            let _ = app2.emit_to("overlay", "level", st.rec.level());
            std::thread::sleep(Duration::from_millis(50));
        }
    });
    refresh(app);
}

fn stop_recording(app: &AppHandle) {
    let st = state(app);
    let (mode, audio, started) = {
        let mut m = st.mode.lock().unwrap();
        let Some(mode) = m.take() else { return };
        let audio = st.rec.stop();
        if audio.len() as f32 / WHISPER_RATE as f32 >= MIN_SECONDS {
            st.pending.fetch_add(1, Ordering::SeqCst);
        }
        (mode, audio, st.started.lock().unwrap().1)
    };
    let secs = audio.len() as f32 / WHISPER_RATE as f32;
    log(&format!("Recorded {secs:.1}s ({mode:?})"));
    if secs < MIN_SECONDS {
        overlay(app, "hide", "", "", true);
        refresh(app);
        return;
    }
    let hint = format!("{} of audio", journal::fmt_duration(secs));
    let model = st.model.lock().unwrap().clone();
    if model.is_empty() {
        overlay(app, "busy", "Transcribing...", &hint, true);
    } else {
        overlay(app, "busy", "Waiting for speech model...", &model, true);
    }
    if let Err(error) = st.jobs.lock().unwrap().send(Job { started, audio, mode, preview: None }) {
        recover_capture(app, error.0, "Transcription unavailable");
        st.pending.fetch_sub(1, Ordering::SeqCst);
    }
    refresh(app);
}

fn toggle(app: &AppHandle) {
    let st = state(app);
    {
        let mut last = st.last_toggle.lock().unwrap();
        if last.elapsed() < Duration::from_millis(400) {
            return; // key auto-repeat
        }
        *last = Instant::now();
    }
    let mode = *st.mode.lock().unwrap();
    match mode {
        Some(Mode::Toggle) => stop_recording(app),
        None => start_recording(app, Mode::Toggle),
        Some(Mode::Hold) => {}
    }
}

fn pretty_hotkey(s: &str) -> String {
    s.split('+')
        .map(|p| {
            let p = p.trim();
            let mut c = p.chars();
            match c.next() {
                Some(f) => f.to_uppercase().collect::<String>() + c.as_str(),
                None => String::new(),
            }
        })
        .collect::<Vec<_>>()
        .join("+")
}

// ------------------------------------------------------------------ worker

fn worker(app: AppHandle, rx: std::sync::mpsc::Receiver<Job>) {
    let st = state(&app);
    let dir = st.cfg.model_dir();
    let name = st.cfg.model.clone();
    let set_model = |s: &str| {
        *st.model.lock().unwrap() = s.to_string();
        refresh(&app);
    };

    let mut downloading = false;
    let loaded = transcribe::ensure_model(&dir, &name, |p| {
        if !downloading {
            downloading = true;
            log("Downloading speech model (one time)");
        }
        let line = format!("Downloading speech model {:.0}%", p * 100.0);
        set_model(&line);
        if st.mode.lock().unwrap().is_none() && st.pending.load(Ordering::SeqCst) == 0 {
            overlay(&app, "busy", "Downloading speech model", &format!("{:.0}% · one-time setup", p * 100.0), true);
        }
    })
    .and_then(|path| {
        set_model("Loading speech model...");
        log(&format!("Loading {} (GPU: {})", path.display(), st.cfg.use_gpu));
        let t0 = Instant::now();
        // Watchdog: say so in the log and the overlay if loading hangs.
        let app_w = app.clone();
        std::thread::spawn(move || {
            std::thread::sleep(Duration::from_secs(90));
            let st = state(&app_w);
            if st.model.lock().unwrap().starts_with("Loading") {
                log("Model still loading after 90 s; it may be stuck. Quit and restart the app.");
                *st.model.lock().unwrap() = "Speech model stuck loading: quit and restart".into();
                refresh(&app_w);
                overlay(&app_w, "done", "Speech model stuck loading", "Quit from the tray and start again", false);
            }
        });
        let t = match transcribe::Transcriber::load(&path, st.cfg.use_gpu, &st.cfg.language) {
            Ok(t) => t,
            Err(e) if st.cfg.use_gpu => {
                log(&format!("GPU load failed ({e}); using the CPU"));
                transcribe::Transcriber::load(&path, false, &st.cfg.language)?
            }
            Err(e) => return Err(e),
        };
        log(&format!("Loaded {} in {:.1}s", path.display(), t0.elapsed().as_secs_f32()));
        Ok(t)
    });

    let transcriber = match loaded {
        Ok(t) => {
            set_model("");
            if downloading && st.mode.lock().unwrap().is_none() && st.pending.load(Ordering::SeqCst) == 0 {
                overlay(&app, "done", "Ready", "Speech model downloaded", true);
            }
            Some(t)
        }
        Err(e) => {
            log(&format!("Speech model failed: {e:#}"));
            set_model("Speech model failed to load (see log)");
            overlay(&app, "done", "Speech model failed", "See voice_journal.log", false);
            None
        }
    };

    while let Ok(job) = rx.recv() {
        let secs = job.audio.len() as f32 / WHISPER_RATE as f32;
        let result = match &transcriber {
            Some(t) => {
                let mut audio = job.audio.clone();
                audio::normalize(&mut audio);
                let t0 = Instant::now();
                let r = t.transcribe(&audio);
                log(&format!("Transcribed {secs:.1}s in {:.1}s", t0.elapsed().as_secs_f32()));
                r
            }
            None => Err(anyhow::anyhow!("speech model not loaded")),
        };
        if let Some(reply) = job.preview.as_ref() {
            let _ = reply.send(result.map_err(|e| e.to_string()));
            st.pending.fetch_sub(1, Ordering::SeqCst);
            refresh(&app);
            continue;
        }
        match result {
            Ok(text) if !text.is_empty() => {
                let label = st.cfg.label_entries.then_some(match job.mode {
                    Mode::Toggle => "dictation",
                    Mode::Hold => "quick note",
                });
                match st.journal.append(&job.started, &text, label, secs) {
                    Ok(path) => {
                        log(&format!("Saved {} chars to {}", text.len(), path.display()));
                        let date = job.started.format("%Y-%m-%d").to_string();
                        let _ = app.emit_to("main", "journal-changed", date);
                        let preview: String = if text.chars().count() > 42 {
                            text.chars().take(40).collect::<String>().trim_end().to_string() + "..."
                        } else {
                            text.clone()
                        };
                        let entry = tasks::Entry {
                            date: job.started.date_naive(),
                            heading: journal::entry_heading(&job.started, label, secs),
                            transcript: text.trim().into(),
                        };
                        let rules = st.capture_rules.lock().unwrap().clone();
                        let result = st.tasks.capture(entry.clone(), job.started, &rules);
                        match result {
                            Ok(result) if result.added > 0 || result.review > 0 => {
                                tasks_changed(&app);
                                let due = result.due.map(|due| due.format("%b %-d · %-I:%M:%S %p").to_string());
                                let tasks_target = result.first_task.filter(|_| result.added == 1)
                                    .map(Destination::Task).unwrap_or(Destination::View("tasks"));
                                if result.review > 0 {
                                    let hint = if result.added > result.review {
                                        format!("{} tasks · {} to review", result.added, result.review)
                                    } else {
                                        format!("{} to review · Entry saved", result.review)
                                    };
                                    capture_overlay(&app, "Capture needs review", &hint, true, "Review", Destination::View("review"));
                                } else if result.added > 1 {
                                    let summary = format!("{} tasks created", result.added);
                                    let hint = due.map(|due| {
                                        if result.scheduled > 1 { format!("{} reminders · first {due}", result.scheduled) }
                                        else { format!("Reminder due {due}") }
                                    })
                                        .unwrap_or_else(|| "Journal entry saved".into());
                                    capture_overlay(&app, &summary, &hint, true, "Open tasks", tasks_target);
                                } else if let Some(due) = due {
                                    capture_overlay(&app, "Reminder set", &due, true, "Open task", tasks_target);
                                } else {
                                    capture_overlay(&app, "Task created", &preview, true, "Open task", tasks_target);
                                }
                            }
                            Err(e) => {
                                log(&format!("Could not create task: {e}"));
                                capture_overlay(&app, "Note saved · task failed", "See voice_journal.log", false, "Open entry", Destination::Entry(entry));
                            }
                            Ok(_) => capture_overlay(&app, "Saved to Journal", &preview, true, "Open entry", Destination::Entry(entry)),
                        }
                    }
                    Err(e) => {
                        log(&format!("Could not write journal: {e}"));
                        recover_capture(&app, job, "Could not save entry");
                    }
                }
            }
            Ok(_) => {
                log("No speech detected; nothing saved");
                done_overlay(&app, "No speech heard", "Nothing was saved", false);
            }
            Err(e) => {
                log(&format!("Transcription failed: {e:#}"));
                recover_capture(&app, job, "Transcription failed");
            }
        }
        st.pending.fetch_sub(1, Ordering::SeqCst);
        refresh(&app);
    }
}

/// Don't cover a recording that started while this one was transcribing.
fn done_overlay(app: &AppHandle, title: &str, hint: &str, ok: bool) {
    if state(app).mode.lock().unwrap().is_none() {
        overlay(app, "done", title, hint, ok);
    }
}

fn capture_overlay(app: &AppHandle, title: &str, hint: &str, ok: bool, label: &'static str, target: Destination) {
    if state(app).mode.lock().unwrap().is_none() {
        show_overlay(app, OverlayMsg {
            kind: "done".into(), title: title.into(), hint: hint.into(), ok,
            action: Some(OverlayAction { label, target }), ..Default::default()
        });
    }
}

fn recover_capture(app: &AppHandle, job: Job, title: &str) {
    let hint = match recovery::keep_audio(&state(app), job) {
        Ok(name) => {
            log(&format!("Recording backed up as {name}"));
            "Recording saved for recovery"
        }
        Err(error) => {
            log(&format!("Could not back up recording: {error}"));
            "Backup failed. Audio is held in memory."
        }
    };
    tasks_changed(app);
    capture_overlay(app, title, hint, false, "Open Review", Destination::View("review"));
}

// ------------------------------------------------------------------ tray

fn status_line(st: &State) -> String {
    if !st.unsaved_recordings.lock().unwrap().is_empty() {
        return "Audio backup failed. Open Review.".into();
    }
    if st.mic_testing.load(Ordering::SeqCst) {
        return "Testing microphone".into();
    }
    let model = st.model.lock().unwrap().clone();
    if st.mode.lock().unwrap().is_some() {
        "Recording...".into()
    } else if st.pending.load(Ordering::SeqCst) > 0 {
        format!("Transcribing ({})...", st.pending.load(Ordering::SeqCst))
    } else if !model.is_empty() {
        model
    } else {
        format!(
            "Ready: {} toggle, hold {}",
            pretty_hotkey(&st.cfg.toggle_hotkey),
            pretty_hotkey(&st.cfg.hold_hotkey)
        )
    }
}

fn refresh(app: &AppHandle) {
    let st = state(app);
    let recording = st.mode.lock().unwrap().is_some();
    let pending = st.pending.load(Ordering::SeqCst);
    let loading = !st.model.lock().unwrap().is_empty();
    let line = status_line(&st);
    if let Some(h) = st.tray.lock().unwrap().as_ref() {
        let icon: &[u8] = if recording {
            include_bytes!("../icons/tray-recording.png")
        } else if pending > 0 {
            include_bytes!("../icons/tray-busy.png")
        } else if loading {
            include_bytes!("../icons/tray-loading.png")
        } else {
            include_bytes!("../icons/tray-idle.png")
        };
        if let Ok(img) = Image::from_bytes(icon) {
            let _ = h.tray.set_icon(Some(img));
        }
        let _ = h.tray.set_tooltip(Some(format!("Voice Journal: {line}")));
        #[cfg(not(windows))]
        {
            let _ = h.status.set_text(&line);
            let toggle_mode = *st.mode.lock().unwrap() == Some(Mode::Toggle);
            let _ = h.toggle.set_text(if toggle_mode { "Stop dictation" } else { "Start dictation" });
        }
    }
    let status = make_status(&st);
    let _ = app.emit_to("main", "status", &status);
    #[cfg(windows)]
    let _ = app.emit_to("tray-menu", "status", &status);
}

fn open_quick_capture(app: &AppHandle) {
    let st = state(app);
    {
        let shutdown = st.shutdown.lock().unwrap();
        if shutdown.is_some() || st.quick_opening.swap(true, Ordering::SeqCst) {
            return;
        }
    }
    show_quick_capture(app);
    st.quick_opening.store(false, Ordering::SeqCst);
}

fn show_quick_capture(app: &AppHandle) {
    let window = match app.get_webview_window("quick") {
        Some(window) => window,
        None => match WebviewWindowBuilder::new(app, "quick", WebviewUrl::App("quick.html".into()))
            .title("Quick capture")
            .inner_size(496.0, 218.0)
            .decorations(false)
            .resizable(false)
            .always_on_top(true)
            .skip_taskbar(true)
            .transparent(true)
            .shadow(false)
            .center()
            .visible(false)
            .build()
        {
            Ok(window) => window,
            Err(e) => {
                log(&format!("Could not open quick capture: {e}"));
                return;
            }
        },
    };
    let _ = window.show();
    let _ = window.set_focus();
    let _ = window.emit("quick-focus", ());
}

#[tauri::command]
async fn save_quick_capture(app: AppHandle, text: String) -> Result<(), String> {
    let st = state(&app);
    let now = Local::now();
    let date = now.date_naive().to_string();
    tauri::async_runtime::spawn_blocking(move || st.journal.append_typed(&now, &text))
        .await.map_err(|e| e.to_string())??;
    let _ = app.emit_to("main", "journal-changed", date);
    Ok(())
}

fn open_journal(app: &AppHandle) {
    if let Some(w) = app.get_webview_window("main") {
        let _ = w.unminimize();
        let _ = w.show();
        let _ = w.set_focus();
        return;
    }
    let built = WebviewWindowBuilder::new(app, "main", WebviewUrl::App("index.html".into()))
        .title("Voice Journal")
        .decorations(!cfg!(windows))
        .inner_size(1080.0, 740.0)
        .min_inner_size(700.0, 420.0)
        .center()
        .build();
    match built {
        Ok(w) => {
            let _ = w.set_focus();
        }
        Err(e) => log(&format!("Could not open journal window: {e}")),
    }
}

fn open_view(app: &AppHandle, view: &'static str) {
    open_destination(app, Destination::View(view));
}

fn open_destination(app: &AppHandle, destination: Destination) {
    *state(app).requested_view.lock().unwrap() = Some(destination);
    open_journal(app);
    let _ = app.emit_to("main", "workspace-view", ());
}

fn tasks_changed(app: &AppHandle) {
    let _ = app.emit_to("main", "tasks-changed", ());
}

fn reminder_changed(app: &AppHandle) {
    state(app).tasks.wake_reminders();
}

fn test_due(st: &State, now: DateTime<Local>) -> Option<DateTime<Local>> {
    st.test_reminder.lock().unwrap().filter(|due| now.signed_duration_since(*due).num_seconds() < 24)
}

fn reminder_loop(app: AppHandle) {
    let st = state(&app);
    let mut previous = Vec::new();
    let mut expires = None;
    loop {
        let (revision, deadlines) = st.tasks.reminder_snapshot();
        // Periodically recheck the wall clock and recognize file changes from outside the app.
        let mut wait = Duration::from_secs(30);
        let (changed, show) = if let Ok(mut deadlines) = deadlines {
            let now = Local::now();
            if let Some(test) = test_due(&st, now) {
                deadlines.push((0, test));
            }
            let due: Vec<_> = deadlines.iter().copied()
                .filter(|&(_, deadline)| deadline <= now)
                .collect();
            if let Some(next) = deadlines.iter().map(|&(_, deadline)| deadline).filter(|&deadline| deadline > now).min() {
                wait = Duration::from_secs(10).min((next - Local::now()).to_std().unwrap_or_default());
            }
            let changed = due != previous;
            let show = changed && due.iter().any(|deadline| !previous.contains(deadline));
            if show || (changed && !due.is_empty() && expires.is_some()) {
                expires = Some(Instant::now() + Duration::from_secs(24));
            }
            previous = due;
            (changed, show)
        } else {
            (false, false)
        };
        let expired = expires.is_some_and(|deadline| Instant::now() >= deadline);
        if changed || expired {
            let hide = previous.is_empty() || expired;
            if hide {
                expires = None;
            }
            let handle = app.clone();
            let _ = app.run_on_main_thread(move || {
                if changed { tasks_changed(&handle); }
                if let Some(window) = handle.get_webview_window("reminder") {
                    if changed { let _ = window.emit_to("reminder", "reminders-changed", ()); }
                    if show {
                        place_reminder(&window);
                        let _ = window.show();
                    } else if hide {
                        let _ = window.hide();
                    }
                }
            });
        }
        if let Some(deadline) = expires {
            wait = wait.min(deadline.saturating_duration_since(Instant::now()));
        }
        st.tasks.wait_for_change(revision, wait);
    }
}

fn place_reminder(window: &tauri::WebviewWindow) {
    let monitor = window.cursor_position().ok()
        .and_then(|position| window.monitor_from_point(position.x, position.y).ok().flatten())
        .or_else(|| window.primary_monitor().ok().flatten());
    if let Some(monitor) = monitor {
        let area = monitor.work_area();
        let scale = monitor.scale_factor();
        let x = (area.size.width as i32 - ((REMINDER_W + 14.0) * scale) as i32).max(0);
        let y = (area.size.height as i32 - ((REMINDER_H + 14.0) * scale) as i32).max(0);
        let _ = window.set_position(PhysicalPosition::new(area.position.x + x, area.position.y + y));
    }
}

fn open_path(p: &std::path::Path) {
    #[cfg(windows)]
    let _ = std::process::Command::new("explorer").arg(p).spawn();
    #[cfg(not(windows))]
    let _ = std::process::Command::new("xdg-open").arg(p).spawn();
}

fn toggle_autostart(app: &AppHandle) -> Result<(), String> {
    let startup = app.autolaunch();
    let enabled = startup.is_enabled().map_err(|e| e.to_string())?;
    if enabled { startup.disable() } else { startup.enable() }.map_err(|e| e.to_string())
}

fn quit_from_tray(app: &AppHandle) -> Result<(), String> {
    shutdown::begin(app, false)
}

#[cfg(windows)]
fn show_tray_menu(app: &AppHandle, position: PhysicalPosition<f64>) {
    let Some(window) = app.get_webview_window("tray-menu") else { return };
    let height = {
        let st = state(app);
        let mut layout = st.tray_layout.lock().unwrap();
        layout.anchor = Some(position);
        layout.height
    };
    position_tray_menu(&window, position, height);
    let _ = window.show();
    let _ = window.set_focus();
    let _ = app.emit_to("tray-menu", "tray-opened", ());
}

#[cfg(windows)]
fn position_tray_menu(window: &tauri::WebviewWindow, position: PhysicalPosition<f64>, height: f64) {
    let monitor = window.monitor_from_point(position.x, position.y).ok().flatten()
        .or_else(|| window.primary_monitor().ok().flatten());
    if let Some(monitor) = monitor {
        let area = monitor.work_area();
        let scale = monitor.scale_factor();
        let margin = (8.0 * scale) as i32;
        let width = (TRAY_MENU_W * scale) as i32;
        let height = (height * scale) as i32;
        let left = area.position.x + margin;
        let top = area.position.y + margin;
        let right = (area.position.x + area.size.width as i32 - width - margin).max(left);
        let bottom = (area.position.y + area.size.height as i32 - height - margin).max(top);
        let x = (position.x as i32 - width + margin).clamp(left, right);
        let y = (position.y as i32 - height - margin).clamp(top, bottom);
        let _ = window.set_position(PhysicalPosition::new(x, y));
    }
}

fn build_tray(app: &AppHandle) -> tauri::Result<()> {
    let builder = TrayIconBuilder::with_id("main")
        .icon(Image::from_bytes(include_bytes!("../icons/tray-loading.png"))?)
        .tooltip("Voice Journal")
        .show_menu_on_left_click(false)
        .on_tray_icon_event(|tray, event| {
            let app = tray.app_handle();
            match event {
                TrayIconEvent::Click { button: MouseButton::Left, button_state: MouseButtonState::Up, .. } => {
                    if let Some(menu) = app.get_webview_window("tray-menu") {
                        let _ = menu.hide();
                    }
                    let app = app.clone();
                    tauri::async_runtime::spawn(async move { open_journal(&app); });
                }
                #[cfg(windows)]
                TrayIconEvent::Click { button: MouseButton::Right, button_state: MouseButtonState::Up, position, .. } => {
                    show_tray_menu(app, position);
                }
                _ => {}
            }
        });
    #[cfg(windows)]
    let handles = TrayHandles { tray: builder.build(app)? };
    #[cfg(not(windows))]
    let handles = build_native_tray(app, builder)?;
    *state(app).tray.lock().unwrap() = Some(handles);
    Ok(())
}

#[cfg(not(windows))]
fn build_native_tray(app: &AppHandle, builder: TrayIconBuilder<Wry>) -> tauri::Result<TrayHandles> {
    let st = state(app);
    let status = MenuItem::with_id(app, "status", status_line(&st), false, None::<&str>)?;
    let open = MenuItem::with_id(app, "open", "Open journal", true, None::<&str>)?;
    let quick = MenuItem::with_id(app, "quick", "Quick capture", true, None::<&str>)?;
    let toggle_item = MenuItem::with_id(app, "toggle", "Start dictation", true, None::<&str>)?;
    let folder = MenuItem::with_id(app, "folder", "Open journal folder", true, None::<&str>)?;
    let settings = MenuItem::with_id(app, "settings", "Settings (restart to apply)", true, None::<&str>)?;
    let autostart_on = app.autolaunch().is_enabled().unwrap_or(false);
    let autostart = CheckMenuItem::with_id(app, "autostart", "Start with Windows", true, autostart_on, None::<&str>)?;
    let quit = MenuItem::with_id(app, "quit", "Quit", true, None::<&str>)?;
    let sep = || PredefinedMenuItem::separator(app);
    let menu = Menu::with_items(
        app,
        &[&status, &sep()?, &open, &quick, &toggle_item, &folder, &settings, &autostart, &sep()?, &quit],
    )?;

    let tray = builder
        .menu(&menu)
        .on_menu_event(move |app, event| match event.id.as_ref() {
            "open" => open_view(app, "journal"),
            "quick" => {
                let app = app.clone();
                tauri::async_runtime::spawn(async move { open_quick_capture(&app); });
            }
            "toggle" => toggle(app),
            "folder" => open_path(&state(app).journal.dir),
            "settings" => open_view(app, "settings"),
            "autostart" => {
                if let Err(e) = toggle_autostart(app) {
                    log(&format!("Start with Windows: {e}"));
                }
                let _ = autostart.set_checked(app.autolaunch().is_enabled().unwrap_or(false));
            }
            "quit" => {
                let app = app.clone();
                tauri::async_runtime::spawn(async move {
                    if let Err(e) = quit_from_tray(&app) {
                        log(&e);
                        done_overlay(&app, &e, "", false);
                    }
                });
            }
            _ => {}
        })
        .build(app)?;
    Ok(TrayHandles { tray, status, toggle: toggle_item })
}

// ------------------------------------------------------------------ commands

#[tauri::command]
fn list_days(app: AppHandle, query: String) -> Vec<DayInfo> {
    state(&app).journal.list_days(&query)
}

#[tauri::command]
fn read_day(app: AppHandle, date: String) -> Result<DayText, String> {
    state(&app).journal.read_day(&date)
}

#[tauri::command]
fn recent_days(app: AppHandle) -> Vec<DayText> {
    state(&app).journal.recent_days()
}

#[tauri::command]
async fn search_workspace(app: AppHandle, query: search::Query) -> Result<search::Results, String> {
    tauri::async_runtime::spawn_blocking(move || {
        let st = state(&app);
        let tasks = if query.includes_tasks() { st.tasks.list()? } else { Vec::new() };
        Ok(search::run(&st.journal, tasks, query))
    }).await.map_err(|e| e.to_string())?
}

#[tauri::command]
fn save_day(
    app: AppHandle,
    date: String,
    text: String,
    base: String,
    deleted: usize,
) -> Result<DayText, String> {
    state(&app).journal.save_day(&date, &text, &base, deleted)
}

#[tauri::command]
fn task_workspace(app: AppHandle) -> Result<tasks::Workspace, String> {
    state(&app).tasks.workspace()
}

fn parse_due(due: Option<&str>) -> Result<Option<DateTime<Local>>, String> {
    due.map(|value| {
        tasks::local_datetime(value)
            .or_else(|| DateTime::parse_from_rfc3339(value).ok().map(|date| date.with_timezone(&Local)))
            .ok_or_else(|| "Choose a valid local reminder time.".into())
    }).transpose()
}

#[tauri::command]
fn save_task(app: AppHandle, id: Option<u64>, title: String, due: Option<String>, deadline: Option<chrono::NaiveDate>, planned: Option<bool>, repeat: Option<tasks::Repeat>) -> Result<(), String> {
    state(&app).tasks.save_details(id, &title, parse_due(due.as_deref())?, repeat, deadline, planned)?;
    tasks_changed(&app);
    Ok(())
}

#[tauri::command]
fn plan_task(app: AppHandle, id: u64, add: bool) -> Result<(), String> {
    state(&app).tasks.plan(id, add)?;
    tasks_changed(&app);
    Ok(())
}

#[tauri::command]
fn move_overdue(app: AppHandle, items: Vec<tasks::Move>, date: chrono::NaiveDate) -> Result<(), String> {
    state(&app).tasks.reschedule(items, date, Local::now())?;
    tasks_changed(&app);
    Ok(())
}

#[tauri::command]
fn complete_task(app: AppHandle, id: u64, completed: bool) -> Result<(), String> {
    state(&app).tasks.complete(id, completed, Local::now())?;
    tasks_changed(&app);
    Ok(())
}

#[tauri::command]
fn snooze_task(app: AppHandle, id: u64) -> Result<(), String> {
    state(&app).tasks.snooze(id, Local::now())?;
    tasks_changed(&app);
    Ok(())
}

#[tauri::command]
fn resolve_change(app: AppHandle, id: u64, target: Option<u64>, due: Option<String>) -> Result<(), String> {
    state(&app).tasks.resolve_change(id, target, parse_due(due.as_deref())?)?;
    tasks_changed(&app);
    Ok(())
}

#[tauri::command]
fn remove_task(app: AppHandle, id: u64) -> Result<(), String> {
    state(&app).tasks.remove(id)?;
    tasks_changed(&app);
    Ok(())
}

#[derive(Serialize)]
struct ReminderItem {
    id: u64,
    title: String,
    due: DateTime<Local>,
    deadline: Option<chrono::NaiveDate>,
    repeat: Option<tasks::Repeat>,
}

#[tauri::command]
fn due_reminders(app: AppHandle) -> Result<Vec<ReminderItem>, String> {
    let st = state(&app);
    let now = Local::now();
    let mut items = st.tasks.list()?.into_iter().filter(|task| task.is_due(now)).filter_map(|task| {
        Some(ReminderItem {
            id: task.id, title: task.title, due: task.due?,
            deadline: task.deadline, repeat: task.repeat,
        })
    }).collect::<Vec<_>>();
    if let Some(test) = test_due(&st, now) {
        items.push(ReminderItem {
            id: 0, title: "Voice Journal reminder test".into(), due: test,
            deadline: None, repeat: None,
        });
    }
    Ok(items)
}

#[tauri::command]
fn dismiss_reminder(app: AppHandle, id: u64, due: DateTime<Local>) -> Result<(), String> {
    let st = state(&app);
    if id == 0 {
        let mut test = st.test_reminder.lock().unwrap();
        if *test == Some(due) {
            *test = None;
        }
        drop(test);
        reminder_changed(&app);
    } else {
        st.tasks.dismiss(id, due, Local::now())?;
        tasks_changed(&app);
    }
    Ok(())
}

#[tauri::command]
async fn open_tasks_view(app: AppHandle) {
    if let Some(window) = app.get_webview_window("reminder") {
        let _ = window.hide();
    }
    open_view(&app, "today");
}

#[tauri::command]
fn take_workspace_view(app: AppHandle) -> Option<Destination> {
    state(&app).requested_view.lock().unwrap().take()
}

#[tauri::command]
fn tray_startup(app: AppHandle) -> Result<bool, String> {
    app.autolaunch().is_enabled().map_err(|e| e.to_string())
}

#[tauri::command]
fn fit_tray_menu(window: tauri::WebviewWindow, height: f64) -> Result<(), String> {
    if window.label() != "tray-menu" || !height.is_finite() {
        return Err("Invalid tray menu dimensions.".into());
    }
    #[cfg(windows)]
    {
        let height = height.clamp(100.0, 430.0);
        window.set_size(tauri::LogicalSize::new(TRAY_MENU_W, height)).map_err(|e| e.to_string())?;
        let st = state(window.app_handle());
        let anchor = {
            let mut layout = st.tray_layout.lock().unwrap();
            layout.height = height;
            layout.anchor
        };
        if let Some(anchor) = anchor {
            position_tray_menu(&window, anchor, height);
        }
    }
    Ok(())
}

#[tauri::command]
async fn tray_action(window: tauri::WebviewWindow, action: String) -> Result<(), String> {
    if window.label() != "tray-menu" {
        return Err("This action belongs to the tray menu.".into());
    }
    let app = window.app_handle();
    match action.as_str() {
        "startup" => return toggle_autostart(app),
        "quit" => return quit_from_tray(app),
        "close" | "journal" | "today" | "quick" | "toggle" | "folder" | "settings" => (),
        _ => return Err("Unknown tray action.".into()),
    }
    window.hide().map_err(|e| e.to_string())?;
    match action.as_str() {
        "journal" => open_view(app, "journal"),
        "quick" => open_quick_capture(app),
        "today" => open_view(app, "today"),
        "toggle" => {
            let recording = state(app).mode.lock().unwrap().is_some();
            if recording { stop_recording(app); } else { toggle(app); }
        }
        "folder" => open_path(&state(app).journal.dir),
        "settings" => open_view(app, "settings"),
        _ => (),
    }
    Ok(())
}

#[tauri::command]
fn toggle_recording(app: AppHandle) {
    toggle(&app);
}

#[tauri::command]
fn status(app: AppHandle) -> Status {
    make_status(&state(&app))
}

#[tauri::command]
fn open_folder(app: AppHandle) {
    open_path(&state(&app).journal.dir);
}

#[tauri::command]
fn overlay_current(app: AppHandle) -> OverlayMsg {
    let st = state(&app);
    let msg = st.overlay_last.lock().unwrap().clone();
    msg
}

#[tauri::command]
async fn open_capture_result(window: tauri::WebviewWindow, generation: u64) -> Result<(), String> {
    if window.label() != "overlay" {
        return Err("This action belongs to the capture overlay.".into());
    }
    let app = window.app_handle();
    let st = state(app);
    let target = {
        let last = st.overlay_last.lock().unwrap();
        if generation != last.generation {
            return Ok(());
        }
        last.action.as_ref().map(|action| action.target.clone())
    };
    if let Some(target) = target {
        if st.overlay_gen.compare_exchange(generation, generation + 1, Ordering::SeqCst, Ordering::SeqCst).is_ok() {
            let _ = window.hide();
            open_destination(app, target);
        }
    }
    Ok(())
}

#[tauri::command]
fn recording_elapsed(app: AppHandle) -> f64 {
    let st = state(&app);
    if st.mode.lock().unwrap().is_some() {
        st.started.lock().unwrap().0.elapsed().as_secs_f64()
    } else {
        0.0
    }
}

// ------------------------------------------------------------------ main

fn main() {
    let _ = log::set_logger(&WHISPER_LOG).map(|()| log::set_max_level(log::LevelFilter::Info));
    whisper_rs::install_logging_hooks();
    let cfg = Config::load();
    log(&format!("Starting Voice Journal {}", env!("CARGO_PKG_VERSION")));
    let toggle_sc = Shortcut::from_str(&cfg.toggle_hotkey)
        .map_err(|e| log(&format!("Bad toggle_hotkey \"{}\": {e}", cfg.toggle_hotkey)))
        .ok();
    let hold_sc = Shortcut::from_str(&cfg.hold_hotkey)
        .map_err(|e| log(&format!("Bad hold_hotkey \"{}\": {e}", cfg.hold_hotkey)))
        .ok();
    let quick_sc = Shortcut::from_str(&cfg.quick_hotkey).ok();
    let journal_sc = Shortcut::from_str(&cfg.journal_hotkey).ok();
    let (tx, rx) = channel::<Job>();
    let journal = Journal::new(cfg.journal_dir());
    let st: S = Arc::new(State {
        tasks: tasks::Tasks::new(&journal.dir),
        requested_view: Mutex::new(None),
        capture_rules: Mutex::new(cfg.capture_rules.clone()),
        microphone: Mutex::new(cfg.microphone.clone()),
        mic_testing: AtomicBool::new(false),
        test_reminder: Mutex::new(None),
        unsaved_recordings: Mutex::new(Vec::new()),
        shutdown: Mutex::new(None),
        quick_opening: AtomicBool::new(false),
        journal,
        rec: Recorder::spawn(),
        mode: Mutex::new(None),
        started: Mutex::new((Instant::now(), Local::now())),
        last_toggle: Mutex::new(Instant::now() - Duration::from_secs(5)),
        pending: AtomicUsize::new(0),
        model: Mutex::new("Loading speech model...".into()),
        jobs: Mutex::new(tx),
        overlay_last: Mutex::new(OverlayMsg::default()),
        overlay_gen: AtomicU64::new(0),
        tray: Mutex::new(None),
        #[cfg(windows)]
        tray_layout: Mutex::new(TrayLayout { height: TRAY_MENU_H, anchor: None }),
        toggle_sc,
        hold_sc,
        quick_sc,
        journal_sc,
        cfg,
    });

    let shortcut_state = st.clone();
    tauri::Builder::default()
        .plugin(tauri_plugin_single_instance::init(|app, _args, _cwd| open_journal(app)))
        .plugin(tauri_plugin_dialog::init())
        .plugin(tauri_plugin_autostart::init(
            tauri_plugin_autostart::MacosLauncher::LaunchAgent,
            None,
        ))
        .plugin(
            tauri_plugin_global_shortcut::Builder::new()
                .with_handler(move |app, sc, event| {
                    let st = &shortcut_state;
                    if Some(sc) == st.toggle_sc.as_ref() {
                        if event.state() == ShortcutState::Pressed {
                            toggle(app);
                        }
                    } else if Some(sc) == st.hold_sc.as_ref() {
                        match event.state() {
                            ShortcutState::Pressed => {
                                if st.mode.lock().unwrap().is_none() {
                                    start_recording(app, Mode::Hold);
                                }
                            }
                            ShortcutState::Released => {
                                if *st.mode.lock().unwrap() == Some(Mode::Hold) {
                                    stop_recording(app);
                                }
                            }
                        }
                    } else if event.state() == ShortcutState::Pressed {
                        // Creating a WebView2 window can block the shortcut event loop.
                        let app = app.clone();
                        if Some(sc) == st.quick_sc.as_ref() {
                            tauri::async_runtime::spawn(async move { open_quick_capture(&app); });
                        } else if Some(sc) == st.journal_sc.as_ref() {
                            tauri::async_runtime::spawn(async move {
                                // Quick capture may own the only visible quit prompt.
                                if state(&app).shutdown.lock().unwrap().is_some() {
                                    return;
                                }
                                if let Some(quick) = app.get_webview_window("quick") {
                                    let _ = quick.hide();
                                }
                                open_view(&app, "journal");
                            });
                        }
                    }
                })
                .build(),
        )
        .manage(st.clone())
        .invoke_handler(tauri::generate_handler![
            save_quick_capture,
            list_days,
            read_day,
            recent_days,
            search_workspace,
            save_day,
            task_workspace,
            save_task,
            plan_task,
            move_overdue,
            recovery::recoveries,
            recovery::recording_bytes,
            recovery::retry_recording,
            recovery::save_recovered,
            recovery::unsaved_recordings,
            recovery::resolve_unsaved_recording,
            shutdown::shutdown_request,
            shutdown::show_shutdown_prompt,
            shutdown::answer_shutdown,
            pins::pinned_entries,
            complete_task,
            snooze_task,
            resolve_change,
            remove_task,
            due_reminders,
            dismiss_reminder,
            open_tasks_view,
            take_workspace_view,
            tray_action,
            tray_startup,
            fit_tray_menu,
            toggle_recording,
            status,
            open_folder,
            overlay_current,
            open_capture_result,
            settings::settings_state,
            settings::save_settings,
            tasks::preview_capture,
            settings::pick_journal_folder,
            settings::list_microphones,
            settings::test_microphone,
            settings::test_reminder,
            settings::restart_settings,
            recording_elapsed
        ])
        .setup(move |app| {
            let handle = app.handle().clone();
            WebviewWindowBuilder::new(app, "overlay", WebviewUrl::App("overlay.html".into()))
                .title("Voice Journal overlay")
                .inner_size(OVERLAY_W, OVERLAY_H)
                .resizable(false)
                .decorations(false)
                .transparent(true)
                .shadow(false)
                .always_on_top(true)
                .skip_taskbar(true)
                .focused(false)
                .focusable(false)
                .visible(false)
                .build()?;
            WebviewWindowBuilder::new(app, "reminder", WebviewUrl::App("reminder.html".into()))
                .title("Voice Journal Reminders")
                .inner_size(REMINDER_W, REMINDER_H)
                .resizable(false)
                .decorations(false)
                .transparent(true)
                .shadow(false)
                .skip_taskbar(true)
                .always_on_top(true)
                .focused(false)
                .focusable(false)
                .visible(false)
                .build()?;
            #[cfg(windows)]
            WebviewWindowBuilder::new(app, "tray-menu", WebviewUrl::App("tray.html".into()))
                .title("Voice Journal tray menu")
                .inner_size(TRAY_MENU_W, TRAY_MENU_H)
                .resizable(false)
                .decorations(false)
                .transparent(true)
                .shadow(false)
                .always_on_top(true)
                .skip_taskbar(true)
                .focused(false)
                .visible(false)
                .build()?;
            build_tray(&handle)?;
            for (sc, name) in [
                (&st.toggle_sc, &st.cfg.toggle_hotkey),
                (&st.hold_sc, &st.cfg.hold_hotkey),
                (&st.quick_sc, &st.cfg.quick_hotkey),
                (&st.journal_sc, &st.cfg.journal_hotkey),
            ] {
                if let Some(sc) = sc {
                    if let Err(e) = handle.global_shortcut().register(*sc) {
                        log(&format!("Hotkey {name} is unavailable: {e}"));
                        overlay(&handle, "done", "Hotkey unavailable", &format!("{} is in use by another app", pretty_hotkey(name)), false);
                    }
                }
            }
            std::thread::Builder::new()
                .name("transcriber".into())
                .spawn(move || worker(handle, rx))?;
            let handle = app.handle().clone();
            std::thread::Builder::new()
                .name("reminders".into())
                .spawn(move || reminder_loop(handle))?;
            refresh(app.handle());
            if std::fs::remove_file(settings::reopen_marker()).is_ok() {
                let handle = app.handle().clone();
                tauri::async_runtime::spawn(async move { open_view(&handle, "settings"); });
            }
            Ok(())
        })
        .on_window_event(|window, event| {
            if window.label() == "tray-menu" && matches!(event, tauri::WindowEvent::Focused(false)) {
                let _ = window.hide();
            }
            // Closing the journal hides it; the app keeps running in the tray.
            if let tauri::WindowEvent::CloseRequested { api, .. } = event {
                if matches!(window.label(), "main" | "reminder" | "tray-menu" | "quick") {
                    api.prevent_close();
                    if matches!(window.label(), "main" | "quick")
                        && state(window.app_handle()).shutdown.lock().unwrap().is_some()
                    {
                        return;
                    }
                    let _ = window.hide();
                }
            }
        })
        .build(tauri::generate_context!())
        .expect("error while building Voice Journal")
        .run(|_app, event| {
            if let tauri::RunEvent::ExitRequested { api, code, .. } = event {
                if code.is_none() {
                    api.prevent_exit(); // keep running in the tray
                }
            }
        });
}
