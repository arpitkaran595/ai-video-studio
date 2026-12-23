"""
Expanded Professional SFX Library Generator
AI Video Studio — Phase 5.1B

Synthesizes an expanded suite of 23 organic, natural, non-zippery motion graphics sound effects
at 48 kHz 16-bit stereo PCM. Employs colored noise filtering, physical Helmholtz cavity modeling,
inharmonic modal glass synthesis, and binaural spatial panning.
"""

import json
from pathlib import Path
from typing import Dict, Any, Tuple
import numpy as np
import wave

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SFX_DIR = PROJECT_ROOT / "assets" / "audio" / "sfx"
SAMPLE_RATE = 48000


def save_stereo_wav(filepath: Path, left: np.ndarray, right: np.ndarray, sample_rate: int = 48000) -> None:
    """Save normalized float32 (-1.0 to +1.0) numpy arrays as 16-bit stereo PCM WAV with headroom."""
    filepath.parent.mkdir(parents=True, exist_ok=True)

    # Clean micro-fade at file boundaries (3ms Hann fade) to eliminate boundary clicks
    fade_len = int(0.003 * sample_rate)
    if len(left) > 2 * fade_len:
        fade_in = 0.5 * (1.0 - np.cos(np.pi * np.linspace(0.0, 1.0, fade_len)))
        fade_out = 0.5 * (1.0 + np.cos(np.pi * np.linspace(0.0, 1.0, fade_len)))
        left[:fade_len] *= fade_in
        right[:fade_len] *= fade_in
        left[-fade_len:] *= fade_out
        right[-fade_len:] *= fade_out

    # Headroom normalization to -1.0 dBTP (peak amplitude 0.891)
    peak = max(np.max(np.abs(left)), np.max(np.abs(right)))
    if peak > 0:
        target_peak = 0.891
        left = (left / peak) * target_peak
        right = (right / peak) * target_peak

    # Convert to 16-bit signed PCM
    pcm_left = (np.clip(left, -1.0, 1.0) * 32767.0).astype(np.int16)
    pcm_right = (np.clip(right, -1.0, 1.0) * 32767.0).astype(np.int16)

    # Interleave
    interleaved = np.empty((len(pcm_left) * 2,), dtype=np.int16)
    interleaved[0::2] = pcm_left
    interleaved[1::2] = pcm_right

    with wave.open(str(filepath), "wb") as wav_file:
        wav_file.setnchannels(2)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(interleaved.tobytes())


def generate_colored_noise(n_samples: int, color: str = "pink", seed: int = 42) -> np.ndarray:
    """Generates pure colored noise (white, pink, brown) using Voss-McCartney / IIR filter."""
    rng = np.random.default_rng(seed)
    white = rng.normal(0.0, 1.0, n_samples)
    if color == "white":
        return white
    elif color == "brown":
        # Integrate white noise: 1/f^2
        brown = np.cumsum(white)
        brown -= np.mean(brown)
        peak = np.max(np.abs(brown))
        return brown / max(1e-6, peak)
    else:  # pink noise (1/f filter approximation)
        b = [0.049922035, -0.095993537, 0.050612699, -0.004408786]
        a = [1.0, -2.494956002, 2.017265875, -0.522189400]
        y = np.zeros(n_samples)
        for i in range(n_samples):
            y[i] = b[0] * white[i]
            for j in range(1, len(b)):
                if i - j >= 0:
                    y[i] += b[j] * white[i - j]
            for j in range(1, len(a)):
                if i - j >= 0:
                    y[i] -= a[j] * y[i - j]
        peak = np.max(np.abs(y))
        return y / max(1e-6, peak)


def time_varying_bandpass(signal: np.ndarray, f_centers: np.ndarray, q_vals: np.ndarray, sample_rate: int = 48000) -> np.ndarray:
    """
    Applies time-varying 2nd-order biquad bandpass filter (Robert Bristow-Johnson Audio EQ Cookbook)
    across a signal with dynamic center frequency and Q factor.
    """
    n = len(signal)
    out = np.zeros(n)
    x1, x2, y1, y2 = 0.0, 0.0, 0.0, 0.0

    for i in range(n):
        f0 = max(20.0, min(f_centers[i], sample_rate * 0.45))
        q = max(0.2, q_vals[i])
        w0 = 2.0 * np.pi * f0 / sample_rate
        alpha = np.sin(w0) / (2.0 * q)

        b0 = alpha
        b1 = 0.0
        b2 = -alpha
        a0 = 1.0 + alpha
        a1 = -2.0 * np.cos(w0)
        a2 = 1.0 - alpha

        # Normalized coefficients
        b0_norm = b0 / a0
        b2_norm = b2 / a0
        a1_norm = a1 / a0
        a2_norm = a2 / a0

        x0 = signal[i]
        y0 = b0_norm * x0 + b2_norm * x2 - a1_norm * y1 - a2_norm * y2
        out[i] = y0

        x2, x1 = x1, x0
        y2, y1 = y1, y0

    return out


# ==============================================================================
# 1. WHOOSH VARIATIONS (Pure aerodynamic air textures, zero sinusoidal carrier)
# ==============================================================================

def make_airy_smooth_whoosh(duration_s: float = 0.28) -> Tuple[np.ndarray, np.ndarray]:
    """Smooth airy whoosh: velvety pink noise sweeping gently through mid-range."""
    n = int(duration_s * SAMPLE_RATE)
    t = np.linspace(0.0, 1.0, n, endpoint=False)
    # Bell envelope peaking at 55%
    env = np.sin(np.pi * (t ** 0.85)) ** 2.2

    noise = generate_colored_noise(n, color="pink", seed=301)
    # Frequency sweep 320Hz -> 1100Hz -> 280Hz
    f_center = 320.0 + 780.0 * (np.sin(np.pi * t) ** 1.8)
    q = np.full(n, 0.9)  # Soft, wide Q factor prevents any whistling/zipping

    filtered = time_varying_bandpass(noise, f_center, q) * env
    # Subtle stereo width
    shift = int(0.0018 * SAMPLE_RATE)
    left = np.pad(filtered, (0, shift))[:n]
    right = np.pad(filtered, (shift, 0))[shift:shift + n]
    return left, right


def make_cinematic_slow_whoosh(duration_s: float = 0.55) -> Tuple[np.ndarray, np.ndarray]:
    """Slow cinematic whoosh: broad brown/pink rush with deep body and long trailing decay."""
    n = int(duration_s * SAMPLE_RATE)
    t = np.linspace(0.0, 1.0, n, endpoint=False)
    # Asymmetric slow swell peaking at 45% then gentle release
    env = np.where(t < 0.45, np.sin(np.pi * 0.5 * (t / 0.45)) ** 2, np.cos(np.pi * 0.5 * ((t - 0.45) / 0.55)) ** 1.5)

    noise = 0.6 * generate_colored_noise(n, color="brown", seed=302) + 0.4 * generate_colored_noise(n, color="pink", seed=303)
    f_center = 180.0 + 550.0 * (np.sin(np.pi * t) ** 1.4)
    q = np.full(n, 0.75)

    filtered = time_varying_bandpass(noise, f_center, q) * env
    # Spatial pan from left to right
    pan_l = np.cos(np.pi * 0.4 * t)
    pan_r = np.sin(np.pi * 0.4 * t)
    return filtered * pan_l, filtered * pan_r


def make_deep_soft_whoosh(duration_s: float = 0.38) -> Tuple[np.ndarray, np.ndarray]:
    """Deep soft whoosh: low center frequency (120Hz-450Hz), warm and completely unobtrusive."""
    n = int(duration_s * SAMPLE_RATE)
    t = np.linspace(0.0, 1.0, n, endpoint=False)
    env = np.sin(np.pi * t) ** 2.0

    noise = generate_colored_noise(n, color="brown", seed=304)
    f_center = 140.0 + 310.0 * (np.sin(np.pi * t) ** 1.2)
    q = np.full(n, 0.7)

    filtered = time_varying_bandpass(noise, f_center, q) * env
    return filtered, filtered


def make_reverse_whoosh(duration_s: float = 0.32) -> Tuple[np.ndarray, np.ndarray]:
    """Reverse whoosh: exponential swell from silence building up to a cut."""
    n = int(duration_s * SAMPLE_RATE)
    t = np.linspace(0.0, 1.0, n, endpoint=False)
    # Exponential build peaking at 92% then rapid release
    env = np.where(t < 0.92, (t / 0.92) ** 3.0, (1.0 - (t - 0.92) / 0.08) ** 1.5)

    noise = generate_colored_noise(n, color="pink", seed=305)
    f_center = 200.0 * ((1400.0 / 200.0) ** (t ** 1.5))
    q = np.full(n, 0.85)

    filtered = time_varying_bandpass(noise, f_center, q) * env
    return filtered, filtered


def make_transition_short_whoosh(duration_s: float = 0.16) -> Tuple[np.ndarray, np.ndarray]:
    """Short transition sweep: quick 160ms airy flick for rapid camera cuts."""
    n = int(duration_s * SAMPLE_RATE)
    t = np.linspace(0.0, 1.0, n, endpoint=False)
    env = np.sin(np.pi * t) ** 2.5

    noise = generate_colored_noise(n, color="pink", seed=306)
    f_center = 400.0 + 1200.0 * (np.sin(np.pi * t) ** 2.0)
    q = np.full(n, 1.0)

    filtered = time_varying_bandpass(noise, f_center, q) * env
    return filtered, filtered


def make_directional_swipe(duration_s: float = 0.30) -> Tuple[np.ndarray, np.ndarray]:
    """Gentle directional swipe: airy pass-by with distinct left-to-right stereo movement."""
    n = int(duration_s * SAMPLE_RATE)
    t = np.linspace(0.0, 1.0, n, endpoint=False)
    env = np.sin(np.pi * t) ** 2.0

    noise = generate_colored_noise(n, color="pink", seed=307)
    f_center = 350.0 + 800.0 * (np.sin(np.pi * t) ** 1.5)
    q = np.full(n, 0.85)
    filtered = time_varying_bandpass(noise, f_center, q) * env

    # Binaural trajectory
    pan_l = np.cos(np.pi * 0.5 * (t ** 1.2))
    pan_r = np.sin(np.pi * 0.5 * (t ** 1.2))
    return filtered * pan_l, filtered * pan_r


# ==============================================================================
# 2. MOTION VARIATIONS (Surface slides, frictional sweeps, light accents)
# ==============================================================================

def make_slow_slide(duration_s: float = 0.45) -> Tuple[np.ndarray, np.ndarray]:
    """Slow slide: warm frictional glide simulating card entering negative space."""
    n = int(duration_s * SAMPLE_RATE)
    t = np.linspace(0.0, 1.0, n, endpoint=False)
    # Trapezoidal envelope with soft curves
    env = np.sin(np.pi * (t ** 0.7)) ** 1.8

    noise = 0.7 * generate_colored_noise(n, color="brown", seed=401) + 0.3 * generate_colored_noise(n, color="pink", seed=402)
    f_center = 220.0 + 280.0 * (1.0 - t ** 1.5)
    q = np.full(n, 0.65)
    filtered = time_varying_bandpass(noise, f_center, q) * env
    return filtered, filtered


def make_soft_movement_sweep(duration_s: float = 0.32) -> Tuple[np.ndarray, np.ndarray]:
    """Soft movement sweep: medium velocity card repositioning sound."""
    n = int(duration_s * SAMPLE_RATE)
    t = np.linspace(0.0, 1.0, n, endpoint=False)
    env = np.sin(np.pi * t) ** 2.2
    noise = generate_colored_noise(n, color="pink", seed=403)
    f_center = 280.0 + 650.0 * (np.sin(np.pi * t) ** 1.3)
    filtered = time_varying_bandpass(noise, f_center, np.full(n, 0.8)) * env
    return filtered, filtered


def make_light_sweep_accent(duration_s: float = 0.26) -> Tuple[np.ndarray, np.ndarray]:
    """Light sweep accent: high-mid delicate air sweep representing specular sheen."""
    n = int(duration_s * SAMPLE_RATE)
    t = np.linspace(0.0, 1.0, n, endpoint=False)
    env = np.sin(np.pi * t) ** 2.4
    noise = generate_colored_noise(n, color="pink", seed=404)
    # Sweeping from 1800Hz to 3800Hz
    f_center = 1800.0 + 2000.0 * (np.sin(np.pi * t) ** 1.6)
    filtered = time_varying_bandpass(noise, f_center, np.full(n, 1.2)) * env
    return filtered * 0.7, filtered * 0.7


def make_reverse_pull(duration_s: float = 0.36) -> Tuple[np.ndarray, np.ndarray]:
    """Reverse pull: downward trajectory for card dismissal or exit."""
    n = int(duration_s * SAMPLE_RATE)
    t = np.linspace(0.0, 1.0, n, endpoint=False)
    env = (1.0 - t) * (np.sin(np.pi * (t ** 0.6)) ** 1.8)
    noise = generate_colored_noise(n, color="brown", seed=405)
    f_center = 750.0 - 450.0 * (t ** 0.8)
    filtered = time_varying_bandpass(noise, f_center, np.full(n, 0.85)) * env
    return filtered, filtered


def make_transition_swell(duration_s: float = 0.60) -> Tuple[np.ndarray, np.ndarray]:
    """Cinematic transition swell: warm sub-air swell bridging scenes."""
    n = int(duration_s * SAMPLE_RATE)
    t = np.linspace(0.0, 1.0, n, endpoint=False)
    # Safe positive piecewise evaluation
    t_safe = np.clip(t / 0.6, 0.0, 1.0)
    t_decay = np.clip((t - 0.6) / 0.4, 0.0, 1.0)
    env = np.where(t < 0.6, t_safe ** 2.2, np.cos(np.pi * 0.5 * t_decay) ** 1.8)
    noise = 0.8 * generate_colored_noise(n, color="brown", seed=406) + 0.2 * generate_colored_noise(n, color="pink", seed=407)
    f_center = 120.0 + 400.0 * (t ** 1.2)
    filtered = time_varying_bandpass(noise, f_center, np.full(n, 0.7)) * env
    return filtered, filtered


# ==============================================================================
# 3. TYPOGRAPHY VARIATIONS (Helmholtz pops, tactile clicks, reveal ticks)
# ==============================================================================

def make_soft_pop(duration_s: float = 0.040) -> Tuple[np.ndarray, np.ndarray]:
    """Soft pop: natural acoustic wood / bottle cork resonance (380Hz down to 160Hz)."""
    n = int(duration_s * SAMPLE_RATE)
    t = np.linspace(0.0, duration_s, n, endpoint=False)
    freq = 160.0 + (380.0 - 160.0) * np.exp(-t * 90.0)
    phase = 2.0 * np.pi * np.cumsum(freq) / SAMPLE_RATE

    attack = int(0.002 * SAMPLE_RATE)
    env = np.ones(n)
    env[:attack] = np.linspace(0.0, 1.0, attack)
    env[attack:] = np.exp(-(t[attack:] - t[attack]) * 105.0)

    # Fundamental + warm body overtone
    signal = (np.sin(phase) + 0.18 * np.sin(2.0 * phase)) * env
    return signal, signal


def make_bubble_pop(duration_s: float = 0.055) -> Tuple[np.ndarray, np.ndarray]:
    """Bubble pop: liquid droplet pitch glide for floating pill pop-ins."""
    n = int(duration_s * SAMPLE_RATE)
    t = np.linspace(0.0, duration_s, n, endpoint=False)
    # Glide up then rapid decay
    freq = 280.0 + 420.0 * np.sin(np.pi * (t / duration_s) ** 0.5)
    phase = 2.0 * np.pi * np.cumsum(freq) / SAMPLE_RATE

    attack = int(0.003 * SAMPLE_RATE)
    env = np.ones(n)
    env[:attack] = np.linspace(0.0, 1.0, attack)
    env[attack:] = np.exp(-(t[attack:] - t[attack]) * 80.0)

    signal = np.sin(phase) * env
    return signal, signal


def make_punchy_keyword_pop(duration_s: float = 0.045) -> Tuple[np.ndarray, np.ndarray]:
    """Punchy keyword pop: firmer low-mid transient punch for emphasized text."""
    n = int(duration_s * SAMPLE_RATE)
    t = np.linspace(0.0, duration_s, n, endpoint=False)
    freq = 200.0 + (520.0 - 200.0) * np.exp(-t * 110.0)
    phase = 2.0 * np.pi * np.cumsum(freq) / SAMPLE_RATE

    attack = int(0.0015 * SAMPLE_RATE)
    env = np.ones(n)
    env[:attack] = np.linspace(0.0, 1.0, attack)
    env[attack:] = np.exp(-(t[attack:] - t[attack]) * 85.0)

    signal = (np.sin(phase) + 0.25 * np.sin(2.0 * phase) + 0.1 * np.sin(3.0 * phase)) * env
    # Soft saturation for punch
    signal = np.tanh(1.3 * signal) / 1.3
    return signal, signal


def make_soft_text_click(duration_s: float = 0.018) -> Tuple[np.ndarray, np.ndarray]:
    """Soft text click: acoustic fingertip tap / subtle keypress (1.8kHz resonance)."""
    n = int(duration_s * SAMPLE_RATE)
    t = np.linspace(0.0, duration_s, n, endpoint=False)
    omega = 2.0 * np.pi * 1800.0
    signal = np.sin(omega * t) * np.exp(-t * 320.0)
    return signal, signal


def make_tactile_ui_click(duration_s: float = 0.014) -> Tuple[np.ndarray, np.ndarray]:
    """Tactile UI click: clean micro-switch click for interactive elements."""
    n = int(duration_s * SAMPLE_RATE)
    t = np.linspace(0.0, duration_s, n, endpoint=False)
    omega = 2.0 * np.pi * 2900.0
    signal = (np.sin(omega * t) + 0.3 * np.sin(2.0 * omega * t)) * np.exp(-t * 420.0)
    return signal, signal


def make_subtle_text_reveal_tick(duration_s: float = 0.010) -> Tuple[np.ndarray, np.ndarray]:
    """Subtle text reveal tick: ultra-short 10ms micro-tick for character reveals."""
    n = int(duration_s * SAMPLE_RATE)
    t = np.linspace(0.0, duration_s, n, endpoint=False)
    omega = 2.0 * np.pi * 3400.0
    signal = np.sin(omega * t) * np.exp(-t * 600.0)
    return signal, signal


# ==============================================================================
# 4. CINEMATIC VARIATIONS (Glass shimmers, crystal chimes, restrained impacts)
# ==============================================================================

def make_glass_shimmer(duration_s: float = 0.42) -> Tuple[np.ndarray, np.ndarray]:
    """Glass shimmer: inharmonic glass modes (1420Hz, 2280Hz, 3190Hz, 4450Hz) with natural decay."""
    n = int(duration_s * SAMPLE_RATE)
    t = np.linspace(0.0, duration_s, n, endpoint=False)

    modes = [1420.0, 2280.0, 3190.0, 4450.0]
    weights = [0.45, 0.30, 0.15, 0.10]
    decays = [11.0, 16.0, 24.0, 32.0]

    signal = np.zeros(n)
    for f, w, d in zip(modes, weights, decays):
        signal += w * np.sin(2.0 * np.pi * f * t) * np.exp(-t * d)

    # Gentle stereo chorus / diffusion
    shift = int(0.002 * SAMPLE_RATE)
    left = np.pad(signal, (0, shift))[:n]
    right = np.pad(signal, (shift, 0))[shift:shift + n]
    return left, right


def make_crystal_chime(duration_s: float = 0.50) -> Tuple[np.ndarray, np.ndarray]:
    """Crystal chime: high crystalline bell modes (2.4kHz, 3.6kHz, 5.2kHz, 7.1kHz)."""
    n = int(duration_s * SAMPLE_RATE)
    t = np.linspace(0.0, duration_s, n, endpoint=False)

    modes = [2400.0, 3600.0, 5200.0, 7100.0]
    weights = [0.40, 0.30, 0.20, 0.10]
    decays = [8.0, 12.0, 18.0, 25.0]

    signal = np.zeros(n)
    for f, w, d in zip(modes, weights, decays):
        signal += w * np.sin(2.0 * np.pi * f * t) * np.exp(-t * d)

    return signal, signal


def make_soft_impact(duration_s: float = 0.38) -> Tuple[np.ndarray, np.ndarray]:
    """Soft impact: controlled acoustic thud (65Hz down to 42Hz) with zero distortion."""
    n = int(duration_s * SAMPLE_RATE)
    t = np.linspace(0.0, duration_s, n, endpoint=False)

    freq = 42.0 + (65.0 - 42.0) * np.exp(-t * 14.0)
    phase = 2.0 * np.pi * np.cumsum(freq) / SAMPLE_RATE

    attack = int(0.003 * SAMPLE_RATE)
    env = np.ones(n)
    env[:attack] = np.linspace(0.0, 1.0, attack)
    env[attack:] = np.exp(-(t[attack:] - t[attack]) * 9.5)

    # Pure fundamental sine + subtle body overtone
    signal = (np.sin(phase) + 0.15 * np.sin(2.0 * phase)) * env
    signal = np.tanh(1.1 * signal) / 1.1
    return signal, signal


def make_deep_sub_impact(duration_s: float = 0.48) -> Tuple[np.ndarray, np.ndarray]:
    """Deep sub impact: restrained cinematic low end (52Hz down to 34Hz), zero boominess."""
    n = int(duration_s * SAMPLE_RATE)
    t = np.linspace(0.0, duration_s, n, endpoint=False)

    freq = 34.0 + (52.0 - 34.0) * np.exp(-t * 10.0)
    phase = 2.0 * np.pi * np.cumsum(freq) / SAMPLE_RATE

    attack = int(0.004 * SAMPLE_RATE)
    env = np.ones(n)
    env[:attack] = np.linspace(0.0, 1.0, attack)
    env[attack:] = np.exp(-(t[attack:] - t[attack]) * 7.5)

    signal = np.sin(phase) * env
    return signal, signal


def make_airy_riser(duration_s: float = 0.65) -> Tuple[np.ndarray, np.ndarray]:
    """Airy riser: ambient rising air wash (250Hz -> 900Hz) with zero screeching."""
    n = int(duration_s * SAMPLE_RATE)
    t = np.linspace(0.0, 1.0, n, endpoint=False)
    # Swell peaking at 92%
    env = np.where(t < 0.92, (t / 0.92) ** 2.2, np.cos(np.pi * 0.5 * ((t - 0.92) / 0.08)) ** 2.0)

    noise = generate_colored_noise(n, color="pink", seed=501)
    f_center = 250.0 + 650.0 * (t ** 1.5)
    q = np.full(n, 0.8)
    filtered = time_varying_bandpass(noise, f_center, q) * env

    pan_l = np.cos(np.pi * 0.4 * t)
    pan_r = np.sin(np.pi * 0.4 * t)
    return filtered * pan_l, filtered * pan_r


def make_delicate_sparkle(duration_s: float = 0.34) -> Tuple[np.ndarray, np.ndarray]:
    """Delicate sparkle: high-register micro-bells for glass specular highlights."""
    n = int(duration_s * SAMPLE_RATE)
    t = np.linspace(0.0, duration_s, n, endpoint=False)

    modes = [4800.0, 6200.0, 7800.0, 9100.0]
    weights = [0.4, 0.3, 0.2, 0.1]
    decays = [18.0, 24.0, 32.0, 40.0]

    signal = np.zeros(n)
    for f, w, d in zip(modes, weights, decays):
        signal += w * np.sin(2.0 * np.pi * f * t) * np.exp(-t * d)

    return signal * 0.6, signal * 0.6


def main():
    print(f"[Expanded SFX Generator] Generating 23 professional studio SFX in: {SFX_DIR}")
    SFX_DIR.mkdir(parents=True, exist_ok=True)

    catalog = [
        # --- WHOOSH CATEGORY ---
        ("whoosh_airy_smooth.wav", make_airy_smooth_whoosh(0.28), "SFX_WHOOSH_AIRY", "Smooth velvety pink air whoosh for gentle visual transitions", -14.0),
        ("whoosh_cinematic_slow.wav", make_cinematic_slow_whoosh(0.55), "SFX_WHOOSH_CINEMATIC", "Slow cinematic whoosh with deep body and stereo spatial movement", -13.0),
        ("whoosh_deep_soft.wav", make_deep_soft_whoosh(0.38), "SFX_WHOOSH_DEEP", "Deep warm whoosh with low-mid acoustic displacement (120-450Hz)", -14.0),
        ("whoosh_reverse_swell.wav", make_reverse_whoosh(0.32), "SFX_WHOOSH_REVERSE", "Exponential reverse whoosh swelling cleanly into a scene cut", -15.0),
        ("whoosh_transition_short.wav", make_transition_short_whoosh(0.16), "SFX_WHOOSH_SHORT", "Tight 160ms airy flick for rapid camera reframing cuts", -14.0),
        ("whoosh_directional_swipe.wav", make_directional_swipe(0.30), "SFX_WHOOSH_DIRECTIONAL", "Binaural left-to-right directional air swipe for sliding elements", -14.0),

        # --- MOTION CATEGORY ---
        ("motion_slide_slow.wav", make_slow_slide(0.45), "SFX_MOTION_SLIDE", "Warm frictional glide simulating card entering negative space", -16.0),
        ("motion_sweep_soft.wav", make_soft_movement_sweep(0.32), "SFX_MOTION_SWEEP", "Soft aerodynamic sweep for medium velocity card repositioning", -15.0),
        ("motion_light_sweep.wav", make_light_sweep_accent(0.26), "SFX_MOTION_LIGHT_SWEEP", "High-mid delicate air sweep representing specular sheen across glass", -16.0),
        ("motion_reverse_pull.wav", make_reverse_pull(0.36), "SFX_MOTION_REVERSE_PULL", "Downward frequency pull for card dismissal or exit transitions", -15.0),
        ("motion_transition_swell.wav", make_transition_swell(0.60), "SFX_MOTION_SWELL", "Warm sub-air ambient transition swell bridging major topics", -14.0),

        # --- TYPOGRAPHY CATEGORY ---
        ("typo_pop_soft.wav", make_soft_pop(0.040), "SFX_TYPO_POP_SOFT", "Natural acoustic wood / bottle cork resonance (380Hz-160Hz)", -16.0),
        ("typo_pop_bubble.wav", make_bubble_pop(0.055), "SFX_TYPO_POP_BUBBLE", "Liquid droplet bubble pop for floating badges and pill pop-ins", -16.0),
        ("typo_pop_punchy.wav", make_punchy_keyword_pop(0.045), "SFX_TYPO_POP_PUNCHY", "Punchy low-mid acoustic pop for bold emphasized keywords", -15.0),
        ("typo_click_text.wav", make_soft_text_click(0.018), "SFX_TYPO_CLICK_TEXT", "Gentle acoustic fingertip tap / subtle text appearance tick", -18.0),
        ("typo_click_tactile.wav", make_tactile_ui_click(0.014), "SFX_TYPO_CLICK_TACTILE", "Clean tactile micro-switch click for interactive mockup buttons", -16.0),
        ("typo_tick_reveal.wav", make_subtle_text_reveal_tick(0.010), "SFX_TYPO_TICK_REVEAL", "Ultra-short 10ms micro-tick for character reveals", -20.0),

        # --- CINEMATIC CATEGORY ---
        ("cinematic_glass_shimmer.wav", make_glass_shimmer(0.42), "SFX_CINEMATIC_SHIMMER", "Inharmonic glass chime modes (1420-4450Hz) with natural decay", -15.0),
        ("cinematic_crystal_chime.wav", make_crystal_chime(0.50), "SFX_CINEMATIC_CHIME", "High crystalline bell modes (2.4-7.1kHz) with metallic ring-down", -14.0),
        ("cinematic_impact_soft.wav", make_soft_impact(0.38), "SFX_CINEMATIC_IMPACT_SOFT", "Controlled acoustic thud (65-42Hz) with zero distortion or boom", -12.0),
        ("cinematic_sub_impact_deep.wav", make_deep_sub_impact(0.48), "SFX_CINEMATIC_SUB_IMPACT", "Restrained cinematic low-end weight (52-34Hz) for dramatic reveals", -10.0),
        ("cinematic_riser_airy.wav", make_airy_riser(0.65), "SFX_CINEMATIC_RISER", "Ambient rising air wash with smooth swell leading into cuts", -16.0),
        ("cinematic_sparkle_delicate.wav", make_delicate_sparkle(0.34), "SFX_CINEMATIC_SPARKLE", "High-register delicate micro-bells for glass specular highlights", -17.0),
    ]

    # Load existing manifest if present to preserve earlier assets
    manifest_path = SFX_DIR / "sfx_manifest.json"
    existing_assets = {}
    if manifest_path.exists():
        try:
            with open(manifest_path, "r", encoding="utf-8") as f:
                existing_assets = json.load(f).get("assets", {})
        except Exception:
            pass

    for filename, (left, right), sfx_class, description, default_gain in catalog:
        out_path = SFX_DIR / filename
        save_stereo_wav(out_path, left, right, SAMPLE_RATE)
        size_bytes = out_path.stat().st_size
        duration_s = len(left) / SAMPLE_RATE

        existing_assets[filename] = {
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
            "provenance": "Procedural physical modeling DSP via AI Video Studio Engine",
            "commercial_use_permitted": True,
            "attribution_required": False
        }
        print(f"  -> Generated '{filename}' ({duration_s:.3f}s, {size_bytes} bytes, class: {sfx_class})")

    manifest_doc = {
        "schema_version": "1.1.0",
        "description": "Expanded studio sound effects catalog with procedural physical modeling provenance",
        "total_assets": len(existing_assets),
        "license_summary": "All assets CC0 1.0 Universal Public Domain Dedication. 100% royalty-free worldwide.",
        "assets": existing_assets
    }
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest_doc, f, indent=2)

    print(f"[Expanded SFX Generator] Catalog updated with {len(existing_assets)} total assets in: {manifest_path.name}")


if __name__ == "__main__":
    main()
