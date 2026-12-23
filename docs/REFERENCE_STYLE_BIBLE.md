# AI Video Studio — Reference Style Bible

> **Status**: Authoritative Studio Standard (Phase 5)  
> **Applicability**: All Automated Video Generation, Remotion Compositions, and Post-Production Pipelines  
> **Project Root**: `D:\Documents\AI-Video-Studio`

---

## 1. The Design Philosophy: "Content-First Kinetic Polish"

The AI Video Studio does not produce decorative clutter or random gaming overlays. Every visual element, reframing cut, graphic card, and sound effect must serve a clear editorial purpose: **enhancing viewer comprehension and maximizing narrative retention without distracting from the speaker**.

### The 4 Foundational Pillars:
1. **Dialogue Invariance**: The spoken words are the sacred foundation of the edit. Captions, graphics, and sound design must synchronize to spoken diction with millisecond accuracy.
2. **Three-Layer Depth Compositing**: Graphics are placed *behind* the speaker in 3D negative space, creating an organic, studio-grade sandwich holdout composition.
3. **Restrained Photographic Realism**: Liquid glass, subtle optical blur, natural specular highlights, and physical spring easing replace cheap vector cartoons and artificial AI glow.
4. **Context-Motivated Motion**: Graphics appear only when the dialogue introduces a specific entity, concept, or data point, and exit smoothly as the speaker transitions to the next thought.

---

## 2. Core Color Harmonies & Semantic Palette

```
Semantic System Palette:
├── Obsidian Glass Substrate: #0C0E14 (Alpha 22% -> 10% gradient)
├── Pure Foreground White:   #FFFFFF (100% white, dual drop shadow)
├── Electric Keyword Yellow:  #FFE600 (High-voltage emphasis for hooks and numbers)
├── Electric Keyword Cyan:    #00E5FF (Secondary emphasis for tech, systems, tools)
├── Luxury Champagne Gold:    #E8C888 (Commercial, premium products, elegance)
├── Prismatic Emerald Green:  #10B981 (Growth, revenue, success, optical shifts)
├── Warning / Problem Coral:  #F43F5E (Alerts, friction, mistakes to avoid)
└── Safe Deep Charcoal:       #181A20 (Card rims, neutral shadow borders)
```

### Color Contrast Mandate (WCAG AAA Compliance):
- All typography must achieve a minimum contrast ratio of **$4.5 : 1$** (standard) and **$7.0 : 1$** (high-impact titles) against whatever background lies beneath.
- When rendered over bright video backgrounds, text must utilize either:
  1. The **Neutral Dark Obsidian Substrate** (22% to 10% dark glass base).
  2. The **Double-Layer Cinematic Drop Shadow**:
     - Ambient Shadow: `rgba(10, 10, 15, 0.85)` with offset `(0, 4px)` and blur `8px`.
     - Contrast Rim Shadow: `rgba(20, 20, 25, 0.95)` with offset `(1px, 1px)` and blur `1px`.

---

## 3. Safe Zones & Screen Spatial Architecture (1080×1920)

```
+-------------------------------------------------------+ Y = 0
|  TOP DANGER ZONE (Avoid primary text / titles)        | Y = 0 to 180
|  [Platform status bar, notch, live broadcast pills]   |
+-------------------------------------------------------+ Y = 180
|                                                       |
|  UPPER NEGATIVE SPACE (Cards, B-Roll, Stats)          |
|  - Left Negative Space:   X in [35, 375], Y in [215, 680]
|  - Right Negative Space:  X in [705, 1045], Y in [215, 680]
|                                                       |
|                  [ SPEAKER FACE & HEAD ]               |
|                  X in [420, 660], Y in [280, 720]     |
|                  (STRICTLY ZERO OBSTRUCTION)          |
|                                                       |
+-------------------------------------------------------+ Y = 1180
|  KINETIC CAPTION FOCAL ZONE (Optimal reading sweet spot)| Y = 1200 to 1420
|  [Word-by-word active text stream: X in [140, 940]]   |
+-------------------------------------------------------+ Y = 1420
|  BOTTOM INTERFACE ZONE (Secondary subtitles / tickers)| Y = 1420 to 1650
+-------------------------------------------------------+ Y = 1650
|  BOTTOM DANGER ZONE (STRICTLY NO CRITICAL TEXT)       | Y = 1650 to 1920
|  [TikTok/Reels caption box, music marquee, share icons]|
+-------------------------------------------------------+ Y = 1920
```

### Spatial Safety Rules:
1. **The Face Protection Vault**: No graphic card, badge, B-roll insert, or subtitle may ever intersect the speaker's facial bounding box ($X \in [420, 660], Y \in [280, 720]$).
2. **Negative Space Placement**:
   - If speaker leans or glances right $\to$ place graphics in **Left Negative Space** ($X \in [35, 375]$).
   - If speaker leans or glances left $\to$ place graphics in **Right Negative Space** ($X \in [705, 1045]$).
3. **Minimum Silhouette Clearance**: Every graphic card's inner edge must maintain a minimum physical clearance of **$+60\text{px}$** from the speaker's neural alpha cutout.

---

## 4. Typography System & Type Scale

| Text Role | Font Family | Size (1080×1920) | Weight | Tracking (Letter Spacing) | Casing | Drop Shadow |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Main Card Title** | The Bold Font / Montserrat | 72pt – 84pt | ExtraBold (800) | $+0.5\text{px}$ | ALL UPPERCASE | Double-layer contrast shadow |
| **Pill / Category Badge** | Poppins / Inter | 38pt – 44pt | SemiBold (600) | $+1.2\text{px}$ | ALL UPPERCASE | Ambient dark shadow |
| **Card Subtitle** | Inter / Poppins | 46pt – 52pt | Medium (500) | $+0.2\text{px}$ | Title Case | Crisp contrast shadow |
| **Kinetic Reel Captions** | The Bold Font / Poppins | 58pt – 66pt | Black (900) | $+0.8\text{px}$ | ALL UPPERCASE | 8px solid stroke + shadow |
| **Testimonial Subtitles** | Inter / SF Pro Display | 44pt – 50pt | SemiBold (600) | $0.0\text{px}$ | Sentence case | Translucent dark pill box |

---

## 5. Three-Layer Sandwich Holdout Compositing Specification

All composite frames follow this mathematical pipeline:

$$I_{\text{bg}}(t) = (1.0 - \lambda_{\text{bg}}(t)) \cdot I_{\text{base}} + \lambda_{\text{bg}}(t) \cdot \left(\text{GaussianBlur}(I_{\text{base}}, \sigma=2.0) \times 0.74\right)$$

$$I_{\text{mid}}(t) = \text{RenderMiddleGraphics}(I_{\text{bg}}(t), \text{Cards}, \text{B-Roll})$$

$$I_{\text{final}}(t) = I_{\text{base}} \cdot \alpha_{\text{fg}} + I_{\text{mid}}(t) \cdot (1.0 - \alpha_{\text{fg}})$$

### Rules:
1. **Base Layer ($I_{\text{bg}}$)**: Receives the uniform global cinematic treatment ($26\%$ luminance reduction + 2.5px optical blur) only while an event is active. Restores to $100\%$ original camera footage between events.
2. **Middle Layer ($I_{\text{mid}}$)**: Contains liquid glass cards, animated B-roll, 3D mockups, and telemetry grids. Refracts the underlying treated background.
3. **Foreground Layer ($\alpha_{\text{fg}}$)**: RVM neural cutout of the speaker extracted directly from $I_{\text{base}}$. Bypasses all darkening and blur, ensuring **$\Delta = 0.000000$** speaker exposure fidelity.

---

## 6. The Liquid Glass Design Standard (Physical Optics)

- **Bevel Width**: Exactly $34\text{px}$ along card perimeter.
- **Max Refraction Displacement**: $26.0\text{px}$ peak displacement curving smoothly over the bevel.
- **Center Interior**: Strictly **$0.000000\text{px}$ displacement and zero blur**. Underlying video remains completely crisp and visible through the center of the card.
- **Optical Saturation Boost**: `saturate(180%)` applied inside the card region.
- **Specular Highlights**:
  - $1.5\text{px}$ white specular highlight on top edge (`normal_y < -0.30`).
  - $18\text{px}$ Meniscus Fresnel sheen along the perimeter.
  - $45^\circ$ directional light sweep traversing the surface during entrance ($0.00\text{s} - 0.52\text{s}$).
- **Parent Container Rule**: Never apply `filter`, `opacity`, or `clip-path` to the card's parent container (prevents GPU compositing bugs and edge tearing).
