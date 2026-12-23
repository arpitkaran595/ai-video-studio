"""
Procedural Studio SFX Synthesis & Asset Library Generator
AI Video Studio — Phase 5.1

Synthesizes pristine 48 kHz 16-bit stereo PCM sound effects for the studio's
A2 sound design track. Every effect is generated mathematically using pure DSP
principles, ensuring 100% royalty-free, unencumbered CC0 public domain provenance,
zero sample-rate conversion artifacts, and zero digital clipping.
"""

import json
import math
import struct
import wave
from pathlib import Path
from typing import Dict, Any, Tuple
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SFX_DIR = PROJECT_ROOT / "assets" / "audio" / "sfx"
SAMPLE_RATE = 48000


def save_stereo_wav(filepath: Path, samples_left: np.ndarray, samples_right: np.ndarray, sample_rate: int = 48000) -> None:
    """Save normalized float32 (-1.0 to +1.0) numpy arrays as 16-bit stereo PCM WAV."""
    filepath.parent.mkdir(parents=True, exist_ok=True)
    
    # Peak normalization with -1.0 dBTP headroom (max amplitude 0.891) to guarantee zero clipping
    peak = max(np.max(np.abs(samples_left)), np.max(np.abs(samples_right)))
    if peak > 0:
        target_peak = 0.891
        samples_left = (samples_left / peak) * target_peak
        samples_right = (samples_right / peak) * target_peak

    # Convert to 16-bit signed PCM
    pcm_left = (np.clip(samples_left, -1.0, 1.0) * 32767.0).astype(np.int16)
    pcm_right = (np.clip(samples_right, -1.0, 1.0) * 32767.0).astype(np.int16)

    # Interleave
    interleaved = np.empty((len(pcm_left) * 2,), dtype=np.int16)
    interleaved[0::2] = pcm_left
    interleaved[1::2] = pcm_right

    with wave.open(str(filepath), "wb") as wav_file:
        wav_file.setnchannels(2)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(interleaved.tobytes())


def synthesize_whoosh(duration_s: float = 0.22, sweep_up: bool = True, low_hz: float = 250.0, high_hz: float = 2200.0) -> Tuple[np.ndarray, np.ndarray]:
    """Smooth aerodynamic air displacement whoosh using shaped noise and resonant sweeping."""
    n_samples = int(duration_s * SAMPLE_RATE)
    t = np.linspace(0.0, 1.0, n_samples, endpoint=False)

    # Bell envelope: smooth bell curve reaching peak at 60%
    env = np.sin(np.pi * (t ** 0.8)) ** 2

    # White noise baseline
    rng = np.random.default_rng(seed=101)
    noise = rng.normal(0.0, 1.0, n_samples)

    # Resonant frequency sweep
    freq = low_hz + (high_hz - low_hz) * (np.sin(np.pi * t) ** 1.5)
    phase = 2.0 * np.pi * np.cumsum(freq) / SAMPLE_RATE

    carrier = np.sin(phase) + 0.4 * np.sin(phase * 1.5)
    signal = (0.65 * noise + 0.35 * carrier) * env

    # Low-pass filter approximation via moving average
    kernel_size = 25
    kernel = np.ones(kernel_size) / kernel_size
    smoothed = np.convolve(signal, kernel, mode="same")

    # Slight stereo width (left leads by 2ms for sweeping spatial sensation)
    shift = int(0.002 * SAMPLE_RATE)
    left = np.pad(smoothed, (0, shift))[:n_samples]
    right = np.pad(smoothed, (shift, 0))[shift:shift + n_samples]

    return left, right


def synthesize_pop(duration_s: float = 0.045, start_hz: float = 580.0, end_hz: float = 140.0) -> Tuple[np.ndarray, np.ndarray]:
    """Crisp, organic bubble pop for keyword pop-ins and badge reveals."""
    n_samples = int(duration_s * SAMPLE_RATE)
    t = np.linspace(0.0, duration_s, n_samples, endpoint=False)

    # Exponential decay pitch trajectory
    freq = end_hz + (start_hz - end_hz) * np.exp(-t * 85.0)
    phase = 2.0 * np.pi * np.cumsum(freq) / SAMPLE_RATE

    # Amplitude envelope: 2ms linear attack, fast exponential decay
    attack_samples = int(0.002 * SAMPLE_RATE)
    env = np.ones(n_samples)
    env[:attack_samples] = np.linspace(0.0, 1.0, attack_samples)
    env[attack_samples:] = np.exp(-(t[attack_samples:] - t[attack_samples]) * 95.0)

    # Core resonant tone + subtle overtone
    signal = (np.sin(phase) + 0.25 * np.sin(2.0 * phase) + 0.1 * np.sin(3.0 * phase)) * env

    return signal, signal


def synthesize_click(duration_s: float = 0.015, center_hz: float = 3400.0) -> Tuple[np.ndarray, np.ndarray]:
    """Micro tactile click / UI switch impulse."""
    n_samples = int(duration_s * SAMPLE_RATE)
    t = np.linspace(0.0, duration_s, n_samples, endpoint=False)

    # Sharp damped sine impulse
    omega = 2.0 * np.pi * center_hz
    signal = np.sin(omega * t) * np.exp(-t * 380.0)

    # Add 5% noise transient in the first 3ms
    rng = np.random.default_rng(seed=202)
    noise_samples = int(0.003 * SAMPLE_RATE)
    signal[:noise_samples] += 0.2 * rng.uniform(-1.0, 1.0, noise_samples)

    return signal, signal


def synthesize_sub_impact(duration_s: float = 0.45, start_hz: float = 75.0, end_hz: float = 38.0) -> Tuple[np.ndarray, np.ndarray]:
    """Deep, warm cinematic 808 sub-bass thud for card impacts and hook statements."""
    n_samples = int(duration_s * SAMPLE_RATE)
    t = np.linspace(0.0, duration_s, n_samples, endpoint=False)

    # Frequency slide downwards
    freq = end_hz + (start_hz - end_hz) * np.exp(-t * 12.0)
    phase = 2.0 * np.pi * np.cumsum(freq) / SAMPLE_RATE

    # Envelope: 4ms punch attack, exponential sub sustain and decay
    attack_samples = int(0.004 * SAMPLE_RATE)
    env = np.ones(n_samples)
    env[:attack_samples] = np.linspace(0.0, 1.0, attack_samples)
    env[attack_samples:] = np.exp(-(t[attack_samples:] - t[attack_samples]) * 8.5)

    # Fundamental sine + subtle second harmonic saturation
    fundamental = np.sin(phase)
    harmonic = 0.2 * np.sin(2.0 * phase) * np.exp(-t * 20.0)
    signal = (fundamental + harmonic) * env

    # Soft tape-style saturation to warm up sub-frequencies
    signal = np.tanh(1.2 * signal) / 1.2

    return signal, signal


def synthesize_riser(duration_s: float = 0.55, start_hz: float = 320.0, end_hz: float = 1450.0) -> Tuple[np.ndarray, np.ndarray]:
    """Subtle ambient tension crescendo / shimmer riser for major visual transitions."""
    n_samples = int(duration_s * SAMPLE_RATE)
    t = np.linspace(0.0, 1.0, n_samples, endpoint=False)

    # Exponential frequency rise
    freq = start_hz * ((end_hz / start_hz) ** (t ** 1.4))
    phase = 2.0 * np.pi * np.cumsum(freq) / SAMPLE_RATE

    # Swelling envelope peaking right before cut (at 95%), then quick 5% release
    env = np.zeros(n_samples)
    peak_idx = int(0.92 * n_samples)
    env[:peak_idx] = (t[:peak_idx] / t[peak_idx]) ** 2.5
    env[peak_idx:] = np.linspace(1.0, 0.0, n_samples - peak_idx)

    # Shimmer overtones
    signal = (
        0.55 * np.sin(phase) +
        0.25 * np.sin(phase * 1.5) +
        0.15 * np.sin(phase * 2.0) +
        0.05 * np.sin(phase * 3.0)
    ) * env

    # Spatial panning from left to right as pitch rises
    pan_l = np.cos(np.pi * 0.5 * t)
    pan_r = np.sin(np.pi * 0.5 * t)
    left = signal * pan_l
    right = signal * pan_r

    return left, right


def synthesize_chime(duration_s: float = 0.40) -> Tuple[np.ndarray, np.ndarray]:
    """Metallic crystalline chime for revenue numbers, highlights, and light sweeps."""
    n_samples = int(duration_s * SAMPLE_RATE)
    t = np.linspace(0.0, duration_s, n_samples, endpoint=False)

    # High frequency bell modes
    freqs = [2400.0, 3600.0, 4800.0, 6200.0]
    weights = [0.45, 0.30, 0.15, 0.10]
    decay_rates = [12.0, 18.0, 26.0, 35.0]

    signal = np.zeros(n_samples)
    for f, w, d in zip(freqs, weights, decay_rates):
        signal += w * np.sin(2.0 * np.pi * f * t) * np.exp(-t * d)

    return signal, signal


def main():
    print(f"[SFX Generator] Initializing procedural synthesis in: {SFX_DIR}")
    SFX_DIR.mkdir(parents=True, exist_ok=True)

    catalog = [
        ("whoosh_transition_fast.wav", synthesize_whoosh(0.18, True, 300.0, 2400.0), "SFX_TRANSITION_WHOOSH", "Fast aerodynamic whoosh for rapid camera reframing and punch cuts", -12.0),
        ("whoosh_transition_soft.wav", synthesize_whoosh(0.24, True, 200.0, 1600.0), "SFX_TRANSITION_WHOOSH", "Gentle air displacement whoosh for smooth card entrances and exits", -14.0),
        ("pop_keyword_emphasis.wav", synthesize_pop(0.040, 620.0, 160.0), "SFX_POP_BUBBLE", "Crisp organic pop for bold keyword subtitle reveals", -14.0),
        ("pop_soft_bubble.wav", synthesize_pop(0.050, 480.0, 120.0), "SFX_POP_BUBBLE", "Soft bubble pop for badge or floating pill pop-ins", -16.0),
        ("click_ui_tactile.wav", synthesize_click(0.012, 3600.0), "SFX_MOUSE_CLICK", "Tactile high-frequency micro-click for UI accents", -16.0),
        ("click_snap_subtle.wav", synthesize_click(0.016, 2800.0), "SFX_TEXT_CLICK", "Subtle acoustic snap for text appearance", -18.0),
        ("impact_sub_boom.wav", synthesize_sub_impact(0.42, 80.0, 38.0), "SFX_SUB_IMPACT", "Cinematic 808 sub-bass thud for major visual reveals and statements", -10.0),
        ("impact_reveal_warm.wav", synthesize_sub_impact(0.35, 65.0, 42.0), "SFX_SUB_IMPACT", "Warm low-mid acoustic thump for card appearances", -12.0),
        ("riser_transition_subtle.wav", synthesize_riser(0.50, 300.0, 1300.0), "SFX_RISER_CRESCENDO", "Smooth ambient tension riser leading into visual cuts", -15.0),
        ("chime_accent_crystal.wav", synthesize_chime(0.38), "SFX_CHIME_COIN", "High-frequency crystalline chime for light sweeps and key facts", -14.0),
    ]

    manifest_entries: Dict[str, Any] = {}

    for filename, (left, right), sfx_class, description, default_gain in catalog:
        out_path = SFX_DIR / filename
        save_stereo_wav(out_path, left, right, SAMPLE_RATE)
        size_bytes = out_path.stat().st_size
        duration_s = len(left) / SAMPLE_RATE

        manifest_entries[filename] = {
            "file_name": filename,
            "relative_path": f"assets/audio/sfx/{filename}",
            "sfx_class": sfx_class,
            "description": description,
            "default_gain_db": default_gain,
            "duration_seconds": round(duration_s, 4),
            "sample_rate_hz": SAMPLE_RATE,
            "channels": 2,
            "file_size_bytes": size_bytes,
            "license": "Creative Commons Zero v1.0 Universal (CC0 1.0)",
            "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
            "provenance": "Procedurally synthesized via AI Video Studio DSP engine",
            "commercial_use_permitted": True,
            "attribution_required": False
        }
        print(f"  -> Generated '{filename}' ({duration_s:.3f}s, {size_bytes} bytes, class: {sfx_class})")

    # Save manifest
    manifest_path = SFX_DIR / "sfx_manifest.json"
    manifest_doc = {
        "schema_version": "1.0.0",
        "description": "Royalty-free studio sound effects catalog with procedural mathematical provenance",
        "total_assets": len(manifest_entries),
        "license_summary": "All assets CC0 1.0 Universal Public Domain Dedication. 100% royalty-free worldwide.",
        "assets": manifest_entries
    }
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest_doc, f, indent=2)

    print(f"[SFX Generator] Successfully generated {len(manifest_entries)} SFX assets with manifest: {manifest_path.name}")


if __name__ == "__main__":
    main()
