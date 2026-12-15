use crate::{open_view, settings, state};
use serde::Serialize;
use std::sync::atomic::{AtomicU64, Ordering};
use tauri::{AppHandle, Emitter, Manager, WebviewWindow};

#[derive(Clone, Serialize)]
pub struct Request {
    id: u64,
    restart: bool,
    target: Option<&'static str>,
}

fn notify(app: &AppHandle) {
    for label in ["main", "quick"] {
        let _ = app.emit_to(label, "shutdown-changed", ());
    }
}

fn available(app: &AppHandle) -> Result<(), String> {
    let st = state(app);
    if st.mode.lock().unwrap().is_some()
        || st.mic_testing.load(Ordering::SeqCst)
        || st.pending.load(Ordering::SeqCst) != 0
    {
        return Err("Finish recording, transcription, or microphone testing first.".into());
    }
    if !st.unsaved_recordings.lock().unwrap().is_empty() {
        open_view(app, "review");
        return Err("Resolve the recordings held in memory in Review before continuing.".into());
    }
    Ok(())
}

fn finish(app: &AppHandle, restart: bool) -> Result<(), String> {
    available(app)?;
    if restart {
        std::fs::write(settings::reopen_marker(), b"").map_err(|e| e.to_string())?;
        app.request_restart();
    } else {
        app.exit(0);
    }
    Ok(())
}

pub fn begin(app: &AppHandle, restart: bool) -> Result<(), String> {
    static NEXT: AtomicU64 = AtomicU64::new(1);
    available(app)?;
    let target = {
        let st = state(app);
        let mut request = st.shutdown.lock().unwrap();
        if request.is_some() {
            return Err("A quit or restart is already in progress.".into());
        }
        if st.quick_opening.load(Ordering::SeqCst) {
            return Err("Quick capture is opening. Try again in a moment.".into());
        }
        let target = ["main", "quick"]
            .into_iter()
            .find(|label| app.get_webview_window(label).is_some());
        *request = Some(Request {
            id: NEXT.fetch_add(1, Ordering::Relaxed),
            restart,
            target,
        });
        target
    };
    if target.is_some() {
        notify(app);
        Ok(())
    } else {
        let result = finish(app, restart);
        if result.is_err() {
            *state(app).shutdown.lock().unwrap() = None;
        }
        result
    }
}

#[tauri::command]
pub fn shutdown_request(window: WebviewWindow) -> Option<Request> {
    state(window.app_handle()).shutdown.lock().unwrap().clone()
}

#[tauri::command]
pub fn show_shutdown_prompt(window: WebviewWindow, id: u64) -> Result<(), String> {
    let request = shutdown_request(window.clone());
    if !request.is_some_and(|r| r.id == id && r.target == Some(window.label())) {
        return Err("The quit or restart request changed.".into());
    }
    let _ = window.unminimize();
    window.show().map_err(|e| e.to_string())?;
    let _ = window.set_focus();
    Ok(())
}

#[tauri::command]
pub async fn answer_shutdown(window: WebviewWindow, id: u64, proceed: bool) -> Result<(), String> {
    let app = window.app_handle();
    let st = state(app);
    let (target, restart) = {
        let mut request = st.shutdown.lock().unwrap();
        let Some(active) = request
            .as_mut()
            .filter(|r| r.id == id && r.target == Some(window.label()))
        else {
            return Ok(());
        };
        if !proceed {
            *request = None;
            drop(request);
            notify(app);
            return Ok(());
        }
        active.target = if window.label() == "main" && app.get_webview_window("quick").is_some() {
            Some("quick")
        } else {
            None
        };
        (active.target, active.restart)
    };
    if target.is_some() {
        notify(app);
        return Ok(());
    }
    let result = finish(app, restart);
    if let Err(error) = &result {
        *st.shutdown.lock().unwrap() = None;
        notify(app);
        let _ = app.emit_to("main", "shutdown-error", error);
    }
    result
}
