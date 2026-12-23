# Sound Design Guide & Acoustic Engineering Standards

> **Authoritative Specification**: AI Video Studio Audio & Sound Design Engine  
> **Target Standards**: EBU R128, ITU-R BS.1770-4, AES TD1004 Short-Form Video  
> **Directory**: `docs/SOUND_DESIGN_GUIDE.md`

---

## 1. Acoustic Engineering Philosophy: "Subconscious Reinforcement"

In high-retention video, sound design is not an afterthought; it is 50% of the retention equation. The human brain processes auditory transients faster than visual changes ($10\text{ms}$ auditory reaction time vs. $50\text{ms}$ visual). 

By pairing visual events (captions, cards, cuts, and punches) with tactile acoustic transients, the viewer's subconscious attention is continuously renewed.

---

## 2. Four-Tier Audio Layering Architecture

Every project mix is organized into four strictly segregated audio stems:

```
[Master Bus: Limiter @ -1.0 dBTP, Target -14.0 LUFS]
     ▲
     ├── Stem 1: Dialogue Master (A1)
     │   └── EQ: 80Hz HPF, 3.5kHz presence boost | Comp: 3:1, Fast Attack | Gain: 0.0 dB
     │
     ├── Stem 2: Sound Design FX (A2)
     │   └── Micro Clicks, Pops, Whooshes, Sub-Booms | Mix: -10 dB to -16 dB relative to Speech
     │
     ├── Stem 3: Background Music Bed (A3)
     │   └── Lo-Fi / House / Synth | Ducked -18 dB to -22 dB under Speech | Dynamic sidechain
     │
     └── Stem 4: Ambient Atmosphere / Foley (A4)
         └── Room tone, subtle office/nature Foley | Mix: -28 dB to -34 dB
```

---

## 3. Sound Effects Catalog & Frequency Allocations

| SFX Class | Acoustic Characteristic | Primary Frequency Band | Duration | Target Mix Level | Synchronized Visual Trigger |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`SFX_TEXT_CLICK`** | Crisp tactile click / keypress | $2.5\text{kHz} - 5.0\text{kHz}$ | $10\text{ms} - 25\text{ms}$ | $-16\text{ dBFS}$ | Spoken keyword highlight reveal |
| **`SFX_POP_BUBBLE`** | Wooden pop / soft bubble | $400\text{Hz} - 1.2\text{kHz}$ | $20\text{ms} - 45\text{ms}$ | $-14\text{ dBFS}$ | Floating emoji, badge, or pill pop-in |
| **`SFX_TRANSITION_WHOOSH`**| Smooth air displacement | $150\text{Hz} - 3.5\text{kHz}$ | $150\text{ms} - 240\text{ms}$| $-12\text{ dBFS}$ | Camera reframing cut, punch-in, slide |
| **`SFX_SUB_IMPACT`** | Deep 808 sub-bass thud | $45\text{Hz} - 80\text{Hz}$ | $300\text{ms} - 500\text{ms}$| $-10\text{ dBFS}$ | Interstitial reveal, hook punchline |
| **`SFX_CHIME_COIN`** | Metallic high-frequency ring | $4.0\text{kHz} - 9.0\text{kHz}$ | $350\text{ms} - 600\text{ms}$| $-8\text{ dBFS}$ | Salary stats, revenue numbers, checkmarks |
| **`SFX_SWEEP_METALLIC`** | Shimmering blade / sheen | $2.0\text{kHz} - 7.0\text{kHz}$ | $200\text{ms} - 400\text{ms}$| $-14\text{ dBFS}$ | Specular light sweep across glass card |
| **`SFX_MOUSE_CLICK`** | Mechanical switch click | $1.5\text{kHz} - 3.2\text{kHz}$ | $8\text{ms} - 16\text{ms}$ | $-15\text{ dBFS}$ | UI cursor clicking button in 3D mockup |

---

## 4. Millisecond Synchronization Engine

- **Leading Edge Rule**: Sound effects must trigger exactly on-frame or lead the visual frame by **$1\text{ frame}$ ($33\text{ms}$)**. A sound that lags behind the visual by even 2 frames ($66\text{ms}$) creates a sluggish, out-of-sync psychological impression.
- **Envelope Pre-Rumble**: Whoosh transitions should start their ramp-up **$2\text{ frames}$ before** the visual cut point, reaching peak amplitude precisely on the cut frame.

---

## 5. Music Bed Ducking & Spectral Carving

To ensure dialogue remains 100% intelligible over the musical accompaniment:

1. **Spectral Carving (Static EQ)**:
   - Apply a $-3.0\text{ dB}$ parametric bell cut with $Q = 1.4$ centered at **$1.8\text{kHz}$** on the music track. This carves an acoustic pocket specifically reserved for the human vocal formant.
2. **Dynamic Sidechain Ducking**:
   - Attack time: **$15\text{ms}$** (fast response when speaker begins speaking).
   - Release / Recovery time: **$250\text{ms}$** (smooth musical swelling during natural pauses).
   - Attenuation Depth:
     - Talking Head sections: Ducked by **$-18.0\text{ dB}$ to $-22.0\text{ dB}$**.
     - B-roll cutaway intervals ($> 1.5\text{s}$ pause): Swells upward by **$+6.0\text{ dB}$** to drive emotional momentum.

---

## 6. Mastering Targets (EBU R128 & Social Standards)

| Parameter | Mode 1: Premium High-Retention | Mode 2: Clean Testimonial | Delivery Compliance |
| :--- | :--- | :--- | :--- |
| **Integrated Loudness** | **$-14.0\text{ LUFS} \pm 0.5\text{ LUFS}$** | **$-16.0\text{ LUFS} \pm 1.0\text{ LUFS}$** | Meets YouTube Shorts, TikTok, Reels |
| **Maximum True Peak** | **$-1.0\text{ dBTP}$** | **$-1.0\text{ dBTP}$** | Prevents inter-sample DAC clipping |
| **Loudness Range (LRA)**| **$1.8 - 3.0\text{ LU}$** (Tight, punchy) | **$3.5 - 6.0\text{ LU}$** (Natural, open) | Speech-dominant intelligibility |
| **Dialogue-to-Music Offset**| $+18\text{ dB}$ dialogue advantage | $+22\text{ dB}$ dialogue advantage | Zero listener straining |
