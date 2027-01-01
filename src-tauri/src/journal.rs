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

pub fn entry_heading(when: &DateTime<Local>, label: Option<&str>, seconds: f32) -> String {
    let mut heading = fmt_clock(when);
    if let Some(label) = label {
        heading.push_str(&format!(" · {label}"));
    }
    heading.push_str(&format!(" · {}", fmt_duration(seconds)));
    heading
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
        let heading = entry_heading(when, label, seconds);
        write!(f, "## {heading}\n\n{}\n\n", text.trim())?;
        Ok(path)
    }

    pub fn append_typed(&self, when: &DateTime<Local>, text: &str) -> Result<(), String> {
        let text = normalize_newlines(text);
        let text = text.trim();
        if text.is_empty() || text.lines().any(|line| line.starts_with("## ")) {
            return Err("Enter one note without Markdown entry headings.".into());
        }
        let date = when.date_naive().to_string();
        let base = self.read_day(&date)?.text;
        let mut edited = if base.is_empty() {
            format!("# {}", fmt_day_title(when.date_naive()))
        } else {
            base.trim_end_matches('\n').to_string()
        };
        edited.push_str(&format!("\n\n## {} · typed\n\n{text}\n\n", fmt_clock(when)));
        self.save_day(&date, &edited, &base, 0)?;
        Ok(())
    }

    pub(crate) fn days(&self) -> Vec<NaiveDate> {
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
                        .map(|t| history_text(&t).to_lowercase().contains(&q))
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

    pub fn recent_days(&self) -> Vec<DayText> {
        let mut entries = 0;
        let mut recent = Vec::new();
        for day in self.days().into_iter().take(4) {
            let Ok(text) = self.read_day(&day.format("%Y-%m-%d").to_string()) else { continue };
            entries += count_entries(&text.text);
            recent.push(text);
            if entries >= 6 { break; }
        }
        recent
    }

    fn parse(date: &str) -> Result<NaiveDate, String> {
        NaiveDate::parse_from_str(date, "%Y-%m-%d").map_err(|e| e.to_string())
    }

    /// Keeps the last 30 versions of each day in .history/<date>/.
    fn backup(&self, date: &str, text: &str) {
        let dir = self.dir.join(".history").join(date);
        if fs::create_dir_all(&dir).is_err() {
            return;
        }
        let name = format!("{}.md", Local::now().format("%Y%m%d-%H%M%S%.3f"));
        let _ = fs::write(dir.join(name), text);
        let mut old: Vec<_> = fs::read_dir(&dir).into_iter().flatten().flatten().map(|e| e.path()).collect();
        old.sort();
        while old.len() > 30 {
            let _ = fs::remove_file(old.remove(0));
        }
    }

    pub fn read_day(&self, date: &str) -> Result<DayText, String> {
        let path = self.day_file(Self::parse(date)?);
        let text = read_or_empty(&path).map_err(|e| e.to_string())?;
        Ok(DayText { date: date.into(), text })
    }

    /// Saves your edits. `base` is the text you started editing from and
    /// `deleted` is how many entries you deleted on purpose.
    ///
    /// Safety rules, so a save can never silently lose entries:
    /// * If the file on disk no longer starts with `base`, it changed in a way
    ///   other than a new capture being appended, and the save is refused.
    /// * If your edited text has fewer entries than `base` minus `deleted`, the
    ///   save is refused.
    /// * Captures only ever add to the end of a file, so anything appended on
    ///   disk since `base` is kept after your edits.
    /// * The previous version is copied to `.history` before every save.
    pub fn save_day(
        &self,
        date: &str,
        edited: &str,
        base: &str,
        deleted: usize,
    ) -> Result<DayText, String> {
        let path = self.day_file(Self::parse(date)?);
        let _g = self.lock.lock().unwrap();
        let edited = normalize_newlines(edited);
        let base = normalize_newlines(base);
        let disk = read_or_empty(&path).map_err(|e| e.to_string())?;
        let Some(tail) = disk.strip_prefix(base.as_str()) else {
            crate::log(&format!("Refused save of {date}: file changed on disk"));
            return Err("The file changed outside the journal window, so nothing was saved. \
                        Reopen the day to see the latest version."
                .into());
        };
        let need = count_entries(&base).saturating_sub(deleted);
        if count_entries(&edited) < need {
            crate::log(&format!(
                "Refused save of {date}: {} entries would become {} (deleted {deleted})",
                count_entries(&base),
                count_entries(&edited)
            ));
            return Err("That save would have removed entries, so nothing was saved.".into());
        }
        if !disk.is_empty() {
            self.backup(date, &disk);
        }
        let mut merged = edited.clone();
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

/// Files written by the Python version (or edited in Notepad) use Windows line
/// endings; everything inside the app works with "\n".
fn normalize_newlines(s: &str) -> String {
    s.replace("\r\n", "\n").replace('\r', "\n")
}

/// Preserve line endings for searches that span multiple lines.
fn history_text(markdown: &str) -> String {
    let mut visible = String::with_capacity(markdown.len());
    for line in markdown.split_inclusive('\n') {
        if line.starts_with("## ") {
            let heading = line.trim_end_matches(['\r', '\n']);
            let unpinned = heading.strip_suffix(crate::pins::PIN).unwrap_or(heading);
            visible.push_str(crate::recovery::display_heading(unpinned));
            visible.push_str(&line[heading.len()..]);
        } else {
            visible.push_str(line);
        }
    }
    visible
}

/// Number of "## " entry headings.
pub fn count_entries(s: &str) -> usize {
    s.lines().filter(|l| l.starts_with("## ")).count()
}

fn read_or_empty(path: &Path) -> std::io::Result<String> {
    match fs::read_to_string(path) {
        Ok(s) => Ok(normalize_newlines(s.trim_start_matches('\u{feff}'))),
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(String::new()),
        Err(e) => Err(e),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use chrono::TimeZone;

    fn tmp_journal() -> Journal {
        static N: std::sync::atomic::AtomicUsize = std::sync::atomic::AtomicUsize::new(0);
        let n = N.fetch_add(1, std::sync::atomic::Ordering::SeqCst);
        let dir = std::env::temp_dir().join(format!("vj-test-{}-{n}", std::process::id()));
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
    fn quick_capture_is_one_entry_and_survives_pending_edits() {
        let j = tmp_journal();
        let t = Local.with_ymd_and_hms(2026, 12, 13, 9, 0, 0).unwrap();
        assert!(j.append_typed(&t, "  ").is_err());
        assert!(j.append_typed(&t, "Note\n## extra").is_err());
        j.append_typed(&t, "First").unwrap();
        let base = j.read_day("2026-12-13").unwrap().text;
        j.append_typed(&t, "  One\r\nTwo ").unwrap();
        let saved = j.save_day("2026-12-13", &base.replace("First", "Edited"), &base, 0).unwrap();
        assert_eq!(count_entries(&saved.text), 2);
        assert!(saved.text.contains("Edited"));
        assert!(saved.text.ends_with("## 9:00 AM · typed\n\nOne\nTwo\n\n"));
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
        let saved = j.save_day("2026-12-13", &edited, &base, 0).unwrap().text;
        assert!(saved.contains("Edited."));
        assert!(saved.contains("Arrived later."));
        assert!(!saved.contains("Original."));
        assert_eq!(fs::read_to_string(j.day_file(t.date_naive())).unwrap(), saved);
        let days = j.list_days("later");
        assert_eq!(days.len(), 1);
        assert!(j.list_days("nothing-like-this").is_empty());
    }

    #[test]
    fn history_hides_only_entry_marker_suffixes() {
        let j = tmp_journal();
        let pin = crate::pins::PIN;
        let audio = " <!-- vj:audio:123456789012345 -->";
        let raw = format!(
            "# Saturday\n## typed{pin}\r\nThoughts\n## recovered{audio}\n## both{audio}{pin}"
        );
        fs::write(j.dir.join("2026-12-12.md"), &raw).unwrap();
        for query in ["pin", "audio", "123456789012345", "vj:", "<!--"] {
            assert!(j.list_days(query).is_empty(), "{query}");
        }
        for query in ["Saturday", " TYPED ", "recovered", "both", "Thoughts"] {
            assert_eq!(j.list_days(query).len(), 1, "{query}");
        }
        assert_eq!(j.read_day("2026-12-12").unwrap().text, normalize_newlines(&raw));
        assert_eq!(fs::read_to_string(j.dir.join("2026-12-12.md")).unwrap(), raw);

        let body = format!("## typed\nA pin\nLiteral{pin}\nLiteral{audio}");
        fs::write(j.dir.join("2026-12-13.md"), body).unwrap();
        for query in ["pin", pin, audio] {
            let days = j.list_days(query);
            assert_eq!(days.len(), 1);
            assert_eq!(days[0].date, "2026-12-13");
        }
    }

    #[test]
    fn empty_history_query_includes_unreadable_days() {
        let j = tmp_journal();
        fs::write(j.dir.join("2026-12-12.md"), [0xff]).unwrap();
        assert_eq!(j.list_days("").len(), 1);
        assert!(j.list_days("typed").is_empty());
    }

    #[test]
    fn crlf_files_and_refusals() {
        let j = tmp_journal();
        let path = j.dir.join("2026-12-12.md");
        let crlf = "# Saturday, December 12, 2026\r\n\r\n## 00:22 · dictation\r\n\r\nHello\r\n\r\n## 00:23 · quick note\r\n\r\nBye\r\n\r\n";
        fs::write(&path, crlf).unwrap();
        let base = j.read_day("2026-12-12").unwrap().text;
        assert!(!base.contains('\r'));
        assert_eq!(count_entries(&base), 2);
        // Dropping entries without deleting them on purpose is refused, file untouched.
        let empty = "# Saturday, December 12, 2026\n\n";
        assert!(j.save_day("2026-12-12", empty, &base, 0).is_err());
        assert_eq!(fs::read_to_string(&path).unwrap(), crlf);
        // A stale base (file changed underneath) is refused.
        assert!(j.save_day("2026-12-12", &base, "# something else\n", 0).is_err());
        assert_eq!(fs::read_to_string(&path).unwrap(), crlf);
        // Deleting one entry on purpose works, and the old version is backed up.
        let one = base.replace("## 00:23 · quick note\n\nBye\n\n", "");
        let saved = j.save_day("2026-12-12", &one, &base, 1).unwrap().text;
        assert_eq!(count_entries(&saved), 1);
        let hist: Vec<_> = fs::read_dir(j.dir.join(".history").join("2026-12-12")).unwrap().collect();
        assert_eq!(hist.len(), 1);
    }
}
