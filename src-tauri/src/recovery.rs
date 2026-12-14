use crate::{journal::Journal, state, Job, Mode, WHISPER_RATE};
use chrono::{Local, NaiveDateTime};
use std::{
    fs,
    path::{Path, PathBuf},
    sync::{atomic::Ordering, mpsc::channel, Mutex},
};
use tauri::{AppHandle, Emitter};

fn stamp(name: &str) -> Result<NaiveDateTime, String> {
    let stem = name.strip_suffix(".wav").ok_or("Invalid recording")?;
    let fmt = match stem.len() {
        19 => "%Y-%m-%d_%H-%M-%S",
        29 => "%Y-%m-%d_%H-%M-%S_%9f",
        _ => return Err("Invalid recording".into()),
    };
    let date = NaiveDateTime::parse_from_str(stem, fmt).map_err(|e| e.to_string())?;
    if date.format(fmt).to_string() != stem {
        return Err("Invalid recording".into());
    }
    Ok(date)
}

fn path(dir: &Path, name: &str) -> Result<PathBuf, String> {
    stamp(name)?;
    let root = dir.join("_unsaved_audio");
    let file = root.join(name);
    if !root.symlink_metadata().map_err(|e| e.to_string())?.is_dir()
        || !file
            .symlink_metadata()
            .map_err(|e| e.to_string())?
            .is_file()
    {
        return Err("Recording unavailable".into());
    }
    Ok(file)
}

#[tauri::command]
pub fn recoveries(app: AppHandle) -> Result<Vec<String>, String> {
    let dir = state(&app).journal.dir.join("_unsaved_audio");
    let entries = match fs::read_dir(dir) {
        Ok(v) => v,
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => return Ok(vec![]),
        Err(e) => return Err(e.to_string()),
    };
    let mut names = Vec::new();
    for item in entries {
        let item = item.map_err(|e| e.to_string())?;
        let name = item.file_name().to_string_lossy().into_owned();
        if stamp(&name).is_ok() && item.file_type().is_ok_and(|t| t.is_file()) {
            names.push(name)
        }
    }
    names.sort_unstable_by(|a, b| b.cmp(a));
    Ok(names)
}

fn read(dir: &Path, name: &str) -> Result<Vec<u8>, String> {
    let bytes = fs::read(path(dir, name)?).map_err(|e| e.to_string())?;
    // Only decode the fixed 16-bit mono WAV layout written by keep_audio.
    if bytes.len() <= 44
        || &bytes[..4] != b"RIFF"
        || &bytes[8..16] != b"WAVEfmt "
        || bytes[20..24] != [1, 0, 1, 0]
        || bytes[24..28] != WHISPER_RATE.to_le_bytes()
        || bytes[34..36] != [16, 0]
        || &bytes[36..40] != b"data"
        || bytes[40..44] != ((bytes.len() - 44) as u32).to_le_bytes()
        || bytes.len() % 2 != 0
    {
        return Err("Incomplete or unsupported recording. The file is unchanged.".into());
    }
    Ok(bytes)
}

#[tauri::command]
pub async fn recording_bytes(app: AppHandle, name: String) -> Result<tauri::ipc::Response, String> {
    tauri::async_runtime::spawn_blocking(move || {
        read(&state(&app).journal.dir, &name).map(tauri::ipc::Response::new)
    })
    .await
    .map_err(|e| e.to_string())?
}

#[tauri::command]
pub async fn retry_recording(app: AppHandle, name: String) -> Result<String, String> {
    tauri::async_runtime::spawn_blocking(move || {
        let st = state(&app);
        let bytes = read(&st.journal.dir, &name)?;
        let audio = bytes[44..]
            .chunks_exact(2)
            .map(|v| i16::from_le_bytes([v[0], v[1]]) as f32 / 32768.)
            .collect();
        let (send, recv) = channel();
        let job = Job {
            started: Local::now(),
            audio,
            mode: Mode::Toggle,
            preview: Some(send),
        };
        st.pending.fetch_add(1, Ordering::SeqCst);
        if st.jobs.lock().unwrap().send(job).is_err() {
            st.pending.fetch_sub(1, Ordering::SeqCst);
            return Err("Transcription unavailable".into());
        }
        crate::refresh(&app);
        recv.recv().map_err(|_| "Transcription stopped")?
    })
    .await
    .map_err(|e| e.to_string())?
}

pub fn display_heading(heading: &str) -> &str {
    if let Some((title, id)) = heading.split_once(" <!-- vj:audio:") {
        if id
            .strip_suffix(" -->")
            .is_some_and(|n| n.len() == 15 && n.bytes().all(|b| b.is_ascii_digit()))
        {
            return title;
        }
    }
    heading
}

fn save(journal: &Journal, name: &str, text: &str) -> Result<String, String> {
    static SAVE: Mutex<()> = Mutex::new(());
    let _guard = SAVE.lock().unwrap();
    let time = stamp(name)?;
    let file = path(&journal.dir, name)?;
    let archive = file.parent().unwrap().join("recovered");
    fs::create_dir_all(&archive).map_err(|e| e.to_string())?;
    if archive.join(name).exists() {
        return Err("A recording with that name is already archived.".into());
    }
    let date = time.date().to_string();
    let base = journal.read_day(&date)?.text;
    let heading = format!(
        "## {} · recovered <!-- vj:audio:{} -->",
        time.format("%-I:%M %p"),
        time.format("%H%M%S%f")
    );
    let text = text.trim();
    if text.is_empty() || text.lines().any(|l| l.starts_with("## ")) {
        return Err("Enter one transcript without entry headings.".into());
    }
    // A previous attempt might have committed the entry but failed to archive the WAV.
    if !base
        .lines()
        .any(|l| l.trim_end_matches(crate::pins::PIN) == heading)
    {
        let mut out = if base.is_empty() {
            format!("# {}", crate::journal::fmt_day_title(time.date()))
        } else {
            base.clone()
        };
        out.push_str(&format!("\n\n{heading}\n\n{text}\n\n"));
        journal.save_day(&date, &out, &base, 0)?;
    }
    fs::rename(file, archive.join(name))
        .map_err(|e| format!("Entry saved. Could not archive audio: {e}"))?;
    Ok(date)
}

#[tauri::command]
pub async fn save_recovered(app: AppHandle, name: String, text: String) -> Result<String, String> {
    let st = state(&app);
    let date = tauri::async_runtime::spawn_blocking(move || save(&st.journal, &name, &text))
        .await
        .map_err(|e| e.to_string())??;
    let _ = app.emit_to("main", "journal-changed", &date);
    Ok(date)
}

#[test]
fn recovery_is_scoped_and_idempotent() {
    let dir = std::env::temp_dir().join(format!(
        "vj-recovery-{}",
        Local::now().timestamp_nanos_opt().unwrap()
    ));
    let journal = Journal::new(dir.clone());
    let name = "2026-12-13_12-00-00_123456789.wav";
    assert!(stamp("../2026-12-13_12-00-00.wav").is_err());
    assert!(stamp("2026-12-13_12-00-00.wav").is_ok());
    let root = dir.join("_unsaved_audio");
    fs::create_dir_all(&root).unwrap();
    fs::write(root.join(name), b"bad").unwrap();
    assert!(read(&dir, name).is_err());
    assert_eq!(save(&journal, name, "Buy milk").unwrap(), "2026-12-13");
    assert!(save(&journal, name, "Buy milk").is_err());
    fs::rename(root.join("recovered").join(name), root.join(name)).unwrap();
    save(&journal, name, "Buy milk").unwrap();
    assert_eq!(
        journal
            .read_day("2026-12-13")
            .unwrap()
            .text
            .matches("Buy milk")
            .count(),
        1
    );
    fs::remove_dir_all(dir).unwrap();
}
