use crate::{journal::Journal, state, Job, Mode, State, WHISPER_RATE};
use chrono::{Local, NaiveDateTime};
use serde::{Deserialize, Serialize};
use std::{
    fs,
    io::{self, Write},
    path::{Path, PathBuf},
    sync::{atomic::Ordering, mpsc::channel, Mutex},
};
use tauri::{AppHandle, Emitter, Manager, WebviewWindow};
use tauri_plugin_dialog::DialogExt;

#[derive(Serialize)]
pub struct UnsavedRecording {
    name: String,
    error: String,
    #[serde(skip)]
    wav: Vec<u8>,
}

fn wav_bytes(audio: &[f32]) -> Vec<u8> {
    let size = (audio.len() * 2) as u32;
    let mut wav = Vec::with_capacity(44 + size as usize);
    wav.extend_from_slice(b"RIFF");
    wav.extend_from_slice(&(36 + size).to_le_bytes());
    wav.extend_from_slice(b"WAVEfmt ");
    wav.extend_from_slice(&16u32.to_le_bytes());
    wav.extend_from_slice(&[1, 0, 1, 0]); // PCM, mono
    wav.extend_from_slice(&WHISPER_RATE.to_le_bytes());
    wav.extend_from_slice(&(WHISPER_RATE * 2).to_le_bytes());
    wav.extend_from_slice(&[2, 0, 16, 0]); // block alignment, bits per sample
    wav.extend_from_slice(b"data");
    wav.extend_from_slice(&size.to_le_bytes());
    for sample in audio {
        wav.extend_from_slice(&((sample.clamp(-1.0, 1.0) * 32767.0) as i16).to_le_bytes());
    }
    wav
}

fn write_new(path: &Path, wav: &[u8]) -> io::Result<()> {
    let mut file = fs::OpenOptions::new()
        .write(true)
        .create_new(true)
        .open(path)?;
    let result = file.write_all(wav).and_then(|_| file.sync_all());
    drop(file);
    if result.is_err() {
        let _ = fs::remove_file(path);
    }
    result
}

fn write_backup(dir: &Path, name: &str, wav: &[u8]) -> Result<(), String> {
    static BACKUP: Mutex<()> = Mutex::new(());
    let _guard = BACKUP.lock().unwrap();
    let root = dir.join("_unsaved_audio");
    fs::create_dir_all(&root).map_err(|e| e.to_string())?;
    if !root.symlink_metadata().map_err(|e| e.to_string())?.is_dir() {
        return Err("The audio backup folder is unavailable.".into());
    }
    let file = root.join(name);
    match file.symlink_metadata() {
        // A retry can follow a write that succeeded but could not be verified.
        Ok(_) if read(dir, name).is_ok_and(|bytes| bytes == wav) => return Ok(()),
        Ok(_) => return Err("A different recording already uses this name.".into()),
        Err(error) if error.kind() == io::ErrorKind::NotFound => {}
        Err(error) => return Err(error.to_string()),
    }
    let temp = file.with_extension("partial");
    write_new(&temp, wav).map_err(|e| e.to_string())?;
    if let Err(error) = fs::rename(&temp, &file) {
        let _ = fs::remove_file(temp);
        return Err(error.to_string());
    }
    if read(dir, name)? != wav {
        return Err("The saved recording could not be verified.".into());
    }
    Ok(())
}

pub fn keep_audio(st: &State, job: Job) -> Result<String, String> {
    let name = format!("{}.wav", job.started.format("%Y-%m-%d_%H-%M-%S_%9f"));
    let wav = wav_bytes(&job.audio);
    if let Err(error) = write_backup(&st.journal.dir, &name, &wav) {
        st.unsaved_recordings
            .lock()
            .unwrap()
            .push(UnsavedRecording {
                name,
                wav,
                error: error.clone(),
            });
        return Err(error);
    }
    Ok(name)
}

#[tauri::command]
pub fn unsaved_recordings(app: AppHandle) -> Vec<UnsavedRecording> {
    state(&app)
        .unsaved_recordings
        .lock()
        .unwrap()
        .iter()
        .map(|recording| UnsavedRecording {
            name: recording.name.clone(),
            error: recording.error.clone(),
            wav: Vec::new(),
        })
        .collect()
}

#[derive(Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Resolution {
    Retry,
    Export,
    Discard,
}

#[tauri::command]
pub async fn resolve_unsaved_recording(
    window: WebviewWindow,
    name: String,
    action: Resolution,
) -> Result<bool, String> {
    let app = window.app_handle().clone();
    tauri::async_runtime::spawn_blocking(move || {
        let destination = if matches!(action, Resolution::Export) {
            let Some(path) = window
                .dialog()
                .file()
                .set_parent(&window)
                .set_title("Save recording as")
                .set_file_name(&name)
                .add_filter("WAV audio", &["wav"])
                .blocking_save_file()
            else {
                return Ok(false);
            };
            Some(path.into_path().map_err(|e| e.to_string())?)
        } else {
            None
        };
        let st = state(&app);
        let result = {
            let mut items = st.unsaved_recordings.lock().unwrap();
            let index = items
                .iter()
                .position(|recording| recording.name == name)
                .ok_or("This recording is no longer held in memory.")?;
            let item = &mut items[index];
            let result = match action {
                Resolution::Retry => write_backup(&st.journal.dir, &name, &item.wav),
                Resolution::Export => {
                    write_new(&destination.unwrap(), &item.wav).map_err(|e| e.to_string())
                }
                Resolution::Discard => Ok(()),
            };
            match &result {
                Ok(()) => {
                    items.remove(index);
                }
                Err(error) => item.error = error.clone(),
            }
            result
        };
        crate::tasks_changed(&app);
        crate::refresh(&app);
        result.map(|()| true)
    })
    .await
    .map_err(|e| e.to_string())?
}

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

#[test]
fn backup_errors_leave_audio_available_for_retry_or_export() {
    let dir = std::env::temp_dir().join(format!(
        "vj-backup-{}",
        Local::now().timestamp_nanos_opt().unwrap()
    ));
    fs::create_dir_all(&dir).unwrap();
    let root = dir.join("_unsaved_audio");
    let name = "2026-12-14_10-10-00_123456789.wav";
    let wav = wav_bytes(&[-0.5, 0., 0.5]);
    fs::write(&root, b"blocked").unwrap();
    assert!(write_backup(&dir, name, &wav).is_err());
    assert!(read(&dir, name).is_err());
    fs::remove_file(&root).unwrap();

    write_backup(&dir, name, &wav).unwrap();
    assert_eq!(read(&dir, name).unwrap(), wav);
    assert!(write_backup(&dir, name, &wav).is_ok());
    assert!(write_backup(&dir, name, &wav_bytes(&[0.2])).is_err());
    assert_eq!(fs::read_dir(root).unwrap().count(), 1);
    assert_eq!(read(&dir, name).unwrap(), wav);

    let export = dir.join("export.wav");
    write_new(&export, &wav).unwrap();
    assert!(write_new(&export, b"different").is_err());
    assert_eq!(fs::read(export).unwrap(), wav);
    fs::remove_dir_all(dir).unwrap();
}
