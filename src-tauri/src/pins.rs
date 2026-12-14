use crate::{journal::Journal, state};
use serde::Serialize;
use tauri::AppHandle;

pub const PIN: &str = " <!-- vj:pin -->";

#[derive(Serialize)]
pub struct Pin {
    date: String,
    index: usize,
    heading: String,
    excerpt: String,
}

fn list(journal: &Journal) -> Result<Vec<Pin>, String> {
    let mut pins = Vec::new();
    for day in journal.days() {
        let date = day.to_string();
        let text = journal.read_day(&date)?.text;
        if !text.contains(PIN) {
            continue;
        }
        for (index, (raw, body)) in crate::search::entries(&text).enumerate() {
            if let Some(heading) = raw.strip_suffix(PIN) {
                pins.push(Pin {
                    date: date.clone(),
                    index,
                    heading: crate::recovery::display_heading(heading).into(),
                    excerpt: body.chars().take(150).collect(),
                });
            }
        }
    }
    Ok(pins)
}

#[tauri::command]
pub async fn pinned_entries(app: AppHandle) -> Result<Vec<Pin>, String> {
    tauri::async_runtime::spawn_blocking(move || list(&state(&app).journal))
        .await
        .map_err(|e| e.to_string())?
}

#[test]
fn pin_tracks_second_duplicate_heading() {
    let dir = std::env::temp_dir().join(format!(
        "vj-pin-{}",
        chrono::Local::now().timestamp_nanos_opt().unwrap()
    ));
    let journal = Journal::new(dir.clone());
    let text = format!("## 9 AM\nfirst\n## 9 AM{PIN}\nsecond");
    journal.save_day("2026-12-13", &text, "", 0).unwrap();
    let pins = list(&journal).unwrap();
    assert_eq!(pins.len(), 1);
    assert_eq!(pins[0].index, 1);
    assert_eq!(pins[0].excerpt, "second");
    std::fs::remove_dir_all(dir).unwrap();
}
