use crate::config::{CaptureMode, CaptureRules};
use chrono::{
    DateTime, Datelike, Days, Local, NaiveDate, NaiveDateTime, NaiveTime, TimeDelta, TimeZone,
    Weekday,
};
use serde::{Deserialize, Serialize};
use std::fs::{self, File};
use std::io::{self, Write};
use std::path::{Path, PathBuf};
use std::str::FromStr;
use std::sync::{Condvar, Mutex};
use std::time::Duration;

#[derive(Clone, Serialize, Deserialize)]
pub struct Task {
    pub id: u64,
    pub title: String,
    pub source: Option<NaiveDate>,
    pub due: Option<DateTime<Local>>,
    #[serde(default)]
    pub planned: Option<NaiveDate>,
    #[serde(default)]
    pub deadline: Option<NaiveDate>,
    pub completed: bool,
    pub reminded: bool,
    #[serde(default)]
    pub entry: Option<Entry>,
    #[serde(default)]
    pub needs_review: bool,
    #[serde(default)]
    pub repeat: Option<Repeat>,
    #[serde(default)]
    repeat_at: Option<DateTime<Local>>,
    #[serde(default)]
    next_created: bool,
}

#[derive(Clone, Serialize, Deserialize)]
pub struct Entry {
    pub date: NaiveDate,
    pub heading: String,
    pub transcript: String,
}

#[derive(Clone, Copy, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Repeat {
    Daily,
    Weekly,
}

#[derive(Clone, Serialize, Deserialize)]
pub struct Reschedule {
    pub id: u64,
    pub query: String,
    pub target: Option<u64>,
    pub due: Option<DateTime<Local>>,
    pub entry: Entry,
    old_due: Option<DateTime<Local>>,
}

#[derive(Serialize)]
pub struct Workspace {
    pub tasks: Vec<Task>,
    pub changes: Vec<Reschedule>,
}

#[derive(Default)]
pub struct CaptureResult {
    pub added: usize,
    pub review: usize,
    pub scheduled: usize,
    pub due: Option<DateTime<Local>>,
    pub first_task: Option<u64>,
}

#[derive(Deserialize)]
pub struct Move {
    pub id: u64,
    pub due: Option<DateTime<Local>>,
    pub deadline: Option<NaiveDate>,
    pub reminded: bool,
}

impl Task {
    pub fn is_due(&self, now: DateTime<Local>) -> bool {
        !self.completed && !self.reminded && self.due.is_some_and(|due| due <= now)
    }
}

#[derive(Default, Serialize, Deserialize)]
struct Data {
    last_id: u64,
    items: Vec<Task>,
    #[serde(default)]
    changes: Vec<Reschedule>,
}

impl Data {
    fn add(&mut self, mut task: Task) -> u64 {
        self.last_id += 1;
        task.id = self.last_id;
        self.items.push(task);
        self.last_id
    }
}

pub struct Tasks {
    path: PathBuf,
    revision: Mutex<u64>,
    changed: Condvar,
}

impl Tasks {
    pub fn new(journal_dir: &Path) -> Self {
        Self {
            path: journal_dir.join(".voice-journal-tasks.json"),
            revision: Mutex::new(0),
            changed: Condvar::new(),
        }
    }

    fn read(&self) -> Result<Data, String> {
        match fs::read(&self.path) {
            Ok(bytes) => serde_json::from_slice(&bytes).map_err(|e| e.to_string()),
            Err(e) if e.kind() == io::ErrorKind::NotFound => Ok(Data::default()),
            Err(e) => Err(e.to_string()),
        }
    }

    fn write(&self, data: &Data) -> anyhow::Result<()> {
        let temp = self.path.with_extension("tmp");
        {
            let mut file = File::create(&temp)?;
            serde_json::to_writer_pretty(&mut file, data)?;
            file.flush()?;
            file.sync_all()?;
        }
        fs::rename(temp, &self.path)?;
        Ok(())
    }

    fn update(&self, change: impl FnOnce(&mut Data) -> Result<(), String>) -> Result<(), String> {
        let mut revision = self.revision.lock().unwrap();
        let mut data = self.read()?;
        change(&mut data)?;
        self.write(&data)
            .map_err(|e| format!("Could not save tasks: {e}"))?;
        *revision = revision.wrapping_add(1);
        self.changed.notify_one();
        Ok(())
    }

    pub fn list(&self) -> Result<Vec<Task>, String> {
        Ok(self.workspace()?.tasks)
    }

    pub fn workspace(&self) -> Result<Workspace, String> {
        let _guard = self.revision.lock().unwrap();
        let data = self.read()?;
        Ok(Workspace {
            tasks: data.items,
            changes: data.changes,
        })
    }

    pub fn reminder_snapshot(&self) -> (u64, Result<Vec<(u64, DateTime<Local>)>, String>) {
        let revision = self.revision.lock().unwrap();
        let deadlines = self.read().map(|data| {
            data.items
                .into_iter()
                .filter(|task| !task.completed && !task.reminded)
                .filter_map(|task| task.due.map(|due| (task.id, due)))
                .collect()
        });
        (*revision, deadlines)
    }

    pub fn wait_for_change(&self, seen: u64, timeout: Duration) {
        let revision = self.revision.lock().unwrap();
        let _ = self
            .changed
            .wait_timeout_while(revision, timeout, |revision| *revision == seen)
            .unwrap();
    }

    pub fn wake_reminders(&self) {
        let mut revision = self.revision.lock().unwrap();
        *revision = revision.wrapping_add(1);
        self.changed.notify_one();
    }

    pub fn plan(&self, id: u64, add: bool) -> Result<(), String> {
        self.update(|data| {
            let task = find(&mut data.items, id)?;
            if task.completed {
                return Err("Task already completed.".into());
            }
            task.planned = add.then(|| Local::now().date_naive());
            Ok(())
        })
    }

    pub fn reschedule(
        &self,
        items: Vec<Move>,
        date: NaiveDate,
        now: DateTime<Local>,
    ) -> Result<(), String> {
        if items.is_empty() || date < now.date_naive() {
            return Err("Select tasks and a future date.".into());
        }
        self.update(|data| {
            for item in items {
                let task = find(&mut data.items, item.id)?;
                if task.completed || task.due != item.due || task.deadline != item.deadline
                    || task.reminded != item.reminded {
                    return Err("A task changed. Reopen the preview.".into());
                }
                let expired = task.deadline.is_some_and(|d| d < now.date_naive());
                if let Some(old) = task.due.filter(|_| task.is_due(now)) {
                    let due = Local
                        .from_local_datetime(&date.and_time(old.time()))
                        .single()
                        .filter(|time| *time > now)
                        .ok_or("Choose a later date with valid local times.")?;
                    schedule(task, Some(due), task.repeat);
                } else if !expired {
                    return Err("Select overdue deadlines or missed reminders.".into());
                }
                if expired {
                    task.deadline = Some(date);
                }
            }
            Ok(())
        })
    }

    #[cfg(test)]
    pub fn save(
        &self,
        id: Option<u64>,
        title: &str,
        due: Option<DateTime<Local>>,
        repeat: Option<Repeat>,
    ) -> Result<(), String> {
        self.save_details(id, title, due, repeat, None, None)
    }

    pub fn save_details(
        &self,
        id: Option<u64>,
        title: &str,
        due: Option<DateTime<Local>>,
        repeat: Option<Repeat>,
        deadline: Option<NaiveDate>,
        planned: Option<bool>,
    ) -> Result<(), String> {
        let title = title.trim();
        if title.is_empty() {
            return Err("Enter a task title.".into());
        }
        if repeat.is_some() && due.is_none() {
            return Err("Choose a reminder time for a repeating task.".into());
        }
        self.update(|data| {
            if let Some(id) = id {
                let task = find(&mut data.items, id)?;
                task.title = title.into();
                task.deadline = deadline;
                if let Some(add) = planned {
                    task.planned = add.then(|| Local::now().date_naive());
                }
                if task.due != due || task.repeat != repeat {
                    schedule(task, due, repeat);
                }
                task.needs_review = false;
            } else {
                let mut task = new_task(title, None);
                task.deadline = deadline;
                if let Some(add) = planned {
                    task.planned = add.then(|| Local::now().date_naive());
                }
                schedule(&mut task, due, repeat);
                data.add(task);
            }
            Ok(())
        })
    }

    pub fn complete(&self, id: u64, completed: bool, now: DateTime<Local>) -> Result<(), String> {
        self.update(|data| {
            let task = find(&mut data.items, id)?;
            if completed && !task.next_created {
                if let Some(next_due) = next_occurrence(task, now) {
                    let mut next = task.clone();
                    next.planned = None;
                    if let (Some(deadline), Some(anchor)) = (task.deadline, task.repeat_at) {
                        next.deadline = deadline
                            .checked_add_signed(next_due.date_naive() - anchor.date_naive());
                    }
                    schedule(&mut next, Some(next_due), task.repeat);
                    next.completed = false;
                    next.next_created = false;
                    task.next_created = true;
                    task.completed = true;
                    data.add(next);
                    return Ok(());
                }
            }
            task.completed = completed;
            Ok(())
        })
    }

    pub fn snooze(&self, id: u64, now: DateTime<Local>) -> Result<(), String> {
        self.update(|data| {
            let task = find(&mut data.items, id)?;
            if !task.is_due(now) {
                return Err("This reminder is no longer due.".into());
            }
            task.due = Some(now + TimeDelta::minutes(10));
            task.reminded = false;
            Ok(())
        })
    }

    pub fn capture(
        &self,
        entry: Entry,
        when: DateTime<Local>,
        rules: &CaptureRules,
    ) -> Result<CaptureResult, String> {
        let parsed = capture_items(&entry.transcript, when, rules);
        let change = parse_move(&entry.transcript);
        let mut result = CaptureResult::default();
        if parsed.is_empty() && change.is_none() {
            return Ok(result);
        }
        self.update(|data| {
            if let Some((query, timing)) = change {
                let target = match_task(&data.items, query);
                let due = move_time(timing, when, target.and_then(|task| task.due));
                let target_id = target.map(|task| task.id);
                let old_due = target.and_then(|task| task.due);
                data.last_id += 1;
                data.changes.push(Reschedule {
                    id: data.last_id,
                    query: query.to_owned(),
                    target: target_id,
                    due,
                    old_due,
                    entry: entry.clone(),
                });
                result.review += 1;
            }
            for item in parsed {
                let mut task = new_task(item.title, Some(entry.clone()));
                schedule(&mut task, item.due, None);
                task.needs_review = item.reminder_requested && item.due.is_none();
                result.review += usize::from(task.needs_review);
                result.added += 1;
                if let Some(due) = item.due {
                    result.scheduled += 1;
                    result.due = Some(result.due.map_or(due, |current| current.min(due)));
                }
                result.first_task.get_or_insert(data.add(task));
            }
            Ok(())
        })?;
        Ok(result)
    }

    pub fn resolve_change(
        &self,
        id: u64,
        target: Option<u64>,
        due: Option<DateTime<Local>>,
    ) -> Result<(), String> {
        self.update(|data| {
            let i = data.changes.iter().position(|change| change.id == id)
                .ok_or("This request no longer exists.")?;
            if let Some(target) = target {
                let due = due.ok_or("Choose a new reminder time.")?;
                let change = &data.changes[i];
                let task = find(&mut data.items, target)?;
                if task.completed {
                    return Err("Choose an open task.".into());
                }
                if change.target == Some(target) && change.old_due != task.due {
                    return Err("This task's time changed since the request. Edit the task directly or dismiss this request.".into());
                }
                schedule(task, Some(due), task.repeat);
                task.needs_review = false;
            }
            data.changes.remove(i);
            Ok(())
        })
    }

    pub fn remove(&self, id: u64) -> Result<(), String> {
        self.update(|data| {
            let index = data
                .items
                .iter()
                .position(|task| task.id == id)
                .ok_or("This task no longer exists.")?;
            data.items.remove(index);
            Ok(())
        })
    }

    pub fn dismiss(&self, id: u64, due: DateTime<Local>, now: DateTime<Local>) -> Result<(), String> {
        self.update(|data| {
            let task = find(&mut data.items, id)?;
            if task.due == Some(due) && task.is_due(now) {
                task.reminded = true;
            }
            Ok(())
        })
    }
}

fn new_task(title: &str, entry: Option<Entry>) -> Task {
    Task {
        id: 0,
        title: title.into(),
        source: entry.as_ref().map(|entry| entry.date),
        planned: None,
        deadline: None,
        completed: false,
        reminded: false,
        due: None,
        entry,
        needs_review: false,
        repeat: None,
        repeat_at: None,
        next_created: false,
    }
}

fn schedule(task: &mut Task, due: Option<DateTime<Local>>, repeat: Option<Repeat>) {
    task.due = due;
    task.repeat = repeat;
    task.repeat_at = if repeat.is_some() { due } else { None };
    task.reminded = false;
}

fn next_occurrence(task: &Task, now: DateTime<Local>) -> Option<DateTime<Local>> {
    let anchor = task.repeat_at?;
    let step = match task.repeat? {
        Repeat::Daily => 1,
        Repeat::Weekly => 7,
    };
    let passed = (now.date_naive() - anchor.date_naive()).num_days().max(0) as u64;
    let mut date = anchor
        .date_naive()
        .checked_add_days(Days::new((passed / step).max(1) * step))?;
    loop {
        // Spring-forward can skip a local time. Use the first valid minute that day.
        let local = date.and_time(anchor.time());
        let due = (0..180).find_map(|minute| {
            let candidate = local.checked_add_signed(TimeDelta::minutes(minute))?;
            Local.from_local_datetime(&candidate).earliest()
        });
        if let Some(due) = due.filter(|due| *due > now) {
            return Some(due);
        }
        date = date.checked_add_days(Days::new(step))?;
    }
}

fn find(items: &mut [Task], id: u64) -> Result<&mut Task, String> {
    items
        .iter_mut()
        .find(|task| task.id == id)
        .ok_or_else(|| "This task no longer exists.".into())
}

pub fn local_datetime(value: &str) -> Option<DateTime<Local>> {
    let naive = NaiveDateTime::parse_from_str(value, "%Y-%m-%dT%H:%M").ok()?;
    Local.from_local_datetime(&naive).single()
}

#[derive(Debug, PartialEq)]
pub struct CaptureTask<'a> {
    pub title: &'a str,
    pub due: Option<DateTime<Local>>,
    pub reminder_requested: bool,
}

fn capture_items<'a>(
    text: &'a str,
    when: DateTime<Local>,
    rules: &CaptureRules,
) -> Vec<CaptureTask<'a>> {
    let mut items = Vec::new();
    let mut rest = text.trim();

    loop {
        let lower = rest.to_ascii_lowercase();
        let split = [" and ", ". ", "; ", ", then ", " then "]
            .into_iter()
            .flat_map(|separator| {
                lower
                    .match_indices(separator)
                    .map(move |(i, _)| (i, i + separator.len()))
            })
            .filter(|&(_, end)| from_capture(&rest[end..], when, rules).is_some())
            .min_by_key(|&(start, _)| start);
        let clause = split.map_or(rest, |(start, _)| &rest[..start]);
        if let Some(task) = from_capture(clause, when, rules) {
            items.push(task);
        }
        let Some((_, end)) = split else { break };
        rest = &rest[end..];
    }
    items
}

fn parse_move(text: &str) -> Option<(&str, &str)> {
    let text = text.trim();
    let lower = text.to_ascii_lowercase();
    let prefix = ["move ", "reschedule "]
        .into_iter()
        .find(|prefix| lower.starts_with(prefix))?;
    let (target, _) = lower[prefix.len()..].rsplit_once(" to ")?;
    let has_reminder = target.ends_with(" reminder");
    if prefix == "move " && !has_reminder {
        return None;
    }
    let start = prefix.len()
        + usize::from(target.starts_with("my ")) * 3
        + usize::from(target.starts_with("the ")) * 4;
    let end = prefix.len() + target.len();
    let query = text
        .get(start..end - usize::from(has_reminder) * " reminder".len())?
        .trim();
    (!query.is_empty()).then_some((query, &text[end + 4..]))
}

fn match_task<'a>(tasks: &'a [Task], query: &str) -> Option<&'a Task> {
    let lower = query.to_lowercase();
    let mut exact = tasks
        .iter()
        .filter(|task| !task.completed && task.title.to_lowercase() == lower);
    if let Some(task) = exact.next() {
        return exact.next().is_none().then_some(task);
    }
    let mut partial = tasks
        .iter()
        .filter(|task| !task.completed && task.title.to_lowercase().contains(&lower));
    let task = partial.next()?;
    partial.next().is_none().then_some(task)
}

fn move_time(
    text: &str,
    when: DateTime<Local>,
    old_due: Option<DateTime<Local>>,
) -> Option<DateTime<Local>> {
    let lower = text
        .trim()
        .trim_end_matches(['.', '!', '?'])
        .to_ascii_lowercase();
    parse_schedule(&lower, when).or_else(|| {
        let date = schedule_day(&lower, when.date_naive())?;
        let old_due = old_due?;
        Local
            .from_local_datetime(&date.and_time(old_due.time()))
            .single()
    })
}

#[tauri::command]
pub fn preview_capture(text: String, mut rules: CaptureRules) -> Result<Vec<String>, String> {
    rules.normalize()?;
    if text.len() > 2000 {
        return Err("Try a shorter example.".into());
    }
    if parse_move(&text).is_some() {
        return Ok(vec!["Review a reschedule".into()]);
    }
    Ok(capture_items(&text, Local::now(), &rules)
        .into_iter()
        .map(|item| match item.due {
            Some(due) => format!(
                "Reminder · {} · {}",
                item.title,
                due.format("%b %-d, %-I:%M %p")
            ),
            None if item.reminder_requested => format!("Review · {} · needs a time", item.title),
            None => format!("Task · {}", item.title),
        })
        .collect())
}

fn strip_phrase<'a>(text: &'a str, phrase: &str) -> Option<&'a str> {
    let boundary = |c: char| c.is_whitespace() || ":,.-".contains(c);
    if phrase.is_empty() {
        return None;
    }
    let end = text
        .char_indices()
        .nth(phrase.chars().count())
        .map_or(text.len(), |(i, _)| i);
    let (head, rest) = text.split_at(end);
    (rest.starts_with(boundary) && head.to_lowercase() == phrase.to_lowercase())
        .then(|| rest.trim_start_matches(boundary))
}

fn from_capture<'a>(
    text: &'a str,
    when: DateTime<Local>,
    rules: &CaptureRules,
) -> Option<CaptureTask<'a>> {
    let text = text.trim();
    // Prefer the longest configured phrase when one is a prefix of another.
    let explicit = rules
        .tasks
        .iter()
        .map(|p| (p, false))
        .chain(rules.reminders.iter().map(|p| (p, true)))
        .filter_map(|(p, reminder)| strip_phrase(text, p).map(|body| (body, reminder)))
        .min_by_key(|(body, _)| body.len());
    let (start, reminder) = if let Some(found) = explicit {
        found
    } else {
        if rules.mode != CaptureMode::Auto || text.ends_with('?') {
            return None;
        }
        let body = [
            "i need to",
            "i have to",
            "don't forget to",
            "don’t forget to",
            "remember to",
        ]
        .iter()
        .find_map(|p| strip_phrase(text, p));
        let action = text.split_whitespace().next()?.to_ascii_lowercase();
        let direct = [
            "email", "call", "text", "send", "buy", "pick", "book", "pay", "check", "follow",
            "submit", "finish", "visit", "water", "return", "schedule", "order",
        ]
        .contains(&action.as_str())
            && text.split_whitespace().nth(1).is_some();
        let second = text
            .split_whitespace()
            .nth(1)
            .unwrap_or_default()
            .to_ascii_lowercase();
        if body.is_none()
            && matches!(
                second.as_str(),
                "is" | "was" | "has" | "are" | "were" | "seems"
            )
        {
            return None;
        }
        (body.or_else(|| direct.then_some(text))?, false)
    };
    let lower = start.to_ascii_lowercase();
    let capture = |title, due| CaptureTask {
        title,
        due,
        reminder_requested: reminder,
    };
    if reminder {
        let leading = [" to ", " that ", ", "].into_iter().find_map(|separator| {
            let (schedule, _) = lower.split_once(separator)?;
            let due = parse_schedule(schedule, when)?;
            let title = task_title(&start[schedule.len() + separator.len()..])?;
            Some(capture(title, Some(due)))
        });
        if leading.is_some() {
            return leading;
        }
    }
    let start = match lower.as_str() {
        s if s.starts_with("to ") => &start[3..],
        s if s.starts_with("about ") && reminder => &start[6..],
        _ => start,
    };
    let lower = start.to_ascii_lowercase();
    let schedule = [
        " in ",
        " today at ",
        " tomorrow at ",
        " on ",
        " at ",
        " monday at ",
        " tuesday at ",
        " wednesday at ",
        " thursday at ",
        " friday at ",
        " saturday at ",
        " sunday at ",
    ]
    .into_iter()
    .filter_map(|marker| lower.rfind(marker))
    .filter_map(|i| parse_schedule(lower[i..].trim(), when).map(|due| (i, due)))
    .min_by_key(|&(i, _)| i);
    match schedule {
        Some((i, due)) => task_title(&start[..i]).map(|title| capture(title, Some(due))),
        None => task_title(start).map(|title| capture(title, None)),
    }
}

fn task_title(text: &str) -> Option<&str> {
    let title = text.trim().trim_end_matches(['.', '!', '?', ',']).trim();
    (!title.is_empty()).then_some(title)
}

fn parse_schedule(text: &str, when: DateTime<Local>) -> Option<DateTime<Local>> {
    let text = text.trim().trim_end_matches(['.', '!', '?', ',']);
    if let Some(relative) = text.strip_prefix("in ") {
        let (number, unit) = relative.rsplit_once(' ')?;
        let amount = parse_amount(number)?;
        if !(1..=365).contains(&amount) {
            return None;
        }
        let duration = match unit {
            "second" | "seconds" => TimeDelta::seconds(amount),
            "minute" | "minutes" => TimeDelta::minutes(amount),
            "hour" | "hours" => TimeDelta::hours(amount),
            "day" | "days" => TimeDelta::days(amount),
            _ => return None,
        };
        return when.checked_add_signed(duration);
    }
    if let Some(clock) = text.strip_prefix("at ") {
        let (time, ambiguous) = parse_clock(clock)?;
        let today = when.date_naive();
        // With no day or AM/PM, choose the next occurrence of a 12-hour clock time.
        let today_at = |time| Local.from_local_datetime(&today.and_time(time)).single();
        let mut candidates = vec![today_at(time)?];
        let tomorrow = today.succ_opt()?;
        candidates.push(
            Local
                .from_local_datetime(&tomorrow.and_time(time))
                .single()?,
        );
        if ambiguous {
            let afternoon = time + TimeDelta::hours(12);
            candidates.push(today_at(afternoon)?);
            candidates.push(
                Local
                    .from_local_datetime(&tomorrow.and_time(afternoon))
                    .single()?,
            );
        }
        return candidates
            .into_iter()
            .filter(|due| *due + TimeDelta::minutes(1) > when)
            .min();
    }
    let (day, clock) = text.split_once(" at ")?;
    let date = schedule_day(day, when.date_naive())?;
    let (time, _) = parse_clock(clock)?;
    Local.from_local_datetime(&date.and_time(time)).single()
}

fn schedule_day(day: &str, today: NaiveDate) -> Option<NaiveDate> {
    let day = day.strip_prefix("on ").unwrap_or(day);
    match day {
        "today" => Some(today),
        "tomorrow" => today.succ_opt(),
        "monday" | "tuesday" | "wednesday" | "thursday" | "friday" | "saturday" | "sunday" => {
            let offset = Weekday::from_str(day).ok()?.days_since(today.weekday());
            today.checked_add_days(Days::new(if offset == 0 { 7 } else { offset.into() }))
        }
        _ => NaiveDate::parse_from_str(day, "%Y-%m-%d").ok(),
    }
}

fn parse_clock(clock: &str) -> Option<(NaiveTime, bool)> {
    let normalized = clock
        .trim()
        .trim_end_matches('.')
        .replace("a.m", "am")
        .replace("p.m", "pm")
        .replace('.', ":");
    let clock = normalized.trim();
    if let Some(period) = ["am", "pm"]
        .into_iter()
        .find(|period| clock.ends_with(period))
    {
        let hour = clock.strip_suffix(period)?.trim();
        let clock = if hour.contains(':') {
            format!("{hour} {period}")
        } else {
            format!("{hour}:00 {period}")
        };
        return Some((NaiveTime::parse_from_str(&clock, "%I:%M %p").ok()?, false));
    }
    let (hour, minute) = clock.split_once(':').unwrap_or((clock, "0"));
    let hour = hour.parse::<u32>().ok()?;
    let minute = minute.parse::<u32>().ok()?;
    let time = NaiveTime::from_hms_opt(hour, minute, 0)?;
    Some((time, (1..=12).contains(&hour)))
}

fn parse_amount(number: &str) -> Option<i64> {
    if let Ok(value) = number.parse() {
        return Some(value);
    }
    let words = [
        "zero",
        "one",
        "two",
        "three",
        "four",
        "five",
        "six",
        "seven",
        "eight",
        "nine",
        "ten",
        "eleven",
        "twelve",
        "thirteen",
        "fourteen",
        "fifteen",
        "sixteen",
        "seventeen",
        "eighteen",
        "nineteen",
    ];
    let unit = |word| {
        words
            .iter()
            .position(|&value| value == word)
            .map(|n| n as i64)
    };
    if matches!(number, "a" | "an") {
        return Some(1);
    }
    if let Some(value) = unit(number) {
        return Some(value);
    }
    let (tens, ones) = number.split_once([' ', '-']).unwrap_or((number, "zero"));
    let decade = [
        "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety",
    ]
    .iter()
    .position(|&word| word == tens)?;
    let ones = unit(ones)?;
    (ones < 10).then_some(20 + decade as i64 * 10 + ones)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn planning_and_batch_changes_are_independent_and_atomic() {
        let dir = std::env::temp_dir().join(format!(
            "vj-plan-{}",
            Local::now().timestamp_nanos_opt().unwrap()
        ));
        fs::create_dir_all(&dir).unwrap();
        let tasks = Tasks::new(&dir);
        let due = local_datetime("2026-12-13T09:00").unwrap();
        let now = due + TimeDelta::hours(1);
        let tomorrow = now.date_naive().succ_opt().unwrap();
        tasks
            .save_details(None, "Plan", None, None, Some(tomorrow), Some(true))
            .unwrap();
        tasks
            .save(None, "Repeat", Some(due), Some(Repeat::Daily))
            .unwrap();
        assert_eq!(
            tasks.list().unwrap()[0].planned,
            Some(Local::now().date_naive())
        );
        tasks.plan(1, false).unwrap();
        let item = || Move {
            id: 2,
            due: Some(due),
            deadline: None,
            reminded: false,
        };
        assert!(tasks
            .reschedule(vec![item(), item()], tomorrow, now)
            .is_err());
        let all = tasks.list().unwrap();
        assert_eq!(all[1].due, Some(due));
        assert_eq!(all[0].deadline, Some(tomorrow));
        assert!(all[0].planned.is_none() && all[0].due.is_none());
        tasks.reschedule(vec![item()], tomorrow, now).unwrap();
        let all = tasks.list().unwrap();
        assert_eq!(all[1].due.unwrap().time(), due.time());
        assert!(all[1].repeat == Some(Repeat::Daily));
        fs::remove_dir_all(dir).unwrap();
    }

    #[test]
    fn custom_phrases_are_strict_and_keep_scheduling() {
        let now = local_datetime("2026-12-13T10:00").unwrap();
        let mut rules = CaptureRules {
            mode: CaptureMode::Keyword,
            tasks: vec!["Log".into(), "À faire".into()],
            reminders: vec!["Log alarm".into()],
        };
        rules.normalize().unwrap();
        let items = capture_items(
            "À FAIRE, Buy milk and log alarm at 4 PM to call Jo.",
            now,
            &rules,
        );
        assert_eq!(items.len(), 2);
        assert_eq!(items[0].title, "Buy milk");
        assert!(items[1].reminder_requested);
        assert_eq!(items[1].title, "call Jo");
        assert_eq!(items[1].due, local_datetime("2026-12-13T16:00"));
        for text in [
            "Task: buy milk",
            "Buy milk",
            "Remind me to call",
            "Login now",
            "Log.",
        ] {
            assert!(capture_items(text, now, &rules).is_empty());
        }
        assert_eq!(
            preview_capture("Log alarm to pack".into(), rules.clone()).unwrap(),
            ["Review · pack · needs a time"]
        );
        rules.reminders.push("  log ".into());
        assert!(rules.normalize().is_err());
    }

    #[test]
    fn auto_is_opt_in_and_works_with_legacy_config() {
        let cfg: crate::config::Config = serde_json::from_str("{}").unwrap();
        let mut rules = cfg.capture_rules;
        let now = local_datetime("2026-12-13T10:00").unwrap();
        assert!(capture_items("I need to call Jo", now, &rules).is_empty());
        rules.mode = CaptureMode::Auto;
        let items = capture_items("I need to call Jo at 3 PM and buy milk.", now, &rules);
        assert_eq!(items.len(), 2);
        assert_eq!(items[0].title, "call Jo");
        assert_eq!(items[0].due, local_datetime("2026-12-13T15:00"));
        assert_eq!(items[1].title, "buy milk");
        for text in [
            "I bought milk today.",
            "Call Jo?",
            "Water is lovely.",
            "The task felt difficult.",
        ] {
            assert!(capture_items(text, now, &rules).is_empty(), "{text}");
        }
        let saved = serde_json::to_string(&rules).unwrap();
        assert_eq!(rules, serde_json::from_str(&saved).unwrap());
    }

    #[test]
    fn explicit_intent_and_reminder_times() {
        let now = local_datetime("2026-12-13T18:43").unwrap();
        let parse = |text| {
            from_capture(text, now, &CaptureRules::default()).map(|task| (task.title, task.due))
        };
        assert!(parse("Some way to have these notes create a task.").is_none());
        assert!(parse("Taskmaster is on tonight.").is_none());
        assert_eq!(
            parse("Task, pick up groceries."),
            Some(("pick up groceries", None))
        );
        assert_eq!(
            parse("Remind me to call Mia in twenty-five minutes."),
            Some(("call Mia", Some(now + TimeDelta::minutes(25))))
        );
        assert_eq!(
            parse("Remind me tomorrow at 9 a.m. to call Mia."),
            Some(("call Mia", local_datetime("2026-12-14T09:00")))
        );
        assert_eq!(
            parse("Remind me to call Mia next week."),
            Some(("call Mia next week", None))
        );
        assert_eq!(
            parse("Task: Refill the water filter on 2026-12-15 at 18:30."),
            Some((
                "Refill the water filter",
                local_datetime("2026-12-15T18:30")
            ))
        );
        assert_eq!(
            parse("I need a reminder to call Mia in an hour."),
            Some(("call Mia", Some(now + TimeDelta::hours(1))))
        );
    }

    #[test]
    fn handles_whisper_clock_format_and_leading_times() {
        let now = local_datetime("2026-12-13T20:04").unwrap();
        let parse = |text| from_capture(text, now, &CaptureRules::default()).unwrap();
        let task = parse("Remind me at 8.05 that this is a test.");
        assert_eq!(task.title, "this is a test");
        assert_eq!(task.due, local_datetime("2026-12-13T20:05"));
        assert_eq!(
            parse("Remind me at 8:05 p.m. to check the oven.").due,
            task.due
        );
        assert_eq!(
            parse("Remind me to check the oven at 8:03.").due,
            local_datetime("2026-12-14T08:03")
        );
        assert_eq!(
            parse("Remind me to check the oven in ten seconds.").due,
            Some(now + TimeDelta::seconds(10))
        );
        assert!(parse("Remind me someday to check the oven.").reminder_requested);
    }

    #[test]
    fn persists_reminders_and_completion_across_reopen() {
        let dir = std::env::temp_dir().join(format!(
            "voice-journal-tasks-{}-{}",
            std::process::id(),
            Local::now().timestamp_nanos_opt().unwrap()
        ));
        fs::create_dir_all(&dir).unwrap();
        let now = Local::now();
        let due = now - TimeDelta::minutes(5);
        let tasks = Tasks::new(&dir);
        tasks.save(None, "Call Mia", Some(due), None).unwrap();
        let tasks = Tasks::new(&dir);
        assert!(tasks.list().unwrap()[0].is_due(now));
        tasks.dismiss(1, due, now).unwrap();
        tasks
            .save(Some(1), "Call Mia back", Some(due), None)
            .unwrap();
        assert!(!tasks.list().unwrap()[0].is_due(now));
        tasks
            .save(
                Some(1),
                "Call Mia back",
                Some(due + TimeDelta::minutes(1)),
                None,
            )
            .unwrap();
        assert!(tasks.list().unwrap()[0].is_due(now));
        tasks.complete(1, true, now).unwrap();
        assert!(!Tasks::new(&dir).list().unwrap()[0].is_due(now));
        tasks.remove(1).unwrap();
        assert!(tasks.list().unwrap().is_empty());
        fs::remove_dir_all(dir).unwrap();
    }

    #[test]
    fn dismissal_only_applies_to_the_matching_alert() {
        let dir = std::env::temp_dir().join(format!(
            "vj-dismiss-{}", Local::now().timestamp_nanos_opt().unwrap()
        ));
        fs::create_dir_all(&dir).unwrap();
        let tasks = Tasks::new(&dir);
        let now = local_datetime("2026-12-14T10:10").unwrap();
        let due = now - TimeDelta::hours(1);
        let deadline = due.date_naive().pred_opt().unwrap();
        tasks.save_details(None, "First", Some(due), Some(Repeat::Daily), Some(deadline), Some(true)).unwrap();
        tasks.save(None, "Second", Some(due), None).unwrap();

        tasks.dismiss(1, due - TimeDelta::minutes(1), now).unwrap();
        assert!(tasks.list().unwrap().iter().all(|task| task.is_due(now)));
        tasks.dismiss(1, due, now).unwrap();
        let before = tasks.list().unwrap();
        assert!(!before[0].is_due(now));
        assert!(before[1].is_due(now));
        assert_eq!(before[0].deadline, Some(deadline));
        assert!(!before[0].completed);
        assert!(tasks.snooze(1, now).is_err());

        tasks.reschedule(vec![Move { id: 1, due: Some(due), deadline: Some(deadline), reminded: true }],
            now.date_naive(), now).unwrap();
        let after = tasks.list().unwrap();
        assert_eq!(after[0].deadline, Some(now.date_naive()));
        assert_eq!(after[0].due, Some(due));
        assert_eq!(after[0].planned, before[0].planned);
        assert!(after[0].repeat == Some(Repeat::Daily) && after[0].reminded);
        assert!(after[1].is_due(now));
        fs::remove_dir_all(dir).unwrap();
    }

    #[test]
    fn reviews_multi_item_captures_and_confirms_reschedules() {
        let dir = std::env::temp_dir().join(format!(
            "voice-journal-review-{}",
            Local::now().timestamp_nanos_opt().unwrap()
        ));
        fs::create_dir_all(&dir).unwrap();
        let tasks = Tasks::new(&dir);
        let now = local_datetime("2026-12-13T18:43").unwrap();
        let capture = |text: &str| {
            tasks
                .capture(
                    Entry {
                        date: now.date_naive(),
                        heading: "6:43 PM · dictation · 8s".into(),
                        transcript: text.into(),
                    },
                    now,
                    &CaptureRules {
                        mode: CaptureMode::Auto,
                        ..Default::default()
                    },
                )
                .unwrap()
        };

        let result = capture("Email Sam and remind me to call the bank at 4.");
        assert_eq!(result.added, 2);
        assert_eq!(result.review, 0);
        let result = capture("Remind me to ask about headphones next week.");
        assert_eq!(result.review, 1);
        let workspace = tasks.workspace().unwrap();
        assert_eq!(workspace.tasks[0].title, "Email Sam");
        let bank = &workspace.tasks[1];
        assert_eq!(
            bank.entry.as_ref().unwrap().transcript,
            "Email Sam and remind me to call the bank at 4."
        );
        assert!(workspace.tasks[2].needs_review);
        assert_eq!(capture("Move the sofa to the other room.").review, 0);

        assert_eq!(capture("Move my bank reminder to Friday.").review, 1);
        let workspace = tasks.workspace().unwrap();
        assert_eq!(workspace.tasks[1].due, bank.due);
        let change = &workspace.changes[0];
        assert_eq!(change.target, Some(bank.id));
        assert_eq!(change.due, local_datetime("2026-12-18T04:00"));
        tasks
            .resolve_change(change.id, change.target, change.due)
            .unwrap();
        assert_eq!(tasks.workspace().unwrap().tasks[1].due, change.due);
        assert!(tasks.workspace().unwrap().changes.is_empty());
        fs::remove_dir_all(dir).unwrap();
    }

    #[test]
    fn snoozed_recurring_reminders_keep_their_time_and_generate_once() {
        let dir = std::env::temp_dir().join(format!(
            "voice-journal-repeat-{}",
            Local::now().timestamp_nanos_opt().unwrap()
        ));
        fs::create_dir_all(&dir).unwrap();
        let tasks = Tasks::new(&dir);
        let anchor = local_datetime("2026-12-13T08:00").unwrap();
        let now = local_datetime("2026-12-13T08:14").unwrap();
        tasks
            .save(None, "Water plants", Some(anchor), Some(Repeat::Daily))
            .unwrap();
        tasks.snooze(1, now).unwrap();
        assert_eq!(
            tasks.list().unwrap()[0].due,
            Some(now + TimeDelta::minutes(10))
        );
        tasks.complete(1, true, now).unwrap();
        tasks.complete(1, false, now).unwrap();
        tasks.complete(1, true, now).unwrap();
        let list = tasks.list().unwrap();
        assert_eq!(list.len(), 2);
        assert!(list[0].completed);
        assert_eq!(list[1].due, local_datetime("2026-12-14T08:00"));
        assert!(!list[1].completed);
        fs::remove_dir_all(dir).unwrap();
    }
}
