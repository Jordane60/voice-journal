use crate::{journal::Journal, tasks::Task};
use chrono::{DateTime, Local, NaiveDate};
use serde::{Deserialize, Serialize};

const LIMIT: usize = 24;

#[derive(Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
enum Scope {
    All,
    Journal,
    Tasks,
}

#[derive(Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
enum TaskStatus {
    Any,
    Open,
    Completed,
}

#[derive(Deserialize)]
pub struct Query {
    query: String,
    scope: Scope,
    since: Option<NaiveDate>,
    status: TaskStatus,
}

impl Query {
    pub fn includes_tasks(&self) -> bool {
        self.scope != Scope::Journal
    }
}

#[derive(Serialize)]
#[serde(tag = "kind", rename_all = "snake_case")]
pub enum Hit {
    Journal {
        date: NaiveDate,
        index: usize,
        heading: String,
        excerpt: String,
    },
    Task {
        id: u64,
        title: String,
        due: Option<DateTime<Local>>,
        date: Option<NaiveDate>,
        completed: bool,
        excerpt: Option<String>,
    },
}

#[derive(Serialize, Default)]
pub struct Results {
    hits: Vec<Hit>,
    limited: bool,
}

fn matches(text: &str, terms: &[&str]) -> bool {
    let text = text.to_lowercase();
    terms.iter().all(|term| text.contains(term))
}

fn excerpt(text: &str, term: &str) -> String {
    let words: Vec<_> = text.split_whitespace().collect();
    let index = words
        .iter()
        .position(|word| word.to_lowercase().contains(term))
        .unwrap_or(0);
    let start = index.saturating_sub(4);
    let excerpt = words[start..].join(" ");
    let mut chars = excerpt.chars();
    let visible: String = chars.by_ref().take(140).collect();
    format!(
        "{}{visible}{}",
        if start > 0 { "…" } else { "" },
        if chars.next().is_some() { "…" } else { "" }
    )
}

// Return the same zero-based entry positions as the journal's Markdown reader.
pub(crate) fn entries(text: &str) -> impl Iterator<Item = (&str, &str)> {
    let offsets = text
        .match_indices("## ")
        .map(|(at, _)| at)
        .filter(|&at| at == 0 || text.as_bytes()[at - 1] == b'\n');
    let mut offsets = offsets.peekable();
    std::iter::from_fn(move || {
        let at = offsets.next()?;
        let block = &text[at + 3..offsets.peek().copied().unwrap_or(text.len())];
        let (heading, body) = block.split_once('\n').unwrap_or((block, ""));
        Some((heading.trim(), body.trim()))
    })
}

pub fn run(journal: &Journal, tasks: Vec<Task>, query: Query) -> Results {
    let query_text = query.query.to_lowercase();
    let terms: Vec<_> = query_text.split_whitespace().collect();
    if terms.is_empty() {
        return Results::default();
    }
    let mut results = Results::default();
    if query.scope != Scope::Journal {
        let mut tasks = tasks
            .into_iter()
            .filter_map(|task| {
                if (query.status == TaskStatus::Open && task.completed)
                    || (query.status == TaskStatus::Completed && !task.completed)
                {
                    return None;
                }
                let date = task.due.map(|due| due.date_naive()).or(task.source);
                if query
                    .since
                    .is_some_and(|since| date.is_none_or(|date| date < since))
                {
                    return None;
                }
                let transcript = task
                    .entry
                    .as_ref()
                    .map(|entry| entry.transcript.as_str())
                    .unwrap_or_default();
                let direct = matches(&task.title, &terms);
                if !direct && !matches(transcript, &terms) {
                    return None;
                }
                let snippet = (!direct).then(|| excerpt(transcript, terms[0]));
                let id = task.id;
                Some((
                    (direct, date, id),
                    Hit::Task {
                        id,
                        title: task.title,
                        due: task.due,
                        date,
                        completed: task.completed,
                        excerpt: snippet,
                    },
                ))
            })
            .collect::<Vec<_>>();
        tasks.sort_unstable_by(|a, b| b.0.cmp(&a.0));
        results.limited = tasks.len() > LIMIT;
        results
            .hits
            .extend(tasks.into_iter().take(LIMIT).map(|(_, hit)| hit));
    }
    if query.scope != Scope::Tasks {
        let mut hits = 0;
        for date in journal
            .days()
            .into_iter()
            .take_while(|date| query.since.is_none_or(|since| *date >= since))
        {
            let Ok(day) = journal.read_day(&date.to_string()) else {
                continue;
            };
            let entries: Vec<_> = entries(&day.text).enumerate().collect();
            for (index, (heading, body)) in entries.into_iter().rev() {
                let heading = crate::recovery::display_heading(heading.trim_end_matches(crate::pins::PIN));
                if !matches(&format!("{heading}\n{body}"), &terms) {
                    continue;
                }
                if hits == LIMIT {
                    results.limited = true;
                    return results;
                }
                hits += 1;
                results.hits.push(Hit::Journal {
                    date,
                    index,
                    heading: heading.to_owned(),
                    excerpt: excerpt(body, terms[0]),
                });
            }
        }
    }
    results
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn search_positions_include_blank_and_repeated_headings() {
        let raw = "# Day\r\n\r\n## 8 AM\r\n\r\n## 8 AM\r\n\r\nsecond entry with a ## literal\r\n";
        let result: Vec<_> = entries(raw).collect();
        assert_eq!(
            result,
            vec![("8 AM", ""), ("8 AM", "second entry with a ## literal")]
        );
        assert_eq!(
            excerpt("one two three four five six target eight", "target"),
            "…three four five six target eight"
        );
    }

    #[test]
    fn searches_entries_and_tasks_with_scope_date_and_status() {
        let dir = std::env::temp_dir().join(format!(
            "voice-journal-search-{}",
            Local::now().timestamp_nanos_opt().unwrap()
        ));
        let journal = Journal::new(dir.clone());
        let tasks = crate::tasks::Tasks::new(&dir);
        let now = Local::now();
        let yesterday = now.date_naive().pred_opt().unwrap();
        std::fs::write(
            journal.day_file(yesterday),
            "# Yesterday\n\n## 9 AM\n\nBlue Binder\n",
        )
        .unwrap();
        journal
            .append(&now, "Picked up the blue binder.", Some("dictation"), 3.0)
            .unwrap();
        tasks
            .save(None, "File the Blue Binder", Some(now), None)
            .unwrap();
        tasks
            .save(None, "Find the Blue Binder", Some(now), None)
            .unwrap();
        tasks.complete(2, true, now).unwrap();
        let query = || Query {
            query: "BLUE binder".into(),
            scope: Scope::All,
            since: Some(now.date_naive()),
            status: TaskStatus::Open,
        };
        let result = run(&journal, tasks.list().unwrap(), query());
        assert!(matches!(
            result.hits.as_slice(),
            [Hit::Task { id: 1, .. }, Hit::Journal { index: 0, .. }]
        ));
        let mut only_tasks = query();
        only_tasks.scope = Scope::Tasks;
        only_tasks.status = TaskStatus::Completed;
        assert!(matches!(
            run(&journal, tasks.list().unwrap(), only_tasks)
                .hits
                .as_slice(),
            [Hit::Task { id: 2, .. }]
        ));
        std::fs::remove_dir_all(dir).unwrap();
    }
}
