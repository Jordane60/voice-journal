//! Settings in %APPDATA%\VoiceJournal\config.json (same file the Python version used).

use serde::{Deserialize, Serialize};
use std::path::PathBuf;

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(default)]
pub struct Config {
    /// Where daily Markdown files go.
    pub journal_folder: String,
    /// Press once to start, again to stop.
    pub toggle_hotkey: String,
    /// Hold to talk, release to stop.
    pub hold_hotkey: String,
    /// Whisper model name; the file is ggml-<model>.bin from the whisper.cpp model list.
    pub model: String,
    /// "en", or empty for auto-detect.
    pub language: String,
    /// Folder for downloaded models. Empty = "models" next to the .exe.
    pub model_folder: Option<String>,
    /// Use the graphics card (Vulkan or CUDA build). Falls back to CPU if unavailable.
    pub use_gpu: bool,
    /// Show the on-screen pill while recording.
    pub overlay: bool,
    /// Add "dictation" / "quick note" to each heading.
    pub label_entries: bool,
    /// Input device name; empty = Windows default.
    pub microphone: Option<String>,
}

impl Default for Config {
    fn default() -> Self {
        Self {
            journal_folder: dirs_home().join("Journal").to_string_lossy().into_owned(),
            toggle_hotkey: "ctrl+alt+j".into(),
            hold_hotkey: "ctrl+alt+k".into(),
            model: "large-v3-turbo".into(),
            language: "en".into(),
            model_folder: None,
            use_gpu: true,
            overlay: true,
            label_entries: true,
            microphone: None,
        }
    }
}

fn dirs_home() -> PathBuf {
    std::env::var_os("USERPROFILE")
        .or_else(|| std::env::var_os("HOME"))
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from("."))
}

pub fn config_dir() -> PathBuf {
    std::env::var_os("APPDATA")
        .map(PathBuf::from)
        .unwrap_or_else(|| dirs_home().join(".config"))
        .join("VoiceJournal")
}

pub fn config_path() -> PathBuf {
    config_dir().join("config.json")
}

pub fn exe_dir() -> PathBuf {
    std::env::current_exe()
        .ok()
        .and_then(|p| p.parent().map(|p| p.to_path_buf()))
        .unwrap_or_else(|| PathBuf::from("."))
}

impl Config {
    /// Loads the config, keeping unknown keys from older versions, and writes it
    /// back so new settings show up in the file.
    pub fn load() -> Self {
        let path = config_path();
        let _ = std::fs::create_dir_all(config_dir());
        let mut raw: serde_json::Map<String, serde_json::Value> = std::fs::read_to_string(&path)
            .ok()
            .and_then(|s| serde_json::from_str(&s).ok())
            .unwrap_or_default();
        let cfg: Config = serde_json::from_value(serde_json::Value::Object(raw.clone()))
            .unwrap_or_else(|e| {
                crate::log(&format!("Config has an error ({e}); using defaults"));
                Config::default()
            });
        if let serde_json::Value::Object(known) = serde_json::to_value(&cfg).unwrap() {
            for (k, v) in known {
                raw.insert(k, v);
            }
        }
        // Python-only keys that no longer apply.
        for k in ["cpu_model", "device", "beep"] {
            raw.remove(k);
        }
        let _ = std::fs::write(&path, serde_json::to_string_pretty(&raw).unwrap());
        cfg
    }

    pub fn journal_dir(&self) -> PathBuf {
        PathBuf::from(expand_env(&self.journal_folder))
    }

    pub fn model_dir(&self) -> PathBuf {
        match &self.model_folder {
            Some(f) if !f.trim().is_empty() => PathBuf::from(expand_env(f)),
            _ => exe_dir().join("models"),
        }
    }
}

/// Expands %VAR% references, as Windows paths in the config may use them.
fn expand_env(s: &str) -> String {
    let mut out = String::new();
    let mut rest = s;
    while let Some(start) = rest.find('%') {
        out.push_str(&rest[..start]);
        let after = &rest[start + 1..];
        match after.find('%') {
            Some(end) => {
                let name = &after[..end];
                match std::env::var(name) {
                    Ok(v) => out.push_str(&v),
                    Err(_) => {
                        out.push('%');
                        out.push_str(name);
                        out.push('%');
                    }
                }
                rest = &after[end + 1..];
            }
            None => {
                out.push('%');
                rest = after;
            }
        }
    }
    out.push_str(rest);
    out
}
