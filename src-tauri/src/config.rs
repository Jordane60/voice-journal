//! Settings in %APPDATA%\VoiceJournal\config.json (same file the Python version used).

use serde::{Deserialize, Serialize};
use std::path::PathBuf;

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct CaptureRules {
    pub mode: CaptureMode,
    pub tasks: Vec<String>,
    pub reminders: Vec<String>,
}

#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum CaptureMode { Keyword, Auto }

impl Default for CaptureRules {
    fn default() -> Self {
        Self {
            mode: CaptureMode::Keyword,
            tasks: ["task", "new task", "this is a task", "add a task to"].map(String::from).into(),
            reminders: ["remind me", "i need a reminder"].map(String::from).into(),
        }
    }
}

impl CaptureRules {
    pub fn normalize(&mut self) -> Result<(), String> {
        let mut seen = std::collections::HashSet::new();
        for phrases in [&mut self.tasks, &mut self.reminders] {
            if phrases.is_empty() || phrases.len() > 20 {
                return Err("Enter 1 to 20 phrases in each list.".into());
            }
            for phrase in phrases {
                *phrase = phrase.split_whitespace().collect::<Vec<_>>().join(" ");
                if phrase.chars().count() > 60 || !phrase.chars().any(char::is_alphanumeric) {
                    return Err("Use a word or phrase up to 60 characters long.".into());
                }
                if !seen.insert(phrase.to_lowercase()) {
                    return Err(format!("Use “{phrase}” only once across both lists."));
                }
            }
        }
        Ok(())
    }
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct Controls {
    pub capture_rules: CaptureRules,
    pub journal_folder: String,
    pub microphone: Option<String>,
    pub toggle_hotkey: String,
    pub hold_hotkey: String,
    pub quick_hotkey: String,
    pub journal_hotkey: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(default)]
pub struct Config {
    pub capture_rules: CaptureRules,
    /// Where daily Markdown files go.
    pub journal_folder: String,
    /// Press once to start, again to stop.
    pub toggle_hotkey: String,
    /// Hold to talk, release to stop.
    pub hold_hotkey: String,
    pub quick_hotkey: String,
    pub journal_hotkey: String,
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
            quick_hotkey: "ctrl+alt+n".into(),
            journal_hotkey: "ctrl+alt+o".into(),
            model: "large-v3-turbo".into(),
            language: "en".into(),
            model_folder: None,
            use_gpu: true,
            overlay: true,
            label_entries: true,
            capture_rules: CaptureRules::default(),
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
    pub fn controls(&self) -> Controls {
        Controls {
            capture_rules: self.capture_rules.clone(),
            journal_folder: self.journal_folder.clone(),
            microphone: self.microphone.clone(),
            toggle_hotkey: self.toggle_hotkey.clone(),
            hold_hotkey: self.hold_hotkey.clone(),
            quick_hotkey: self.quick_hotkey.clone(),
            journal_hotkey: self.journal_hotkey.clone(),
        }
    }

    pub fn saved_controls(&self) -> Result<Controls, String> {
        match std::fs::read(config_path()) {
            Ok(bytes) => serde_json::from_slice::<Config>(&bytes)
                .map(|cfg| cfg.controls()).map_err(|e| e.to_string()),
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(self.controls()),
            Err(e) => Err(e.to_string()),
        }
    }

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

impl Controls {
    pub fn save(&self) -> anyhow::Result<()> {
        let folder = PathBuf::from(expand_env(&self.journal_folder));
        anyhow::ensure!(folder.is_absolute() && folder.is_dir(), "Choose an existing journal folder.");
        let path = config_path();
        let mut raw: serde_json::Map<String, serde_json::Value> = match std::fs::read(&path) {
            Ok(bytes) => serde_json::from_slice(&bytes)?,
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => Default::default(),
            Err(e) => return Err(e.into()),
        };
        if let serde_json::Value::Object(values) = serde_json::to_value(self)? {
            raw.extend(values);
        }
        std::fs::create_dir_all(config_dir())?;
        let temp = path.with_extension("json.tmp");
        std::fs::write(&temp, serde_json::to_vec_pretty(&raw)?)?;
        std::fs::rename(temp, path)?;
        Ok(())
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
