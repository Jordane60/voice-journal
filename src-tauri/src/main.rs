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
mod transcribe;

use audio::{Recorder, WHISPER_RATE};
use chrono::{DateTime, Local};
use config::Config;
use journal::{DayInfo, DayText, Journal};
use serde::Serialize;
use std::io::Write;
use std::str::FromStr;
use std::sync::atomic::{AtomicU64, AtomicUsize, Ordering};
use std::sync::mpsc::{channel, Sender};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};
use tauri::image::Image;
use tauri::menu::{CheckMenuItem, Menu, MenuItem, PredefinedMenuItem};
use tauri::tray::{MouseButton, MouseButtonState, TrayIcon, TrayIconBuilder, TrayIconEvent};
use tauri::{AppHandle, Emitter, Manager, PhysicalPosition, WebviewUrl, WebviewWindowBuilder, Wry};
use tauri_plugin_autostart::ManagerExt as _;
use tauri_plugin_global_shortcut::{GlobalShortcutExt, Shortcut, ShortcutState};

const MIN_SECONDS: f32 = 0.6;
const OVERLAY_W: f64 = 320.0;
const OVERLAY_H: f64 = 62.0;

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
    kind: String, // "rec" | "busy" | "done" | "hide"
    title: String,
    hint: String,
    ok: bool,
}

#[derive(Clone, Serialize)]
struct Status {
    recording: bool,
    pending: usize,
    model: String,
    toggle_hotkey: String,
    hold_hotkey: String,
}

fn make_status(st: &State) -> Status {
    Status {
        recording: st.mode.lock().unwrap().is_some(),
        pending: st.pending.load(Ordering::SeqCst),
        model: st.model.lock().unwrap().clone(),
        toggle_hotkey: pretty_hotkey(&st.cfg.toggle_hotkey),
        hold_hotkey: pretty_hotkey(&st.cfg.hold_hotkey),
    }
}

struct Job {
    started: DateTime<Local>,
    audio: Vec<f32>,
    mode: Mode,
}

struct TrayHandles {
    tray: TrayIcon<Wry>,
    status: MenuItem<Wry>,
    toggle: MenuItem<Wry>,
}

struct State {
    cfg: Config,
    journal: Journal,
    rec: Recorder,
    mode: Mutex<Option<Mode>>,
    started: Mutex<(Instant, DateTime<Local>)>,
    last_toggle: Mutex<Instant>,
    pending: AtomicUsize,
    model: Mutex<String>, // "" when ready, otherwise a status line
    jobs: Mutex<Sender<Job>>,
    overlay_last: Mutex<OverlayMsg>,
    overlay_gen: AtomicU64,
    tray: Mutex<Option<TrayHandles>>,
    toggle_sc: Option<Shortcut>,
    hold_sc: Option<Shortcut>,
}

type S = Arc<State>;

fn state(app: &AppHandle) -> S {
    app.state::<S>().inner().clone()
}

// ------------------------------------------------------------------ overlay

fn overlay(app: &AppHandle, kind: &str, title: &str, hint: &str, ok: bool) {
    let st = state(app);
    if !st.cfg.overlay {
        return;
    }
    let msg = OverlayMsg { kind: kind.into(), title: title.into(), hint: hint.into(), ok };
    *st.overlay_last.lock().unwrap() = msg.clone();
    let gen = st.overlay_gen.fetch_add(1, Ordering::SeqCst) + 1;
    let Some(win) = app.get_webview_window("overlay") else { return };
    if kind == "hide" {
        let _ = win.hide();
        return;
    }
    place_overlay(&win);
    let _ = win.emit_to("overlay", "overlay", &msg);
    let _ = win.show();
    if kind == "done" {
        let app = app.clone();
        let delay = if ok { 2500 } else { 6000 };
        std::thread::spawn(move || {
            std::thread::sleep(Duration::from_millis(delay));
            let st = state(&app);
            if st.overlay_gen.load(Ordering::SeqCst) == gen {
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
        if m.is_some() {
            return;
        }
        if let Err(e) = st.rec.start(st.cfg.microphone.clone()) {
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
        (mode, audio, st.started.lock().unwrap().1)
    };
    let secs = audio.len() as f32 / WHISPER_RATE as f32;
    log(&format!("Recorded {secs:.1}s ({mode:?})"));
    if secs < MIN_SECONDS {
        overlay(app, "hide", "", "", true);
        refresh(app);
        return;
    }
    st.pending.fetch_add(1, Ordering::SeqCst);
    let hint = format!("{} of audio", journal::fmt_duration(secs));
    let model = st.model.lock().unwrap().clone();
    if model.is_empty() {
        overlay(app, "busy", "Transcribing...", &hint, true);
    } else {
        overlay(app, "busy", "Waiting for speech model...", &model, true);
    }
    let _ = st.jobs.lock().unwrap().send(Job { started, audio, mode });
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
                        done_overlay(&app, "Saved to journal", &preview, true);
                    }
                    Err(e) => {
                        log(&format!("Could not write journal: {e}"));
                        keep_audio(&st, &job);
                        done_overlay(&app, "Could not save entry", &e.to_string(), false);
                    }
                }
            }
            Ok(_) => {
                log("No speech detected; nothing saved");
                done_overlay(&app, "No speech heard", "Nothing was saved", false);
            }
            Err(e) => {
                log(&format!("Transcription failed: {e:#}"));
                keep_audio(&st, &job);
                done_overlay(&app, "Transcription failed", "Audio kept in _unsaved_audio", false);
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

/// Saves audio that couldn't be transcribed so nothing is lost.
fn keep_audio(st: &State, job: &Job) {
    let dir = st.journal.dir.join("_unsaved_audio");
    let _ = std::fs::create_dir_all(&dir);
    let path = dir.join(format!("{}.wav", job.started.format("%Y-%m-%d_%H-%M-%S")));
    let pcm: Vec<u8> = job
        .audio
        .iter()
        .flat_map(|x| ((x.clamp(-1.0, 1.0) * 32767.0) as i16).to_le_bytes())
        .collect();
    let mut h = Vec::with_capacity(44 + pcm.len());
    h.extend_from_slice(b"RIFF");
    h.extend_from_slice(&(36 + pcm.len() as u32).to_le_bytes());
    h.extend_from_slice(b"WAVEfmt ");
    h.extend_from_slice(&16u32.to_le_bytes());
    h.extend_from_slice(&1u16.to_le_bytes()); // PCM
    h.extend_from_slice(&1u16.to_le_bytes()); // mono
    h.extend_from_slice(&WHISPER_RATE.to_le_bytes());
    h.extend_from_slice(&(WHISPER_RATE * 2).to_le_bytes());
    h.extend_from_slice(&2u16.to_le_bytes());
    h.extend_from_slice(&16u16.to_le_bytes());
    h.extend_from_slice(b"data");
    h.extend_from_slice(&(pcm.len() as u32).to_le_bytes());
    h.extend_from_slice(&pcm);
    match std::fs::write(&path, h) {
        Ok(_) => log(&format!("Audio kept at {}", path.display())),
        Err(e) => log(&format!("Could not keep audio: {e}")),
    }
}

// ------------------------------------------------------------------ tray

fn status_line(st: &State) -> String {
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
    let toggle_mode = *st.mode.lock().unwrap() == Some(Mode::Toggle);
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
        let _ = h.status.set_text(&line);
        let _ = h.toggle.set_text(if toggle_mode { "Stop dictation" } else { "Start dictation" });
    }
    let _ = app.emit_to("main", "status", make_status(&st));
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

fn open_path(p: &std::path::Path) {
    #[cfg(windows)]
    let _ = std::process::Command::new("explorer").arg(p).spawn();
    #[cfg(not(windows))]
    let _ = std::process::Command::new("xdg-open").arg(p).spawn();
}

fn build_tray(app: &AppHandle) -> tauri::Result<()> {
    let st = state(app);
    let status = MenuItem::with_id(app, "status", status_line(&st), false, None::<&str>)?;
    let open = MenuItem::with_id(app, "open", "Open journal", true, None::<&str>)?;
    let toggle_item = MenuItem::with_id(app, "toggle", "Start dictation", true, None::<&str>)?;
    let folder = MenuItem::with_id(app, "folder", "Open journal folder", true, None::<&str>)?;
    let settings = MenuItem::with_id(app, "settings", "Settings (restart to apply)", true, None::<&str>)?;
    let autostart_on = app.autolaunch().is_enabled().unwrap_or(false);
    let autostart = CheckMenuItem::with_id(app, "autostart", "Start with Windows", true, autostart_on, None::<&str>)?;
    let quit = MenuItem::with_id(app, "quit", "Quit", true, None::<&str>)?;
    let sep = || PredefinedMenuItem::separator(app);
    let menu = Menu::with_items(
        app,
        &[&status, &sep()?, &open, &toggle_item, &folder, &settings, &autostart, &sep()?, &quit],
    )?;

    let tray = TrayIconBuilder::with_id("main")
        .icon(Image::from_bytes(include_bytes!("../icons/tray-loading.png"))?)
        .tooltip("Voice Journal")
        .menu(&menu)
        .show_menu_on_left_click(false)
        .on_menu_event(move |app, event| match event.id.as_ref() {
            "open" => open_journal(app),
            "toggle" => toggle(app),
            "folder" => open_path(&state(app).journal.dir),
            "settings" => open_path(&config::config_path()),
            "autostart" => {
                let al = app.autolaunch();
                let on = al.is_enabled().unwrap_or(false);
                let r = if on { al.disable() } else { al.enable() };
                if let Err(e) = r {
                    log(&format!("Start with Windows: {e}"));
                }
                let _ = autostart.set_checked(al.is_enabled().unwrap_or(false));
            }
            "quit" => {
                if state(app).mode.lock().unwrap().is_some() {
                    stop_recording(app);
                }
                app.exit(0);
            }
            _ => {}
        })
        .on_tray_icon_event(|tray, event| {
            if let TrayIconEvent::Click {
                button: MouseButton::Left,
                button_state: MouseButtonState::Up,
                ..
            } = event
            {
                open_journal(tray.app_handle());
            }
        })
        .build(app)?;
    *st.tray.lock().unwrap() = Some(TrayHandles { tray, status, toggle: toggle_item });
    Ok(())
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
    let (tx, rx) = channel::<Job>();
    let st: S = Arc::new(State {
        journal: Journal::new(cfg.journal_dir()),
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
        toggle_sc,
        hold_sc,
        cfg,
    });

    let shortcut_state = st.clone();
    tauri::Builder::default()
        .plugin(tauri_plugin_single_instance::init(|app, _args, _cwd| open_journal(app)))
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
                    }
                })
                .build(),
        )
        .manage(st.clone())
        .invoke_handler(tauri::generate_handler![
            list_days,
            read_day,
            save_day,
            toggle_recording,
            status,
            open_folder,
            overlay_current,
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
            build_tray(&handle)?;
            for (sc, name) in [(&st.toggle_sc, &st.cfg.toggle_hotkey), (&st.hold_sc, &st.cfg.hold_hotkey)] {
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
            refresh(app.handle());
            Ok(())
        })
        .on_window_event(|window, event| {
            // Closing the journal hides it; the app keeps running in the tray.
            if let tauri::WindowEvent::CloseRequested { api, .. } = event {
                if window.label() == "main" {
                    api.prevent_close();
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
