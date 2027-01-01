//! Local Whisper via whisper.cpp: model download, loading, transcription.

use std::io::{Read, Write};
use std::path::{Path, PathBuf};
use whisper_rs::{FullParams, SamplingStrategy, WhisperContext, WhisperContextParameters};

const MODEL_URL: &str = "https://huggingface.co/ggerganov/whisper.cpp/resolve/main";

pub fn model_path(dir: &Path, model: &str) -> PathBuf {
    dir.join(format!("ggml-{model}.bin"))
}

/// Downloads the model if it isn't there yet. `progress` gets 0.0..=1.0.
pub fn ensure_model(dir: &Path, model: &str, mut progress: impl FnMut(f32)) -> anyhow::Result<PathBuf> {
    let path = model_path(dir, model);
    if path.exists() {
        return Ok(path);
    }
    std::fs::create_dir_all(dir)?;
    let url = format!("{MODEL_URL}/ggml-{model}.bin");
    crate::log(&format!("Downloading {url}"));
    let resp = ureq::get(&url).call()?;
    let total: u64 = resp
        .headers()
        .get("content-length")
        .and_then(|v| v.to_str().ok())
        .and_then(|v| v.parse().ok())
        .unwrap_or(0);
    let tmp = path.with_extension("bin.part");
    let mut out = std::fs::File::create(&tmp)?;
    let mut reader = resp.into_body().into_reader();
    let mut buf = vec![0u8; 1 << 20];
    let mut done: u64 = 0;
    let mut last = 0.0f32;
    loop {
        let n = reader.read(&mut buf)?;
        if n == 0 {
            break;
        }
        out.write_all(&buf[..n])?;
        done += n as u64;
        if total > 0 {
            let p = done as f32 / total as f32;
            if p - last >= 0.01 {
                last = p;
                progress(p);
            }
        }
    }
    out.flush()?;
    drop(out);
    if total > 0 && done != total {
        anyhow::bail!("download incomplete ({done} of {total} bytes)");
    }
    std::fs::rename(&tmp, &path)?;
    Ok(path)
}

pub struct Transcriber {
    ctx: WhisperContext,
    language: Option<String>,
}

impl Transcriber {
    pub fn load(path: &Path, use_gpu: bool, language: &str) -> anyhow::Result<Self> {
        let mut params = WhisperContextParameters::default();
        params.use_gpu(use_gpu);
        params.flash_attn(use_gpu);
        let ctx = WhisperContext::new_with_params(path, params)
            .map_err(|e| anyhow::anyhow!("could not load model: {e}"))?;
        let language = Some(language.trim().to_string()).filter(|l| !l.is_empty());
        Ok(Self { ctx, language })
    }

    pub fn transcribe(&self, audio: &[f32]) -> anyhow::Result<String> {
        let mut state = self.ctx.create_state()?;
        let mut p = FullParams::new(SamplingStrategy::BeamSearch { beam_size: 5, patience: -1.0 });
        p.set_language(Some(self.language.as_deref().unwrap_or("auto")));
        p.set_n_threads(std::thread::available_parallelism().map(|n| n.get().min(8)).unwrap_or(4) as i32);
        // Long dictation: don't let one misheard part derail the rest.
        p.set_no_context(true);
        p.set_suppress_blank(true);
        p.set_suppress_nst(true);
        p.set_print_special(false);
        p.set_print_progress(false);
        p.set_print_realtime(false);
        p.set_print_timestamps(false);
        state.full(p, audio)?;
        let text = state
            .as_iter()
            .map(|s| s.to_str_lossy().map(|t| t.trim().to_string()).unwrap_or_default())
            .collect::<Vec<_>>()
            .join(" ");
        Ok(clean(&text))
    }
}

/// Removes Whisper's non-speech markers such as "[BLANK_AUDIO]" or "(music)".
pub fn clean(text: &str) -> String {
    let mut out = String::with_capacity(text.len());
    // Keep text until a matching closer confirms a marker.
    let mut squares = Vec::new();
    let mut parens = Vec::new();
    for c in text.chars() {
        let (opens, other) = match c {
            '[' | ']' => (&mut squares, &mut parens),
            '(' | ')' => (&mut parens, &mut squares),
            _ => {
                out.push(c);
                continue;
            }
        };
        if matches!(c, '[' | '(') {
            opens.push(out.len());
        } else if let Some(start) = opens.pop() {
            out.truncate(start);
            // Discard unmatched openers inside the removed marker.
            while other.last().is_some_and(|&pos| pos > start) {
                other.pop();
            }
            continue;
        }
        out.push(c);
    }
    out.split_whitespace().collect::<Vec<_>>().join(" ")
}

#[cfg(test)]
mod tests {
    #[test]
    fn clean_markers() {
        assert_eq!(super::clean(" [BLANK_AUDIO] Hello  there (music) "), "Hello there");
    }

    #[test]
    fn clean_keeps_unclosed_and_mismatched_brackets() {
        let text = "Call Mia (about the boat and then buy milk";
        assert_eq!(super::clean(text), text);
        assert_eq!(super::clean("  café ]  [one)\nmore "), "café ] [one) more");
        assert_eq!(super::clean("(two] words"), "(two] words");
    }

    #[test]
    fn clean_removes_complete_markers_after_unclosed_openers() {
        assert_eq!(
            super::clean("Pack the tent [ and [BLANK_AUDIO] the stove"),
            "Pack the tent [ and the stove"
        );
        assert_eq!(
            super::clean("Go (now (music) [a [b] (c)] home"),
            "Go (now home"
        );
        assert_eq!(super::clean("A [noise (] keep ) this"), "A keep ) this");
    }
}
