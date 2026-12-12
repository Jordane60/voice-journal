//! Daily Markdown files: one YYYY-MM-DD.md per day, each capture under a heading.

use chrono::{DateTime, Datelike, Local, NaiveDate};
use serde::Serialize;
use std::fs::{self, OpenOptions};
use std::io::Write;
use std::path::{Path, PathBuf};
use std::sync::Mutex;

pub struct Journal {
    pub dir: PathBuf,
    lock: Mutex<()>,
}

#[derive(Serialize)]
pub struct DayInfo {
    pub date: String,
    pub label: String,
}

#[derive(Serialize)]
pub struct DayText {
    pub date: String,
    pub text: String,
}

pub fn fmt_duration(seconds: f32) -> String {
    let s = seconds.round() as u64;
    if s >= 60 {
        format!("{}:{:02}", s / 60, s % 60)
    } else {
        format!("{s}s")
    }
}

/// "12:22 AM"
pub fn fmt_clock(t: &DateTime<Local>) -> String {
    let s = t.format("%I:%M %p").to_string();
    s.strip_prefix('0').map(str::to_string).unwrap_or(s)
}

pub fn fmt_day_title(d: NaiveDate) -> String {
    format!("{}, {} {}, {}", d.format("%A"), d.format("%B"), d.day(), d.year())
}

impl Journal {
    pub fn new(dir: PathBuf) -> Self {
        let _ = fs::create_dir_all(&dir);
        Self { dir, lock: Mutex::new(()) }
    }

    pub fn day_file(&self, d: NaiveDate) -> PathBuf {
        self.dir.join(format!("{}.md", d.format("%Y-%m-%d")))
    }

    pub fn append(
        &self,
        when: &DateTime<Local>,
        text: &str,
        label: Option<&str>,
        seconds: f32,
    ) -> std::io::Result<PathBuf> {
        let _g = self.lock.lock().unwrap();
        let path = self.day_file(when.date_naive());
        let new = !path.exists();
        let mut f = OpenOptions::new().create(true).append(true).open(&path)?;
        if new {
            writeln!(f, "# {}\n", fmt_day_title(when.date_naive()))?;
        }
        let mut heading = format!("## {}", fmt_clock(when));
        if let Some(l) = label {
            heading.push_str(&format!(" · {l}"));
        }
        heading.push_str(&format!(" · {}", fmt_duration(seconds)));
        write!(f, "{heading}\n\n{}\n\n", text.trim())?;
        Ok(path)
    }

    fn days(&self) -> Vec<NaiveDate> {
        let mut days: Vec<NaiveDate> = fs::read_dir(&self.dir)
            .into_iter()
            .flatten()
            .flatten()
            .filter_map(|e| {
                let name = e.file_name().to_string_lossy().into_owned();
                let stem = name.strip_suffix(".md")?;
                NaiveDate::parse_from_str(stem, "%Y-%m-%d").ok()
            })
            .collect();
        days.sort_unstable_by(|a, b| b.cmp(a));
        days
    }

    pub fn list_days(&self, query: &str) -> Vec<DayInfo> {
        let q = query.trim().to_lowercase();
        let today = Local::now().date_naive();
        self.days()
            .into_iter()
            .filter(|d| {
                q.is_empty()
                    || fs::read_to_string(self.day_file(*d))
                        .map(|t| t.to_lowercase().contains(&q))
                        .unwrap_or(false)
            })
            .map(|d| DayInfo {
                date: d.format("%Y-%m-%d").to_string(),
                label: if d == today {
                    "Today".into()
                } else if Some(d) == today.pred_opt() {
                    "Yesterday".into()
                } else {
                    format!("{}, {} {}, {}", d.format("%a"), d.format("%b"), d.day(), d.year())
                },
            })
            .collect()
    }

    fn parse(date: &str) -> Result<NaiveDate, String> {
        NaiveDate::parse_from_str(date, "%Y-%m-%d").map_err(|e| e.to_string())
    }

    pub fn read_day(&self, date: &str) -> Result<DayText, String> {
        let path = self.day_file(Self::parse(date)?);
        let text = read_or_empty(&path).map_err(|e| e.to_string())?;
        Ok(DayText { date: date.into(), text })
    }

    /// Saves your edits. `base` is the text you started editing from. Captures
    /// only ever add to the end of a file, so anything added on disk since then
    /// is kept after your edits instead of being overwritten.
    pub fn save_day(&self, date: &str, edited: &str, base: &str) -> Result<DayText, String> {
        let path = self.day_file(Self::parse(date)?);
        let _g = self.lock.lock().unwrap();
        let disk = read_or_empty(&path).map_err(|e| e.to_string())?;
        let tail = disk.strip_prefix(base).unwrap_or("");
        let mut merged = edited.to_string();
        if !tail.trim().is_empty() {
            if !merged.ends_with('\n') {
                merged.push('\n');
            }
            if !merged.ends_with("\n\n") {
                merged.push('\n');
            }
            merged.push_str(tail.trim_start_matches('\n'));
        }
        // Write to a temp file first so a crash never leaves a half-written day.
        let tmp = path.with_extension("md.tmp");
        fs::write(&tmp, &merged).map_err(|e| e.to_string())?;
        fs::rename(&tmp, &path).map_err(|e| e.to_string())?;
        Ok(DayText { date: date.into(), text: merged })
    }
}

fn read_or_empty(path: &Path) -> std::io::Result<String> {
    match fs::read_to_string(path) {
        Ok(s) => Ok(s),
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(String::new()),
        Err(e) => Err(e),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use chrono::TimeZone;

    fn tmp_journal() -> Journal {
        let dir = std::env::temp_dir().join(format!("vj-test-{}", std::process::id()));
        let _ = fs::remove_dir_all(&dir);
        Journal::new(dir)
    }

    #[test]
    fn append_and_headings() {
        let j = tmp_journal();
        let t = Local.with_ymd_and_hms(2026, 12, 12, 0, 22, 0).unwrap();
        j.append(&t, " First thought. ", Some("quick note"), 8.4).unwrap();
        let t2 = Local.with_ymd_and_hms(2026, 12, 12, 21, 40, 0).unwrap();
        j.append(&t2, "Long one.", Some("dictation"), 754.0).unwrap();
        let text = j.read_day("2026-12-12").unwrap().text;
        assert_eq!(
            text,
            "# Saturday, December 12, 2026\n\n## 12:22 AM · quick note · 8s\n\nFirst thought.\n\n\
             ## 9:40 PM · dictation · 12:34\n\nLong one.\n\n"
        );
    }

    #[test]
    fn save_keeps_new_captures() {
        let j = tmp_journal();
        let t = Local.with_ymd_and_hms(2026, 12, 13, 9, 0, 0).unwrap();
        j.append(&t, "Original.", None, 3.0).unwrap();
        let base = j.read_day("2026-12-13").unwrap().text;
        // A capture lands while the user is editing.
        j.append(&t, "Arrived later.", None, 2.0).unwrap();
        let edited = base.replace("Original.", "Edited.");
        let saved = j.save_day("2026-12-13", &edited, &base).unwrap().text;
        assert!(saved.contains("Edited."));
        assert!(saved.contains("Arrived later."));
        assert!(!saved.contains("Original."));
        assert_eq!(fs::read_to_string(j.day_file(t.date_naive())).unwrap(), saved);
        let days = j.list_days("later");
        assert_eq!(days.len(), 1);
        assert!(j.list_days("nothing-like-this").is_empty());
    }
}
