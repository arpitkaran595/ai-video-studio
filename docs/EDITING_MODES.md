# Editing Modes Specification — High-Retention vs. Clean Testimonial

> **Authoritative Specification**: AI Video Studio Dual-Mode Editing Architecture  
> **Modes Supported**: `PREMIUM_HIGH_RETENTION` | `CLEAN_TESTIMONIAL`  
> **Directory**: `docs/EDITING_MODES.md`

---

## 1. Architectural Overview

The AI Video Studio is engineered to support two distinct creative pipelines from a single codebase. Rather than applying a one-size-fits-all edit, the system configures its pacing, typography, motion graphics, color grading, and sound design according to the selected mode.

```
                      Raw Footage Ingested
                               │
                ┌──────────────┴──────────────┐
                ▼                             ▼
   [Mode 1: Premium High-Retention]    [Mode 2: Clean Testimonial]
   ├── Rapid Shot Rhythm (2.5s ASD)    ├── Natural Rhythm (5.0s-8.0s ASD)
   ├── 3-Layer Sandwich Compositing    ├── Single Base Layer (Clean Grade)
   ├── Kinetic Karaoke Captions        ├── Elegant Sentence-Case Subtitles
   ├── 3D Liquid Glass & UI Cards      ├── Minimal Brand Lower-Third Only
   ├── 1.6 SFX/sec Synchronized Audio  ├── Gentle Acoustic Master (-16 LUFS)
   └── Full-Screen Interstitials       └── Zero Gimmick Overlays
```

---

## 2. Mode 1: Premium High-Retention Mode

### Target Content:
- Educational Reels, Creator Podcasts, Tech Tutorials, SaaS Product Launches, High-Engagement YouTube Shorts.

### Editorial Specifications:
1. **Shot Cadence & Pacing**:
   - Average Shot Duration: **$2.2\text{s} - 3.0\text{s}$**.
   - Cuts per minute: **$18 - 24\text{ cuts/min}$**.
   - Speech pause trimming: Pauses $> 0.30\text{s}$ tightened with $100\text{ms}$ breath margins.
   - Reframing: Alternates between $1.00\times$ medium shot and $1.25\times$ punch-in zoom on dialogue stress points.
2. **Typography & Captions**:
   - Style: Ultra-bold geometric sans-serif (ALL UPPERCASE).
   - Placement: Vertical center sweet spot ($Y \in [62\%, 72\%]$).
   - Animation: Word-by-word streaming with dynamic scale bounce ($1.15\times \to 1.00\times$) and bouncing karaoke highlight box.
   - Color Coding: Electric Yellow (`#FFE600`) and Electric Cyan (`#00E5FF`) on thematic keywords.
3. **Motion Graphics Layer**:
   - 3-Layer Sandwich Holdout Compositing (Base Video $\to$ Liquid Glass Card $\to$ RVM Foreground Speaker Holdout).
   - Liquid glass cards with 34px bevel displacement refraction, neutral obsidian substrate, and specular light sweeps.
   - 3D perspective browser mockups, animated cursor clicks, and floating brand badges.
   - Full-screen pattern interrupt interstitials on climactic statements.
4. **Color & Lighting**:
   - Base video receives uniform global background darkening ($0.74\times$) and 2px optical blur during graphic events.
   - Speaker cutout preserved at $100\%$ untouched original exposure ($\Delta = 0.000000$).
5. **Sound Design**:
   - Sound density: **$1.5 - 1.8\text{ SFX/second}$**.
   - Layered whooshes, micro-clicks on text highlights, sub-bass thuds on camera punches, and coin chimes on data.
   - Loudness target: **$-14.0\text{ LUFS} \pm 0.5\text{ LUFS}$** (tight LRA $1.8 - 2.8\text{ LU}$).

---

## 3. Mode 2: Clean Professional Testimonial Mode

### Target Content:
- Customer Success Testimonials, B2B Case Studies, Corporate Leadership Interviews, Healthcare / Financial Client Stories, Serious Documentary Shorts.

### Editorial Specifications:
1. **Shot Cadence & Pacing**:
   - Average Shot Duration: **$4.5\text{s} - 7.5\text{s}$**.
   - Cuts per minute: **$8 - 12\text{ cuts/min}$**.
   - Speech pause trimming: Conservative. Pauses $> 0.60\text{s}$ gently shortened to $0.35\text{s}$, strictly preserving the speaker's emotional cadence and thoughtful pauses.
   - Reframing: Restrained and gentle. Slow continuous push-in zoom ($1.000\times \to 1.040\times$ over 10 seconds) rather than abrupt jump cuts.
2. **Typography & Subtitles**:
   - Style: Clean modern sans-serif (*Inter*, *SF Pro Display*, or *Roboto*), Sentence Case.
   - Placement: Lower third ($Y \in [80\%, 88\%]$), anchored inside a subtle translucent black pill (`rgba(10, 15, 20, 0.65)`).
   - Animation: Smooth 2-line phrase streaming. No bouncing highlight boxes or jumping text.
   - Color: Pure white text with soft dark drop shadow. No loud neon yellow or cyan.
3. **Motion Graphics Layer**:
   - **Strict Isolation**: No floating emojis, no 3D cartoon icons, no liquid-glass cards, no full-screen flashy interstitials.
   - Allowed Graphics:
     - Minimalist Lower-Third Name / Title Banner (e.g. *"Sarah Jenkins • VP of Engineering"*).
     - Clean branded company logo watermark in upper corner ($X=60, Y=120$, $180\text{px}$ width, $40\%$ opacity).
     - Subtle statistics callout (e.g. *"+42% Revenue Growth"* in clean typography with a single thin divider line).
4. **B-Roll Integration**:
   - High-quality, contextually accurate authentic B-roll (client using software, office collaboration, real customer environment).
   - Minimum B-roll shot duration: **$3.5\text{s}$**.
   - Smooth $0.5\text{s}$ cross-dissolve transitions into B-roll, replacing rapid hard cuts.
5. **Color & Lighting**:
   - Natural cinematic documentary grade: balanced skin tones, true whites, gentle shadow lift, zero artificial vignettes.
   - No background dimming or artificial background blur.
6. **Sound Design**:
   - Sound density: **$0.0 - 0.2\text{ SFX/second}$** (Zero gaming or meme sounds!).
   - Sound design is strictly limited to subtle, elegant acoustic whooshes on lower-third title card entrances.
   - Warm, inspiring acoustic / orchestral / piano background music bed mixed at **$-22.0\text{ dB}$** with gentle speech ducking.
   - Loudness target: **$-16.0\text{ LUFS} \pm 1.0\text{ LUFS}$** (natural, dynamic LRA $4.0 - 7.0\text{ LU}$).

---

## 4. Feature Matrix Comparison

| Editing Dimension | Mode 1: Premium High-Retention | Mode 2: Clean Testimonial |
| :--- | :--- | :--- |
| **Primary Audience** | Social feed scrollers (TikTok, Reels, Shorts) | B2B decision makers, enterprise buyers, clients |
| **Speech Tightening** | Aggressive (0.30s pauses trimmed) | Gentle (0.60s pauses trimmed, retaining natural pauses) |
| **Punch-in Zoom** | Instantaneous 1.25x cuts on stress words | Slow continuous 1.04x creep over 10s |
| **Caption Animation** | Bouncing Karaoke Highlight Box (word-by-word) | Static / Smooth 2-line streaming (phrase-by-phrase) |
| **Text Casing** | ALL UPPERCASE | Sentence case |
| **Graphic Overlays** | Liquid glass cards, 3D mockups, floating badges | Minimal Lower-Third Nameplate & subtle Stat Card |
| **Compositing Depth** | 3-Layer Sandwich with RVM speaker holdout | 1-Layer Authentic Camera Footage (or clean B-roll dissolve) |
| **Sound Effects** | 1.5 - 1.8 SFX/sec (clicks, whooshes, bass drops) | 0.0 - 0.2 SFX/sec (subtle acoustic swells only) |
| **Music Genre** | Lo-fi Hip Hop, Melodic House, High-Energy Tech | Elegant Piano, Cinematic Acoustic, Ambient Ambient |
| **Loudness Master** | $-14.0\text{ LUFS}$ (Max short-form impact) | $-16.0\text{ LUFS}$ (Warm, natural dynamic range) |
