//! Microphone capture on a dedicated thread (audio streams aren't Send on every
//! platform). Audio is mixed to mono and resampled to 16 kHz for Whisper.

use cpal::traits::{DeviceTrait, HostTrait, StreamTrait};
use serde::Serialize;
use std::sync::atomic::{AtomicU32, Ordering};
use std::sync::mpsc::{channel, Receiver, Sender};
use std::sync::{Arc, Mutex};

pub const WHISPER_RATE: u32 = 16_000;

#[derive(Serialize)]
pub struct Microphone {
    pub value: String,
    pub label: String,
}

pub fn microphones() -> Result<Vec<Microphone>, String> {
    let host = cpal::default_host();
    let mut devices = vec![Microphone {
        value: String::new(),
        label: host.default_input_device().and_then(|device| device.description().ok())
            .map(|desc| format!("System default · {}", desc.name()))
            .unwrap_or_else(|| "System default".into()),
    }];
    for device in host.input_devices().map_err(|e| e.to_string())? {
        if let Ok(desc) = device.description() {
            devices.push(Microphone {
                value: device.id().map(|id| id.to_string()).unwrap_or_else(|_| desc.name().to_owned()),
                label: desc.name().to_owned(),
            });
        }
    }
    Ok(devices)
}

enum Cmd {
    Start(Option<String>, Sender<Result<(), String>>),
    Stop(Sender<Vec<f32>>),
}

#[derive(Clone)]
pub struct Recorder {
    tx: Sender<Cmd>,
    /// Recent RMS level (f32 bits), for the overlay's meter.
    level: Arc<AtomicU32>,
}

impl Recorder {
    pub fn spawn() -> Self {
        let (tx, rx) = channel();
        let level = Arc::new(AtomicU32::new(0));
        let lvl = level.clone();
        std::thread::Builder::new()
            .name("audio".into())
            .spawn(move || audio_thread(rx, lvl))
            .expect("audio thread");
        Self { tx, level }
    }

    pub fn level(&self) -> f32 {
        f32::from_bits(self.level.load(Ordering::Relaxed))
    }

    pub fn start(&self, device: Option<String>) -> Result<(), String> {
        let (tx, rx) = channel();
        self.tx.send(Cmd::Start(device, tx)).map_err(|e| e.to_string())?;
        rx.recv().map_err(|e| e.to_string())?
    }

    /// Stops recording and returns 16 kHz mono samples.
    pub fn stop(&self) -> Vec<f32> {
        let (tx, rx) = channel();
        if self.tx.send(Cmd::Stop(tx)).is_err() {
            return Vec::new();
        }
        rx.recv().unwrap_or_default()
    }
}

struct Active {
    _stream: cpal::Stream,
    buf: Arc<Mutex<Vec<f32>>>,
    rate: u32,
}

fn audio_thread(rx: Receiver<Cmd>, level: Arc<AtomicU32>) {
    let mut active: Option<Active> = None;
    while let Ok(cmd) = rx.recv() {
        match cmd {
            Cmd::Start(device, reply) => {
                active = None;
                level.store(0, Ordering::Relaxed);
                match open(device.as_deref(), level.clone()) {
                    Ok(a) => {
                        active = Some(a);
                        let _ = reply.send(Ok(()));
                    }
                    Err(e) => {
                        let _ = reply.send(Err(e));
                    }
                }
            }
            Cmd::Stop(reply) => {
                let out = match active.take() {
                    Some(a) => {
                        drop(a._stream);
                        let raw = std::mem::take(&mut *a.buf.lock().unwrap());
                        resample(&raw, a.rate, WHISPER_RATE)
                    }
                    None => Vec::new(),
                };
                level.store(0, Ordering::Relaxed);
                let _ = reply.send(out);
            }
        }
    }
}

fn open(device_name: Option<&str>, level: Arc<AtomicU32>) -> Result<Active, String> {
    let host = cpal::default_host();
    let device = match device_name.filter(|n| !n.trim().is_empty()) {
        Some(name) => {
            if let Ok(id) = name.parse::<cpal::DeviceId>() {
                host.device_by_id(&id).ok_or("The selected microphone is disconnected.")?
            } else {
                // Older config files used partial device names.
                let devices: Vec<_> = host.input_devices().map_err(|e| e.to_string())?.collect();
                let name = name.to_lowercase();
                let name_matches = |d: &cpal::Device, exact| d.description().is_ok_and(|desc| {
                    let label = desc.name().to_lowercase();
                    if exact { label == name } else { label.contains(&name) }
                });
                devices.iter().find(|d| name_matches(d, true))
                    .or_else(|| devices.iter().find(|d| name_matches(d, false)))
                    .cloned().ok_or("The configured microphone was not found.")?
            }
        }
        None => host
            .default_input_device()
            .ok_or("No microphone found. Check Windows sound settings.")?,
    };
    let supported = device.default_input_config().map_err(|e| e.to_string())?;
    let rate = supported.sample_rate();
    let channels = supported.channels() as usize;
    let format = supported.sample_format();
    let config: cpal::StreamConfig = supported.into();
    let buf = Arc::new(Mutex::new(Vec::<f32>::with_capacity(rate as usize * 60)));

    macro_rules! build {
        ($t:ty) => {{
            let buf = buf.clone();
            let level = level.clone();
            device.build_input_stream(
                config.clone(),
                move |data: &[$t], _: &cpal::InputCallbackInfo| {
                    push_mono(data.iter().map(|s| cpal::Sample::to_sample::<f32>(*s)), channels, &buf, &level)
                },
                |e| crate::log(&format!("Audio stream error: {e}")),
                None,
            )
        }};
    }
    let stream = match format {
        cpal::SampleFormat::F32 => build!(f32),
        cpal::SampleFormat::I16 => build!(i16),
        cpal::SampleFormat::I32 => build!(i32),
        cpal::SampleFormat::U16 => build!(u16),
        other => return Err(format!("Unsupported microphone format {other:?}")),
    }
    .map_err(|e| e.to_string())?;
    stream.play().map_err(|e| e.to_string())?;
    Ok(Active { _stream: stream, buf, rate })
}

fn push_mono(
    samples: impl Iterator<Item = f32>,
    channels: usize,
    buf: &Mutex<Vec<f32>>,
    level: &AtomicU32,
) {
    let mut b = buf.lock().unwrap();
    let start = b.len();
    let mut acc = 0.0f32;
    let mut n = 0usize;
    for s in samples {
        acc += s;
        n += 1;
        if n == channels {
            b.push(acc / channels as f32);
            acc = 0.0;
            n = 0;
        }
    }
    let chunk = &b[start..];
    if !chunk.is_empty() {
        let rms = (chunk.iter().map(|x| x * x).sum::<f32>() / chunk.len() as f32).sqrt();
        level.store(rms.to_bits(), Ordering::Relaxed);
    }
}

/// Anti-aliased resampling: box-filter over the source span of each output
/// sample (good for speech when downsampling 44.1/48 kHz to 16 kHz), linear
/// interpolation when upsampling.
pub fn resample(input: &[f32], from: u32, to: u32) -> Vec<f32> {
    if from == to || input.is_empty() {
        return input.to_vec();
    }
    let ratio = from as f64 / to as f64;
    let out_len = (input.len() as f64 / ratio).floor() as usize;
    let mut out = Vec::with_capacity(out_len);
    for i in 0..out_len {
        if ratio > 1.0 {
            let a = (i as f64 * ratio) as usize;
            let b = (((i + 1) as f64 * ratio) as usize).min(input.len()).max(a + 1);
            let span = &input[a..b];
            out.push(span.iter().sum::<f32>() / span.len() as f32);
        } else {
            let pos = i as f64 * ratio;
            let a = pos.floor() as usize;
            let frac = (pos - a as f64) as f32;
            let x0 = input[a];
            let x1 = *input.get(a + 1).unwrap_or(&x0);
            out.push(x0 + (x1 - x0) * frac);
        }
    }
    out
}

/// Boosts quiet recordings (e.g. a webcam mic across the desk) before Whisper.
pub fn normalize(audio: &mut [f32]) {
    let peak = audio.iter().fold(0.0f32, |m, x| m.max(x.abs()));
    if peak > 0.0 && peak < 0.5 {
        let gain = (0.9 / peak).min(20.0);
        for x in audio.iter_mut() {
            *x *= gain;
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn resample_lengths() {
        let one_sec_48k = vec![0.5f32; 48_000];
        let out = resample(&one_sec_48k, 48_000, 16_000);
        assert_eq!(out.len(), 16_000);
        assert!((out[100] - 0.5).abs() < 1e-6);
        let out = resample(&vec![0.1f32; 44_100], 44_100, 16_000);
        assert_eq!(out.len(), 16_000);
    }

    #[test]
    fn normalize_boosts_quiet() {
        let mut a = vec![0.0, 0.03, -0.1];
        normalize(&mut a);
        assert!((a[2] + 0.9).abs() < 1e-4);
    }
}
