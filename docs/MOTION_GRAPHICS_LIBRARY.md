# Motion Graphics Library — Component Catalog & Animation Systems

> **Authoritative Specification**: AI Video Studio Motion Graphics Engine  
> **Target Frameworks**: Remotion (React/TypeScript), GSAP, Three.js, OpenCV / FFmpeg Compositor  
> **Directory**: `docs/MOTION_GRAPHICS_LIBRARY.md`

---

## 1. Overview of Motion Principles

Every motion graphic in this studio follows physical dynamic systems modeled on springs, fluid surface tension, and optical physics. Linear transitions (`linear`) and harsh artificial easing are strictly prohibited.

### Universal Physics Parameters:
- **Standard Spring**: `stiffness: 100, damping: 14, mass: 0.9` (smooth cinematic settle with minimal overshoot).
- **High-Velocity Pop Spring**: `stiffness: 140, damping: 12, mass: 0.7` (energetic bounce for emojis, badges, and keyword pills).
- **C2-Continuous Quintic Smootherstep**: $S(u) = 6u^5 - 15u^4 + 10u^3$ (zero jerk at boundaries for background fades and camera zooms).

---

## 2. Component Catalog

### Component 01: `LiquidGlassCard`
- **Description**: Ultra-premium clear liquid-glass editorial card with physical edge refraction and neutral obsidian substrate.
- **Visual Composition**:
  - Top: Category pill badge (scale 0.50) + Bold pure white title (scale 0.92).
  - Middle: Secondary subtitle with vector circle bullet separators (scale 0.60).
  - Bottom: Recessed authentic photographic specimen / product asset (with 0.60x parallax shift).
  - Underneath: Sheer 8.5% fine measurement grid (32px cells) for visible optical bending.
- **Optics & Refraction**:
  - $34\text{px}$ perimeter bevel with $24.6\text{px}$ peak displacement.
  - SVG `feTurbulence` into `feDisplacementMap` optical model.
  - Center interior ($d > 34\text{px}$): strictly **0 blur and 0 displacement**.
  - `saturate(180%)`, 5% white specular tint, 1.5px top highlight.
- **Physics & Motion**:
  - *Entrance*: Pre-materialization optical warp ripple ($0.00\text{s} - 0.25\text{s}$) $\to$ 3D perspective emerge & settle ($0.93 \to 1.012 \to 1.000$) $\to$ $45^\circ$ directional specular light sweep $\to$ layered content reveal.
  - *Float*: Continuous Lissajous drift ($dx = 3.2\text{px} \cdot \sin(2\pi \cdot 0.22 \cdot t)$, $dy = 4.2\text{px} \cdot \cos(2\pi \cdot 0.27 \cdot t)$) + $\pm 0.65^\circ$ perspective tilt.
  - *Exit*: Content withdrawal $\to$ optical compression toward outer frame margin ($35\%$ width compression) $\to$ edge collapse into light filament.

---

### Component 02: `KineticKaraokeCaption`
- **Description**: Word-level kinetic caption stream with a bouncing high-visibility highlight box.
- **Visual Mechanics**:
  - Inactive words: Bold white (`#FFFFFF`) with 6px black stroke.
  - Active word: Solid rounded pill background (`#FFE600` or `#00E5FF`) with pure black text (`#000000`).
  - Highlight box translates dynamically from word to word using spring interpolation:
    ```typescript
    const boxX = spring({ frame, fps, config: { damping: 12, stiffness: 140 } });
    ```
- **Sound Sync**: Triggers a $12\text{ms}$ mechanical pop/click sound on each word arrival.

---

### Component 03: `BrowserMockup3D`
- **Description**: 3D floating perspective browser window demonstrating websites, SaaS platforms, or documents.
- **Visual Mechanics**:
  - Chrome / Safari header with 3 window control dots (red, yellow, green) and URL bar.
  - High-resolution screen capture inside viewport.
  - Perspective transformation: $8^\circ$ pitch tilt, $4^\circ$ yaw, soft ambient drop shadow underneath.
  - Animated vector mouse cursor moving along a cubic bezier path, clicking target elements with an expanding circular ripple ring.
- **Sound Sync**: Crisp mechanical switch click sound effect synchronized to mouse click.

---

### Component 04: `FloatingBrandBadge`
- **Description**: High-impact floating 3D badge or emoji reinforcing spoken dialogue concepts.
- **Visual Mechanics**:
  - Transparent PNG icon / emoji with subtle drop shadow and glossy rim sheen.
  - Entrance: Spring scale overshoot ($0.0 \to 1.20 \to 0.95 \to 1.00$) over $280\text{ms}$.
  - Micro-drift: Subtle floating bob ($\pm 3\text{px}$) with $\pm 4^\circ$ gentle rocking.
  - Occlusion: Composited behind the speaker's shoulder or microphone using RVM neural holdout.
- **Sound Sync**: Tactile pop / bubble sound on entrance.

---

### Component 05: `SplitScreenDivider`
- **Description**: Vertical comparative split-screen dividing two visual concepts (e.g. Miami vs. Dubai, Before vs. After).
- **Visual Mechanics**:
  - Screen divided vertically into two 50% viewports.
  - Center dividing line: 1.5px metallic gold (`#E8C888`) or electric cyan seam with a subtle glass glow.
  - Dividing line animates in from center ($Y: 50\% \to \text{Full Height}$) over $0.40\text{s}$.
  - Each side features localized camera pan motion in opposite directions.
- **Sound Sync**: Metallic sword / slice whoosh on divider reveal.

---

### Component 06: `StepCounterProgressMeter`
- **Description**: Persistent floating progress badge anchoring completion psychology during multi-part listicles.
- **Visual Mechanics**:
  - Floating pill badge in top-left margin ($X=50, Y=220$).
  - Displays `"PORTAL 01 / 03"` with a small radial or horizontal progress bar.
  - When transitioning to the next item, the number rolls upward with a vertical slot-machine blur transition.
- **Sound Sync**: Short digital chime / tick sound on increment.

---

### Component 07: `FullScreenThematicInterstitial`
- **Description**: High-impact visual pattern interrupt breaking talking-head fatigue on core problem/revelation statements.
- **Visual Mechanics**:
  - Duration: Exactly $1.0\text{s} - 1.4\text{s}$.
  - Background: Dark textured charcoal/indigo with subtle film grain and chromatic aberration.
  - Typography: Massive kinetic title ($96\text{pt}$), centered, expanding slightly ($1.00\times \to 1.06\times$) with subtle camera shake ($1.5\text{px}$).
- **Sound Sync**: Heavy 808 sub-bass boom ($60\text{Hz}$) + cinematic reverse cymbal swell.

---

### Component 08: `CameraPunchIn`
- **Description**: Motivated camera reframing cut simulating a live multi-camera shoot.
- **Visual Mechanics**:
  - Scale jumps instantaneously from $1.000\times \to 1.250\times$ (or alternates $1.000\times \leftrightarrow 1.080\times$).
  - Reframing center: Re-anchored to the speaker's eye line ($Y \approx 36\%$).
  - Directional micro-shake: 2-frame subtle camera settling pulse ($2\text{px} \to 0\text{px}$) to avoid looking like an artificial digital crop.
- **Sound Sync**: Low-frequency punch / whoosh on the cut frame.

---

### Component 09: `SpeakerCornerPiP`
- **Description**: Two-layer holdout compositing placing the speaker as a live narrator in the lower corner during software/UI demonstrations.
- **Visual Mechanics**:
  - Speaker extracted as a clean RVM neural cutout or placed inside a rounded capsule ($340\text{px}$ width).
  - Positioned in lower right ($X=700, Y=1450$) or lower left ($X=40, Y=1450$).
  - Soft ambient drop shadow underneath speaker silhouette separating them from the background screen recording.
