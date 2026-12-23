# AI Video Studio — Visual Style Guide & Compositing Standards

**Project Root**: `D:\Documents\AI-Video-Studio`  
**Target Format**: 1080x1920 (9:16 Vertical Portrait for Shorts, Reels, TikTok) @ 29.977 / 30 fps  
**Status**: Authoritative Architectural Standard for All Future Sessions

---

## 1. Prime Visual Directives & Non-Negotiable Rules

1. **Strict Subtitle & Dialogue Invariance**:
   - Never alter, rephrase, delete, add, or correct a single word or punctuation mark in the original spoken dialogue or transcript.
   - Exact word-level timestamps and timing intervals must be preserved bit-for-bit.
   - Punctuation, capitalization, and grammar must match the approved transcript exactly.
2. **Three-Layer Sandwich Holdout Compositing**:
   - Final vertical video compositions must strictly follow the three-layer sandwich structure:
     1. **Base Layer (100% Unchanged)**: Original source video, including its authentic room, background, couch, lighting, table, and desk. The original background is **never removed, replaced, blurred, or artificially darkened**.
     2. **Middle Layer (Graphics & B-Roll)**: Motion graphics, liquid-glass editorial cards, product visuals, and narrative imagery placed behind the speaker.
     3. **Foreground Layer (Speaker Cutout Holdout)**: RVM-extracted alpha matte cutout of the speaker, seated directly in front of the middle graphics, providing natural physical occlusion.
3. **Face Protection & Negative Space Layout**:
   - The speaker's face ($X \in [450, 630], Y \in [400, 900]$) must remain completely clear and unobstructed at all times.
   - All editorial cards, graphics, and B-roll visuals must be positioned in outer negative space:
     - **Viewer-Left**: $X \le 450$ (left margin tucks behind viewer-left shoulder; text aligned left towards the open room).
     - **Viewer-Right**: $X \ge 640$ (left margin tucks behind viewer-right ear/hair; text aligned right towards open space).
   - **Essential Typography Safe Zone**:
     - Card titles, badges, and subtitles must be placed in safe negative space (the upper section of the card, $Y \le 500$) where the speaker silhouette is narrower ($X \in [400, 720]$), guaranteeing 100% text legibility.
     - The speaker's shoulders, arms, and torso may naturally occlude the lower photographic specimen or decorative background, but must never obstruct essential titles or text.

---

## 2. Liquid Glass Design Specification (Authoritative Standard)

### Exact Visual Requirement:
> *"Make the cards clear liquid glass, no blur: you see straight through them, and whatever is underneath bends at the edges like real glass. Use an SVG displacement filter (feTurbulence into feDisplacementMap) as the backdrop-filter, with saturate(180%), a 5% white tint and a 1px highlight on the top edge. Put busy detail underneath (text, a grid, a chart) and slide the glass over it so the bending moves. Never put filter, opacity or clip-path on the card's parent."*

### Implementation & Mathematical Rules:
1. **Zero Blur (100% Clarity)**:
   - Clear liquid glass is **not frosted or blurred**. You see straight through the glass panel to the room and busy details underneath.
   - Never substitute `backdrop-filter: blur()` or CSS Gaussian blurs for liquid glass.
2. **Busy Detail Underneath**:
   - The glass panel must always slide over busy, high-contrast, informative visual detail:
     - Fine geometric coordinate grid lines (thin 1px grid with 24–28px cell spacing).
     - Technical telemetry markings (e.g. `INDEX: 1.450 η // BEVEL: 22PX // SPECIMEN: OPAL-MEX`).
     - Authentic, high-resolution photographic specimen asset.
3. **Realistic Edge Refraction (Meniscus Bending)**:
   - Real glass curves at its beveled perimeter, creating optical displacement governed by Snell's law ($n \approx 1.5$).
   - The edge displacement field is defined by:
     $$\mathbf{D}(x, y) = -\mathbf{N}(x, y) \cdot S_{\text{max}} \cdot B(d) + \mathbf{T}(x, y) \cdot (0.45 \cdot S_{\text{max}}) \cdot B(d)$$
     where $\mathbf{N}(x, y)$ is the surface normal from the distance transform, $B(d) = \sin(\pi \cdot d / W_{\text{bevel}}) \cdot (1 - d / W_{\text{bevel}})$ is the curved meniscus profile, and $\mathbf{T}(x, y)$ is the two-octave Perlin/fractal noise field from SVG `feTurbulence`.
   - The flat center of the glass has $B(d) = 0$, ensuring zero distortion in the main viewing area.
4. **Color Treatment & Specular Highlights**:
   - **Saturation**: Apply `saturate(180%)` across the glass area to bring out vivid chromatic brilliance.
   - **White Tint**: Apply a subtle 5% white tint:
     $$I_{\text{glass}}(x, y) = 0.95 \cdot I_{\text{refracted}}(x, y) + 0.05 \cdot 255$$
   - **Top Specular Highlight**: Crisp 1px bright white line along the top edge ($Y = Y_{\text{top}}$) with 90% opacity, replicating direct Fresnel reflection from ceiling studio key lights.
   - **Perimeter Rim**: Subtle 1px white outline on sides and bottom with 20% opacity.
5. **Dynamic Sliding Motion**:
   - During entrance and exit transitions, the glass translates along $Y$ (or $X$) by $\sim 36\text{px}$ using smoothstep easing ($3u^2 - 2u^3$).
   - Because the glass coordinates move on every frame, the displacement field glides dynamically across whatever is underneath.
6. **Parent Element Isolation**:
   - Never apply `filter`, `opacity`, or `clip-path` to the card's parent container.

### Browser / Engine Quirks & Multi-Target Architecture:
- **Remotion / Chromium**: Headless Chrome's Skia backdrop compositor ignores SVG displacement maps inside CSS `backdrop-filter: url(#...)`, evaluating only standard CSS filter functions like `saturate(180%)`.
- **Python / OpenCV Compositor**: Evaluates the exact physical bicubic displacement map (`cv2.remap`) directly against the underlying video frame buffer, delivering true optical bending in the exported MP4.

---

## 3. Kinetic Subtitle Standards

1. **Typography**:
   - Primary Font: `Poppins-SemiBold` (Fallback: Arial / system-ui sans-serif).
   - Point Size: 62pt ($1080 \times 1920$ canvas).
   - Alignment: Center-aligned at $Y = 1560$ (vertical margin: 360px from bottom edge, comfortably clear of UI controls on TikTok/Reels/Shorts).
2. **Color Palette & Emphasis**:
   - Base Text: Crisp pure white `#FFFFFF` with 4.5px solid black outline (`#000000`).
   - Keyword / Dynamic Emphasis: Vibrant canary yellow `#FFE600`.
   - Word Chunks: 1 to 3 words per cue, timed tightly with speech bursts.

---

## 4. Camera Motion & Respiration Curves

1. **Continuous Respiration Scaling**:
   - Avoid abrupt jump punch-ins. Scale smoothly across connected shots.
   - Continuity Guarantee: $\text{start\_scale}_i = \text{end\_scale}_{i-1}$ across every cut boundary.
2. **Scale Bounds**:
   - Normal Maximum: `1.050`
   - Hard Ceiling: `1.080`
   - Static Anchor Clips: Clips 4 & 6 remain strictly static ($1.000$ scale, $0.0$ velocity).
3. **Subpixel Bicubic Scaling**:
   - Motion is evaluated with `scale=eval=frame:flags=bicubic` to prevent integer-truncating staircase jitter.

---

## 5. Audio & Acoustic Architecture

1. **Dialogue Priority**:
   - Spoken dialogue is the primary narrative track (Track A1).
2. **Background Music Bed (BGM)**:
   - Approved Track: CC-BY 4.0 *"Chill Wave"* by Kevin MacLeod (`assets/audio/Chill_Wave_Kevin_MacLeod.mp3`).
   - Master Gain: `-22.0 dB`.
   - Dynamic Ducking: Automatically ducked via sidechain compression during dialogue bursts.
   - Master Loudness Target: EBU R128 integrated loudness between `-24.0 LUFS` and `-27.0 LUFS` with Loudness Range (LRA) $< 4.0\text{ LU}$.
