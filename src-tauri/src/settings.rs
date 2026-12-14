use crate::{audio, config, refresh, reminder_changed, state, WHISPER_RATE};
use chrono::Local;
use serde::Serialize;
use std::str::FromStr;
use std::sync::atomic::Ordering;
use std::time::Duration;
use tauri::{AppHandle, Manager, WebviewWindow};
use tauri_plugin_dialog::DialogExt;
use tauri_plugin_global_shortcut::{GlobalShortcutExt, Shortcut};

#[derive(Serialize)]
pub struct Settings {
    saved: config::Controls,
    active_folder: String,
    active_microphone: Option<String>,
    active_toggle: String,
    active_hold: String,
    model: String,
    restart_needed: bool,
}

#[tauri::command]
pub fn settings_state(app: AppHandle) -> Result<Settings, String> {
    let st = state(&app);
    let saved = st.cfg.saved_controls()?;
    let restart_needed = saved.journal_folder != st.cfg.journal_folder
        || saved.toggle_hotkey != st.cfg.toggle_hotkey
        || saved.hold_hotkey != st.cfg.hold_hotkey;
    let active_microphone = st.microphone.lock().unwrap().clone();
    let active_shortcut = |shortcut: Option<Shortcut>, text: &str| {
        shortcut
            .filter(|shortcut| app.global_shortcut().is_registered(*shortcut))
            .map(|_| crate::pretty_hotkey(text))
            .unwrap_or_default()
    };
    Ok(Settings {
        saved,
        active_folder: st.journal.dir.display().to_string(),
        active_microphone,
        active_toggle: active_shortcut(st.toggle_sc, &st.cfg.toggle_hotkey),
        active_hold: active_shortcut(st.hold_sc, &st.cfg.hold_hotkey),
        model: st.cfg.model.clone(),
        restart_needed,
    })
}

#[tauri::command]
pub fn save_settings(app: AppHandle, mut controls: config::Controls) -> Result<Settings, String> {
    controls.capture_rules.normalize()?;
    controls.toggle_hotkey = controls.toggle_hotkey.trim().to_owned();
    controls.hold_hotkey = controls.hold_hotkey.trim().to_owned();
    let toggle = Shortcut::from_str(&controls.toggle_hotkey)
        .map_err(|_| "Enter a valid dictation shortcut, such as Ctrl+Alt+J.")?;
    let hold = Shortcut::from_str(&controls.hold_hotkey)
        .map_err(|_| "Enter a valid quick-note shortcut, such as Ctrl+Alt+K.")?;
    if toggle == hold {
        return Err("Choose a different shortcut for each recording mode.".into());
    }
    if let (Ok(search), Ok(find)) = (Shortcut::from_str("Ctrl+K"), Shortcut::from_str("Ctrl+F")) {
        if [search, find].contains(&toggle) || [search, find].contains(&hold) {
            return Err("Ctrl+K and Ctrl+F are used for search. Add another modifier.".into());
        }
    }
    controls.microphone = controls.microphone.filter(|value| !value.is_empty());
    controls
        .save()
        .map_err(|e| format!("Could not save settings: {e}"))?;
    *state(&app).capture_rules.lock().unwrap() = controls.capture_rules;
    *state(&app).microphone.lock().unwrap() = controls.microphone;
    settings_state(app)
}

#[tauri::command]
pub async fn pick_journal_folder(window: WebviewWindow) -> Result<Option<String>, String> {
    let directory = state(window.app_handle()).journal.dir.clone();
    Ok(window
        .dialog()
        .file()
        .set_parent(&window)
        .set_directory(directory)
        .set_title("Choose journal folder")
        .blocking_pick_folder()
        .and_then(|path| path.into_path().ok())
        .map(|path| path.display().to_string()))
}

#[tauri::command]
pub async fn list_microphones() -> Result<Vec<audio::Microphone>, String> {
    tauri::async_runtime::spawn_blocking(audio::microphones)
        .await
        .map_err(|e| e.to_string())?
}

#[derive(Serialize)]
pub struct MicSample {
    rate: u32,
    samples: Vec<f32>,
    peak: f32,
}

#[tauri::command]
pub async fn test_microphone(app: AppHandle, device: Option<String>) -> Result<MicSample, String> {
    tauri::async_runtime::spawn_blocking(move || {
        let st = state(&app);
        {
            let mode = st.mode.lock().unwrap();
            if mode.is_some() || st.mic_testing.swap(true, Ordering::SeqCst) {
                return Err("Finish the current recording or test first.".into());
            }
        }
        refresh(&app);
        let result = st
            .rec
            .start(device.filter(|value| !value.is_empty()))
            .map(|()| {
                std::thread::sleep(Duration::from_secs(4));
                st.rec.stop()
            });
        st.mic_testing.store(false, Ordering::SeqCst);
        refresh(&app);
        let samples = result?;
        if samples.is_empty() {
            return Err("The microphone returned no audio.".into());
        }
        let peak = samples
            .iter()
            .fold(0.0_f32, |peak, sample| peak.max(sample.abs()));
        Ok(MicSample {
            rate: WHISPER_RATE,
            samples,
            peak,
        })
    })
    .await
    .map_err(|e| e.to_string())?
}

#[tauri::command]
pub fn test_reminder(app: AppHandle) {
    *state(&app).test_reminder.lock().unwrap() = Some(Local::now());
    reminder_changed(&app);
}

pub fn reopen_marker() -> std::path::PathBuf {
    config::config_dir().join(".reopen-settings")
}

#[tauri::command]
pub fn restart_settings(app: AppHandle) -> Result<(), String> {
    let st = state(&app);
    let mode = st.mode.lock().unwrap();
    if mode.is_some()
        || st.mic_testing.load(Ordering::SeqCst)
        || st.pending.load(Ordering::SeqCst) > 0
    {
        return Err("Finish recording, transcription, or the microphone test first.".into());
    }
    std::fs::write(reopen_marker(), b"").map_err(|e| e.to_string())?;
    drop(mode);
    app.request_restart();
    Ok(())
}
